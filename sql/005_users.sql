USE flight_booking;

CREATE TABLE users (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(254) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    role VARCHAR(16) NOT NULL DEFAULT 'CUSTOMER',
    created_at_utc DATETIME(6) NOT NULL,

    UNIQUE KEY uq_users_email (email),

    CONSTRAINT chk_users_role
        CHECK (role IN ('CUSTOMER', 'ADMIN'))
) ENGINE = InnoDB;

GRANT INSERT ON flight_booking.users
TO 'flight_app'@'127.0.0.1';

DESCRIBE users;