"""端到端冒烟测试：注册 → 登录 → 商品 → 购物车 → 下单 → 取消。

用临时 SQLite 文件跑，不污染开发库。
    pytest -q    或    python tests/test_api.py
"""

import os
import tempfile

_db_file = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_file}"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


def _client() -> TestClient:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return TestClient(app)


def _register_and_login(c: TestClient, email: str, password: str = "secret123") -> str:
    c.post("/auth/register", json={"email": email, "password": password})
    r = c.post("/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def test_health():
    c = _client()
    assert c.get("/health").json() == {"status": "ok"}


def test_full_purchase_flow():
    c = _client()

    # 管理员建商品
    admin_token = _register_and_login(c, "admin@test.com")
    r = c.post(
        "/products",
        json={"name": "测试商品", "price_cents": 1000, "stock": 5},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r.status_code == 403, "普通用户不应能建商品"

    from sqlalchemy import update

    from app.database import SessionLocal
    from app.models import User

    with SessionLocal() as db:
        db.execute(update(User).where(User.email == "admin@test.com").values(is_admin=True))
        db.commit()

    r = c.post(
        "/products",
        json={"name": "测试商品", "price_cents": 1000, "stock": 5},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r.status_code == 201, r.text
    product_id = r.json()["id"]

    # 买家加购 + 下单
    token = _register_and_login(c, "buyer@test.com")
    h = {"Authorization": f"Bearer {token}"}

    r = c.post("/cart/items", json={"product_id": product_id, "quantity": 2}, headers=h)
    assert r.status_code == 201 and r.json()["total_cents"] == 2000

    r = c.post("/orders", headers=h)
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["total_cents"] == 2000 and order["status"] == "pending"

    # 库存应扣到 3，购物车应清空
    assert c.get(f"/products/{product_id}").json()["stock"] == 3
    assert c.get("/cart", headers=h).json()["items"] == []

    # 买家可取消，库存回滚
    r = c.patch(f"/orders/{order['id']}/status", json={"status": "cancelled"}, headers=h)
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert c.get(f"/products/{product_id}").json()["stock"] == 5


def test_oversell_blocked():
    c = _client()
    admin_token = _register_and_login(c, "a2@test.com")
    from sqlalchemy import update

    from app.database import SessionLocal
    from app.models import User

    with SessionLocal() as db:
        db.execute(update(User).where(User.email == "a2@test.com").values(is_admin=True))
        db.commit()

    pid = c.post(
        "/products",
        json={"name": "限量款", "price_cents": 500, "stock": 1},
        headers={"Authorization": f"Bearer {admin_token}"},
    ).json()["id"]

    token = _register_and_login(c, "b2@test.com")
    r = c.post(
        "/cart/items",
        json={"product_id": pid, "quantity": 2},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 400


if __name__ == "__main__":
    test_health()
    test_full_purchase_flow()
    test_oversell_blocked()
    print("全部冒烟测试通过 ✅")
