
from datetime import datetime, timezone


def calculate_order_status(
    created_at: datetime,
    eta_minutes: int,
    current_status: str,
) -> str:

    if current_status in {
        "CANCELLED",
        "DELIVERED",
    }:
        return current_status

    now = datetime.now(timezone.utc)

    elapsed = max(
        0,
        (now - created_at).total_seconds(),
    )

    # Accelerated simulation:
    # One real second represents one delivery minute.
    delivery_seconds = max(20, eta_minutes)

    if elapsed >= delivery_seconds:
        return "DELIVERED"

    if elapsed >= delivery_seconds * 0.65:
        return "OUT_FOR_DELIVERY"

    if elapsed >= delivery_seconds * 0.20:
        return "PREPARING"

    if elapsed >= delivery_seconds * 0.10:
        return "ACCEPTED"

    return "PLACED"
