
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.commerce import SearchRequest
from app.services.auth import get_current_user

from app.services.catalogue import (
    search_restaurants,
    get_menu,
)


router = APIRouter(
    prefix="/api",
    tags=["Catalogue"],
)


@router.post("/restaurants/search")
def restaurant_search(
    filters: SearchRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return search_restaurants(
        db,
        user,
        filters,
    )


@router.post("/restaurants/{restaurant_id}/menu")
def restaurant_menu(
    restaurant_id: str,
    filters: SearchRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    try:
        return get_menu(
            db,
            user,
            restaurant_id,
            filters,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )
