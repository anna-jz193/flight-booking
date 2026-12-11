USE flight_booking;

CREATE TABLE airports (
    code CHAR(3) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    timezone VARCHAR(64) NOT NULL
) ENGINE = InnoDB;

INSERT INTO airports (code, name, city, timezone)
VALUES
    (
        'LAX',
        'Los Angeles International Airport',
        'Los Angeles',
        'America/Los_Angeles'
    ),
    (
        'SFO',
        'San Francisco International Airport',
        'San Francisco',
        'America/Los_Angeles'
    );

SELECT code, name, city, timezone
FROM airports
ORDER BY code;