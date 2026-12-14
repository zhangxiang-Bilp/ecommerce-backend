"""初始化数据：创建管理员账号 + 若干示例商品。

用法：
    python -m seed
默认管理员：admin@example.com / admin123（可用环境变量覆盖）
"""

import os

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Product, User
from app.security import hash_password

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

SAMPLE_PRODUCTS = [
    ("降噪蓝牙耳机", "主动降噪，续航 30 小时", 39900, 50),
    ("机械键盘 87 键", "热插拔轴体，RGB 背光", 25900, 80),
    ("便携榨汁杯", "400ml，USB 充电", 8900, 200),
    ("保温杯 500ml", "316 不锈钢，24 小时保温", 6900, 150),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if not db.scalar(select(User).where(User.email == ADMIN_EMAIL)):
            db.add(
                User(
                    email=ADMIN_EMAIL,
                    hashed_password=hash_password(ADMIN_PASSWORD),
                    is_admin=True,
                )
            )
            print(f"已创建管理员：{ADMIN_EMAIL} / {ADMIN_PASSWORD}")

        if not db.scalar(select(Product).limit(1)):
            for name, desc, price, stock in SAMPLE_PRODUCTS:
                db.add(
                    Product(
                        name=name,
                        description=desc,
                        price_cents=price,
                        stock=stock,
                    )
                )
            print(f"已写入 {len(SAMPLE_PRODUCTS)} 个示例商品")

        db.commit()
    print("初始化完成")


if __name__ == "__main__":
    main()
