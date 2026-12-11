USE flight_booking;

INSERT INTO flight_instances (
    flight_number,
    origin,
    destination,
    departure_at_utc,
    arrival_at_utc,
    price,
    currency,
    capacity,
    seats_available
)
VALUES
    (
        'DEMO101',
        'LAX',
        'SFO',
        '2027-01-15 17:00:00',
        '2027-01-15 18:30:00',
        120.00,
        'USD',
        20,
        20
    ),
    (
        'DEMO101',
        'LAX',
        'SFO',
        '2027-01-16 17:00:00',
        '2027-01-16 18:30:00',
        145.00,
        'USD',
        35,
        35
    );

SELECT
    id,
    flight_number,
    departure_at_utc,
    price,
    capacity,
    seats_available
FROM flight_instances
ORDER BY departure_at_utc;