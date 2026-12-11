from contextlib import closing
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field

from auth import get_current_user
from database import get_connection


router = APIRouter(prefix="/bookings", tags=["Bookings"])


class BookingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flight_instance_id: int = Field(
        gt=0,
        le=2**64 - 1,
        strict=True,
    )


class BookingPublic(BaseModel):
    id: int
    user_id: int
    flight_instance_id: int
    status: str
    booked_price: str
    currency: str
    created_at: datetime
    cancelled_at: datetime | None = None


@router.post("", status_code=201, response_model=BookingPublic)
def create_booking(
    payload: BookingRequest,
    current_user: dict = Depends(get_current_user),
):
    with closing(get_connection()) as connection:
        try:
            connection.start_transaction()

            with closing(connection.cursor(dictionary=True)) as cursor:
                cursor.execute(
                    """
                    UPDATE flight_instances
                    SET seats_available = seats_available - 1
                    WHERE id = %s
                      AND seats_available > 0
                      AND departure_at_utc > UTC_TIMESTAMP(6)
                    """,
                    (payload.flight_instance_id,),
                )
                seat_reserved = cursor.rowcount == 1

                cursor.execute(
                    """
                    SELECT id, departure_at_utc, price, currency
                    FROM flight_instances
                    WHERE id = %s
                    """,
                    (payload.flight_instance_id,),
                )
                flight = cursor.fetchone()

                if flight is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Flight not found",
                    )

                created_at = datetime.now(timezone.utc)
                created_at_utc = created_at.replace(tzinfo=None)

                if (
                    not seat_reserved
                    or flight["departure_at_utc"] <= created_at_utc
                ):
                    raise HTTPException(
                        status_code=409,
                        detail="Flight is sold out or booking is closed",
                    )

                cursor.execute(
                    """
                    INSERT INTO bookings (
                        user_id,
                        flight_instance_id,
                        booked_price,
                        currency,
                        created_at_utc
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        current_user["id"],
                        flight["id"],
                        flight["price"],
                        flight["currency"],
                        created_at_utc,
                    ),
                )
                booking_id = cursor.lastrowid

            connection.commit()

        except Exception:
            connection.rollback()
            raise

    return {
        "id": booking_id,
        "user_id": current_user["id"],
        "flight_instance_id": flight["id"],
        "status": "CONFIRMED",
        "booked_price": format(flight["price"], ".2f"),
        "currency": flight["currency"],
        "created_at": created_at,
        "cancelled_at": None,
    }


@router.get("", response_model=list[BookingPublic])
def list_my_bookings(
    current_user: dict = Depends(get_current_user),
):
    query = """
        SELECT
            id,
            user_id,
            flight_instance_id,
            status,
            booked_price,
            currency,
            created_at_utc,
            cancelled_at_utc
        FROM bookings
        WHERE user_id = %s
        ORDER BY created_at_utc DESC, id DESC
    """

    with closing(get_connection()) as connection:
        with closing(connection.cursor(dictionary=True)) as cursor:
            cursor.execute(query, (current_user["id"],))
            bookings = cursor.fetchall()

    return [
        {
            "id": booking["id"],
            "user_id": booking["user_id"],
            "flight_instance_id": booking["flight_instance_id"],
            "status": booking["status"],
            "booked_price": format(booking["booked_price"], ".2f"),
            "currency": booking["currency"],
            "created_at": booking["created_at_utc"].replace(
                tzinfo=timezone.utc
            ),
            "cancelled_at": (
                booking["cancelled_at_utc"].replace(
                    tzinfo=timezone.utc
                )
                if booking["cancelled_at_utc"] is not None
                else None
            ),
        }
        for booking in bookings
    ]


class CancellationResult(BaseModel):
    id: int
    status: str


@router.post(
    "/{booking_id}/cancel",
    response_model=CancellationResult,
)
def cancel_booking(
    booking_id: int = Path(gt=0, le=2**64 - 1),
    current_user: dict = Depends(get_current_user),
):
    with closing(get_connection()) as connection:
        try:
            connection.start_transaction()

            with closing(connection.cursor(dictionary=True)) as cursor:
                cursor.execute(
                    """
                    UPDATE bookings
                    SET status = 'CANCELLED',
                        cancelled_at_utc = UTC_TIMESTAMP(6)
                    WHERE id = %s
                      AND user_id = %s
                      AND status = 'CONFIRMED'
                    """,
                    (booking_id, current_user["id"]),
                )
                newly_cancelled = cursor.rowcount == 1

                cursor.execute(
                    """
                    SELECT
                        b.id,
                        b.flight_instance_id,
                        b.status,
                        f.departure_at_utc
                    FROM bookings AS b
                    JOIN flight_instances AS f
                        ON f.id = b.flight_instance_id
                    WHERE b.id = %s
                      AND b.user_id = %s
                    """,
                    (booking_id, current_user["id"]),
                )
                booking = cursor.fetchone()

                if booking is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Booking not found",
                    )

                if newly_cancelled:
                    now_utc = datetime.now(timezone.utc).replace(
                        tzinfo=None
                    )

                    if booking["departure_at_utc"] <= now_utc:
                        raise HTTPException(
                            status_code=409,
                            detail="Cancellation is closed for this flight",
                        )

                    cursor.execute(
                        """
                        UPDATE flight_instances
                        SET seats_available = seats_available + 1
                        WHERE id = %s
                          AND seats_available < capacity
                        """,
                        (booking["flight_instance_id"],),
                    )

                    if cursor.rowcount != 1:
                        raise HTTPException(
                            status_code=500,
                            detail="Seat inventory is inconsistent",
                        )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

    return {
        "id": booking["id"],
        "status": "CANCELLED",
    }