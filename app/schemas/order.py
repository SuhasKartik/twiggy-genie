
from uuid import UUID

from pydantic import BaseModel, StrictBool


class PlaceOrderRequest(BaseModel):
    confirmation_id: UUID
    confirmed: StrictBool
    extra_confirmed: StrictBool = False
