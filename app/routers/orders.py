from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..deps import get_current_admin, get_current_user
from ..models import CartItem, Order, OrderItem, Product, User
from ..schemas import OrderOut, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["订单"])

ALLOWED_TRANSITIONS = {
    "pending": {"paid", "cancelled"},
    "paid": {"shipped", "cancelled"},
    "shipped": set(),
    "cancelled": set(),
}


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """用当前购物车生成订单：校验库存、扣减库存、清空购物车，全部在一个事务里。"""
    cart_items = db.scalars(
        select(CartItem)
        .options(selectinload(CartItem.product))
        .where(CartItem.user_id == user.id)
    ).all()
    if not cart_items:
        raise HTTPException(status_code=400, detail="购物车为空")

    order = Order(user_id=user.id, status="pending", total_cents=0)
    total = 0
    for ci in cart_items:
        product = ci.product
        if not product.is_active:
            raise HTTPException(status_code=400, detail=f"商品「{product.name}」已下架")
        if ci.quantity > product.stock:
            raise HTTPException(
                status_code=400,
                detail=f"商品「{product.name}」库存不足，仅剩 {product.stock} 件",
            )

        product.stock -= ci.quantity
        total += product.price_cents * ci.quantity
        order.items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                unit_price_cents=product.price_cents,
                quantity=ci.quantity,
            )
        )
        db.delete(ci)

    order.total_cents = total
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("", response_model=list[OrderOut])
def list_my_orders(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return list(
        db.scalars(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.user_id == user.id)
            .order_by(Order.id.desc())
        ).all()
    )


@router.get("/admin/all", response_model=list[OrderOut])
def list_all_orders(
    db: Session = Depends(get_db), _: User = Depends(get_current_admin)
):
    """后台：查看全部订单。"""
    return list(
        db.scalars(
            select(Order).options(selectinload(Order.items)).order_by(Order.id.desc())
        ).all()
    )


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    order = db.get(Order, order_id)
    if order is None or (order.user_id != user.id and not user.is_admin):
        raise HTTPException(status_code=404, detail="订单不存在")
    return order


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = db.get(Order, order_id)
    if order is None or (order.user_id != user.id and not user.is_admin):
        raise HTTPException(status_code=404, detail="订单不存在")

    # 普通用户只能取消自己的订单；其余状态流转需要管理员
    if not user.is_admin and payload.status != "cancelled":
        raise HTTPException(status_code=403, detail="无权修改该订单状态")
    if payload.status not in ALLOWED_TRANSITIONS[order.status]:
        raise HTTPException(
            status_code=400, detail=f"不允许从 {order.status} 变更为 {payload.status}"
        )

    if payload.status == "cancelled":
        # 取消订单回滚库存
        for item in order.items:
            product = db.get(Product, item.product_id)
            if product:
                product.stock += item.quantity

    order.status = payload.status
    db.commit()
    db.refresh(order)
    return order
