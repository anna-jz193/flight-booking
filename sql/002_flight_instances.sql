USE flight_booking;

CREATE TABLE flight_instances (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    flight_number VARCHAR(20) NOT NULL,
    origin CHAR(3) NOT NULL,
    destination CHAR(3) NOT NULL,
    departure_at_utc DATETIME NOT NULL,
    arrival_at_utc DATETIME NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'USD',
    capacity SMALLINT UNSIGNED NOT NULL,
    seats_available SMALLINT UNSIGNED NOT NULL,

    CONSTRAINT fk_flight_origin
        FOREIGN KEY (origin) REFERENCES airports(code),

    CONSTRAINT fk_flight_destination
        FOREIGN KEY (destination) REFERENCES airports(code),

    CONSTRAINT chk_flight_route
        CHECK (origin <> destination),

    CONSTRAINT chk_flight_times
        CHECK (arrival_at_utc > departure_at_utc),

    CONSTRAINT chk_flight_price
        CHECK (price >= 0),

    CONSTRAINT chk_flight_inventory
        CHECK (capacity > 0 AND seats_available <= capacity),

    UNIQUE KEY uq_flight_instance
        (flight_number, origin, departure_at_utc),

    INDEX idx_flight_search
        (origin, destination, departure_at_utc)
) ENGINE = InnoDB;

DESCRIBE flight_instances;