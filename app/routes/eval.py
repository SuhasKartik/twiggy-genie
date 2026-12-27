
from secrets import token_urlsafe
from uuid import uuid4

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.auth import EvalTokenRequest
from app.services.security import (
    hash_password,
    create_access_token,
)


router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"],
)


@router.post("/token")
def create_eval_token(
    payload: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    unique_id = uuid4().hex

    user = User(
        name="Evaluation User",
        email=f"eval-{unique_id}@twiggy.invalid",
        password_hash=hash_password(
            token_urlsafe(32)
        ),
        city=payload.city,
        address="Evaluation delivery address",
        diet=payload.diet,
        allergens=payload.allergens,
        budget=payload.budget,
        is_active=True,
        is_eval_user=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)

    return {
        "token": token,
        "access_token": token,
        "token_type": "bearer",
        "user_id": str(user.id),
    }
