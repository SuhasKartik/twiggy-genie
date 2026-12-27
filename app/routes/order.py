
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.services.auth import get_current_user

from app.schemas.order import PlaceOrderRequest

from app.services.cart import CartError

from app.services.order import (
    OrderError,
    preview_order,
    place_order,
    track_order,
    cancel_order,
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"],
)


def execute_order_action(db, action, *args):

    try:
        return action(db, *args)

    except (OrderError, CartError) as exc:

        db.rollback()

        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc

    except Exception:
        db.rollback()
        raise


@router.post("/preview")
def preview(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return execute_order_action(
        db,
        preview_order,
        user,
    )


@router.post("/place")
def place(
    payload: PlaceOrderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return execute_order_action(
        db,
        place_order,
        user,
        payload.confirmation_id,
        payload.confirmed,
        payload.extra_confirmed,
    )


@router.get("/{order_id}")
def track(
    order_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return execute_order_action(
        db,
        track_order,
        user,
        order_id,
    )


@router.post("/{order_id}/cancel")
def cancel(
    order_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return execute_order_action(
        db,
        cancel_order,
        user,
        order_id,
    )
