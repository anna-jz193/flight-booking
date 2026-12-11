from contextlib import closing
from datetime import date, timezone
from zoneinfo import ZoneInfo
from auth import router as auth_router
from fastapi import FastAPI, HTTPException

from database import get_connection
from bookings import router as bookings_router


app = FastAPI(title="Flight Booking API")
app.include_router(auth_router)
app.include_router(bookings_router)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "flight-booking"}


@app.get("/flights")
def list_flights(departure_date: date | None = None):
    query = """
        SELECT f.id, f.flight_number, f.origin, f.destination,
               f.departure_at_utc, f.price, f.currency,
               f.seats_available,
               a.timezone AS origin_timezone
        FROM flight_instances AS f
        JOIN airports AS a ON a.code = f.origin
        ORDER BY f.departure_at_utc, f.id
    """

    with closing(get_connection()) as connection:
        with closing(connection.cursor(dictionary=True)) as cursor:
            cursor.execute(query)
            flights = cursor.fetchall()

    result = []

    for flight in flights:
        utc_departure = flight["departure_at_utc"].replace(
            tzinfo=timezone.utc
        )

        local_departure = utc_departure.astimezone(
            ZoneInfo(flight["origin_timezone"])
        )

        if departure_date is not None:
            if local_departure.date() != departure_date:
                continue

        result.append({
            "id": flight["id"],
            "flight_number": flight["flight_number"],
            "origin": flight["origin"],
            "destination": flight["destination"],
            "departure_at": local_departure.isoformat(),
            "price": format(flight["price"], ".2f"),
            "currency": flight["currency"],
            "seats_available": flight["seats_available"],
        })

    return result


@app.get("/flights/{flight_id}")
def get_flight(flight_id: int):
    query = """
        SELECT f.id, f.flight_number, f.origin, f.destination,
               f.departure_at_utc, f.price, f.currency,
               f.seats_available,
               a.timezone AS origin_timezone
        FROM flight_instances AS f
        JOIN airports AS a ON a.code = f.origin
        WHERE f.id = %s
    """

    with closing(get_connection()) as connection:
        with closing(connection.cursor(dictionary=True)) as cursor:
            cursor.execute(query, (flight_id,))
            flight = cursor.fetchone()

    if flight is None:
        raise HTTPException(
            status_code=404,
            detail="Flight not found"
        )

    utc_departure = flight["departure_at_utc"].replace(
        tzinfo=timezone.utc
    )

    local_departure = utc_departure.astimezone(
        ZoneInfo(flight["origin_timezone"])
    )

    return {
        "id": flight["id"],
        "flight_number": flight["flight_number"],
        "origin": flight["origin"],
        "destination": flight["destination"],
        "departure_at": local_departure.isoformat(),
        "price": format(flight["price"], ".2f"),
        "currency": flight["currency"],
        "seats_available": flight["seats_available"],
    }