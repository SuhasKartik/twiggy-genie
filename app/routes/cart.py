
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.services.auth import get_current_user

from app.schemas.cart import (
    AddCartItemRequest,
    UpdateCartItemRequest,
)

from app.services.cart import (
    CartError,
    view_cart,
    add_to_cart,
    update_cart_item,
    remove_cart_item,
    clear_cart,
)


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart"],
)


def execute_cart_action(db, action, *args):

    try:
        return action(db, *args)

    except CartError as exc:
        db.rollback()

        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc

    except Exception:
        db.rollback()
        raise


@router.get("")
def get_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(
        db, view_cart, user
    )


@router.post("/items")
def add_item(
    payload: AddCartItemRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(
        db,
        add_to_cart,
        user,
        payload.dish_id,
        payload.quantity,
    )


@router.patch("/items/{dish_id}")
def update_item(
    dish_id: str,
    payload: UpdateCartItemRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(
        db,
        update_cart_item,
        user,
        dish_id,
        payload.quantity,
    )


@router.delete("/items/{dish_id}")
def remove_item(
    dish_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(
        db,
        remove_cart_item,
        user,
        dish_id,
    )


@router.delete("")
def empty_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return execute_cart_action(
        db, clear_cart, user
    )
