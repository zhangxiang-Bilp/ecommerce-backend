# Shop API — 最基础的电商后台

一个能跑起来、能看懂的最小电商后端：**用户 / 商品 / 购物车 / 订单**。
FastAPI + SQLAlchemy + SQLite，单进程启动，自带 Swagger 文档和冒烟测试。

## 功能清单

| 模块 | 能力 |
| --- | --- |
| 认证 | 邮箱注册、登录取 JWT、`/auth/me` |
| 商品 | 列表（分页 / 名称搜索 / 是否含下架）、详情、增改、软删除（管理员） |
| 购物车 | 查看、加购（同商品自动累加）、改数量、删除、清空 |
| 订单 | 购物车一键下单（事务内校验并扣减库存）、我的订单、订单详情、状态流转、取消回滚库存 |

业务上刻意做对的几个点：

- **金额全用「分」存整数**，不用 float，避免 0.1 + 0.2 的坑。
- **下单、扣库存、清购物车在同一个事务里**，库存不足直接整单失败，不会超卖。
- **订单明细快照商品名和单价**，商品后续改价、改名不影响历史订单。
- **删除商品是软删除**（`is_active=false`），历史订单的关联不断裂。
- **订单状态机**：`pending → paid → shipped`，取消只能从 `pending/paid` 发起，且自动回滚库存。

## 快速开始

```bash
pip install -r requirements.txt

python -m seed                      # 建表 + 管理员 + 4 个示例商品
uvicorn app.main:app --reload       # http://127.0.0.1:8000
```

打开 <http://127.0.0.1:8000/docs> 就能在页面上把整套流程点一遍。

默认管理员：`admin@example.com / admin123`（可用 `ADMIN_EMAIL`、`ADMIN_PASSWORD` 覆盖）。
**上线前务必设置 `SECRET_KEY` 环境变量。**

## 目录结构

```
shop-api/
├── app/
│   ├── main.py          # 应用入口、CORS、路由注册、建表
│   ├── database.py      # engine / SessionLocal / get_db
│   ├── models.py        # User / Product / CartItem / Order / OrderItem
│   ├── schemas.py       # Pydantic 出入参
│   ├── security.py      # bcrypt 哈希 + JWT 签发校验
│   ├── deps.py          # 当前用户 / 管理员依赖
│   └── routers/         # auth / products / cart / orders
├── tests/test_api.py    # 端到端冒烟测试
├── seed.py              # 初始化数据
└── requirements.txt
```

## 接口速查

认证（`Authorization: Bearer <token>`）：

```bash
# 注册
curl -X POST localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"buyer@test.com","password":"secret123"}'

# 登录（OAuth2 表单，username 填邮箱）
curl -X POST localhost:8000/auth/login \
  -d 'username=buyer@test.com&password=secret123'
```

购物到下单：

```bash
TOKEN=...   # 上一步拿到的 access_token
H="Authorization: Bearer $TOKEN"

curl localhost:8000/products?q=耳机
curl -X POST localhost:8000/cart/items -H "$H" -H 'Content-Type: application/json' \
  -d '{"product_id":1,"quantity":2}'
curl -X POST localhost:8000/orders -H "$H"
curl localhost:8000/orders -H "$H"
curl -X PATCH localhost:8000/orders/1/status -H "$H" \
  -H 'Content-Type: application/json' -d '{"status":"cancelled"}'
```

后台（管理员 token）：

```bash
curl -X POST localhost:8000/products -H "$ADMIN_H" -H 'Content-Type: application/json' \
  -d '{"name":"新品","price_cents":9900,"stock":10}'
curl -X PATCH localhost:8000/products/1 -H "$ADMIN_H" -H 'Content-Type: application/json' \
  -d '{"stock":99}'
curl localhost:8000/orders/admin/all -H "$ADMIN_H"
```

## 测试

```bash
pytest -q          # 3 个用例：健康检查、完整购买流程、超卖拦截
```

## 已知边界（这是「最基础版」，不是生产版）

- 建表用 `create_all`，没有迁移工具；改表结构请接 Alembic。
- 无支付、无退款、无发货物流单号，`paid` 只是状态标记。
- 无库存并发锁（SQLite 单写，够用；换 PostgreSQL 需加悲观锁或乐观锁版本号）。
- 无刷新 token / 登出黑名单，JWT 默认 24 小时过期。
- 无后台管理 UI，只有 JSON 接口 + Swagger。

要继续往上长，下一步通常是：Alembic 迁移 → 支付回调 → 库存并发控制 → 后台管理前端。
