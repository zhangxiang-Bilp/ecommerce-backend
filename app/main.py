from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import auth, cart, orders, products


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 最基础版本直接用 create_all 建表；上生产请换成 Alembic 迁移
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Shop API",
    description="一个最基础的电商后台：用户 / 商品 / 购物车 / 订单",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(orders.router)


@app.get("/health", tags=["系统"])
def health():
    return {"status": "ok"}
