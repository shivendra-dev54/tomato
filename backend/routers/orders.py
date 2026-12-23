import asyncio

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from config.db_connect import SessionLocal, get_db
from config.dependencies import get_current_user, require_role
from controllers import api_controller
from models.user import User
from schemas.api_schema import OrderCreate, OrderStatusChange
from services.auth_service import get_user_for_access_token
from services.workflow_service import track_order

orders_router = APIRouter(prefix="/api/orders", tags=["Orders"])
customer_user = require_role("CUSTOMER")


@orders_router.post("")
def create_order(
    payload: OrderCreate,
    user: User = Depends(customer_user),
    db: Session = Depends(get_db),
):
    return api_controller.create_order(db, user, payload)


@orders_router.get("/{order_id}")
def get_order(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return api_controller.get_order(db, user, order_id)


@orders_router.post("/{order_id}/status")
def update_status(
    order_id: int,
    payload: OrderStatusChange,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return api_controller.order_status(db, user, order_id, payload.status)


@orders_router.post("/{order_id}/cancel")
def cancel_order(order_id: int, user: User = Depends(customer_user), db: Session = Depends(get_db)):
    return api_controller.cancel_order(db, user, order_id)


@orders_router.get("/{order_id}/track")
def track(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return api_controller.track_order(db, user, order_id)


@orders_router.get("/{order_id}/status-history")
def order_history(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return api_controller.order_history(db, user, order_id)


@orders_router.websocket("/{order_id}/track")
async def track_websocket(websocket: WebSocket, order_id: int):
    await websocket.accept()
    db = SessionLocal()
    try:
        access_token = websocket.cookies.get("access_token")
        user = (
            get_user_for_access_token(db, access_token)
            if access_token is not None
            else None
        )
        if user is None:
            await websocket.close(code=4401, reason="Invalid or expired access token")
            return
        while True:
            try:
                db.expire_all()
                result = track_order(db, user, order_id)
            except HTTPException as exc:
                code = 4403 if exc.status_code == 403 else 4404 if exc.status_code == 404 else 4401
                await websocket.close(code=code)
                return
            await websocket.send_json(jsonable_encoder(result))
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
    finally:
        db.close()
