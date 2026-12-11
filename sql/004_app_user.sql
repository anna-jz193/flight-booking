CREATE USER 'flight_app'@'127.0.0.1'
IDENTIFIED BY RANDOM PASSWORD;

GRANT SELECT ON flight_booking.*
TO 'flight_app'@'127.0.0.1';

## pwd: Ks6u(.!D5.yI6z<p}S)a