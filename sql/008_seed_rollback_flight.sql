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
VALUES (
    'TEST-ROLLBACK-001',
    'LAX',
    'SFO',
    '2027-01-21 17:00:00',
    '2027-01-21 18:30:00',
    88.00,
    'USD',
    1,
    1
);

SELECT
    id,
    flight_number,
    capacity,
    seats_available
FROM flight_instances
WHERE id = LAST_INSERT_ID();