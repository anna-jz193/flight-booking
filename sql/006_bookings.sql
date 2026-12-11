USE flight_booking;

CREATE TABLE bookings (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    flight_instance_id BIGINT UNSIGNED NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'CONFIRMED',
    booked_price DECIMAL(10, 2) NOT NULL,
    currency CHAR(3) NOT NULL,
    created_at_utc DATETIME(6) NOT NULL,
    cancelled_at_utc DATETIME(6) NULL,

    CONSTRAINT fk_booking_user
        FOREIGN KEY (user_id)
        REFERENCES users(id),

    CONSTRAINT fk_booking_flight
        FOREIGN KEY (flight_instance_id)
        REFERENCES flight_instances(id),

    CONSTRAINT chk_booking_price
        CHECK (booked_price >= 0),

    CONSTRAINT chk_booking_status
        CHECK (status IN ('CONFIRMED', 'CANCELLED')),

    CONSTRAINT chk_booking_cancellation
        CHECK (
            (
                status = 'CONFIRMED'
                AND cancelled_at_utc IS NULL
            )
            OR
            (
                status = 'CANCELLED'
                AND cancelled_at_utc IS NOT NULL
                AND cancelled_at_utc >= created_at_utc
            )
        ),

    INDEX idx_bookings_user_created
        (user_id, created_at_utc),

    INDEX idx_bookings_flight_created
        (flight_instance_id, created_at_utc)
) ENGINE = InnoDB;


GRANT INSERT ON flight_booking.bookings
TO 'flight_app'@'127.0.0.1';

GRANT UPDATE (seats_available)
ON flight_booking.flight_instances
TO 'flight_app'@'127.0.0.1';