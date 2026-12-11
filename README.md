# Flight Booking API

A Python and MySQL backend for flight search, authenticated booking, personal order history, and cancellation. This educational portfolio project uses simulated flight data and is being developed step by step, with an operations and analytics backend planned next.

## Current status

The traveler booking workflow has been implemented and checked locally. Administrator access control and an administrator flight list have been designed as the next milestone; their implementation and test results have not yet been confirmed in this README.

The project currently provides backend APIs and interactive API documentation. It does not connect to airlines, process payments, or issue real tickets.

## Implemented features

- **Flight-instance inventory:** each scheduled departure has its own identifier, price, capacity, and remaining seats, including departures sharing the same flight number.
- **Flight discovery:** list flights, filter by the departure airport's local calendar date, and retrieve one flight instance.
- **Account registration:** validate input, enforce unique email addresses, hash passwords with Argon2id, and assign the default `CUSTOMER` role.
- **Authentication:** verify passwords and issue signed JWT access tokens with a 30-minute lifetime.
- **Personal bookings:** create a booking and list only the authenticated user's orders.
- **Price snapshots:** preserve the booked price and currency independently of subsequent flight-price changes.
- **Transactional inventory updates:** commit seat reservation and order creation together; roll back changes when the operation fails.
- **Cancellation:** allow an owner to cancel a confirmed booking before scheduled departure and return its seat in the same transaction.
- **Repeat-safe cancellation:** cancelling an already cancelled order does not return another seat.

The current booking scope is one seat per order on a single, nonstop flight instance. `CONFIRMED` represents a simulated reservation, not payment or airline ticket issuance.

## Technology

| Component | Technology |
| --- | --- |
| Language | Python 3.14 |
| API framework | FastAPI |
| Development server | Uvicorn |
| Database | MySQL 8.4 / InnoDB |
| Database driver | MySQL Connector/Python |
| Input and output models | Pydantic |
| Password hashing | pwdlib with Argon2 |
| Access tokens | PyJWT, HS256 |
| Local configuration | python-dotenv |
| Concurrent-request check | Python standard library: threads and urllib |
| Version control | Git |

Development has used macOS on Apple Silicon, Python 3.14.11, and MySQL 8.4.13. Python dependency versions are recorded in `requirements.txt`.

## Data model

| Table | Purpose |
| --- | --- |
| `airports` | Airport codes, names, cities, and IANA time-zone names |
| `flight_instances` | A specific departure, its route, UTC times, current price, capacity, and available seats |
| `users` | Unique email, password hash, display name, business role, and registration time |
| `bookings` | Owner, flight-instance reference, status, booked price, currency, and creation/cancellation times |

A user can have multiple bookings; each booking belongs to one user and references one flight instance. Origin and destination reference `airports`.

A flight number is not a physical-aircraft identifier. The current schema does not model individual aircraft or aircraft rotations.

Money is stored using MySQL `DECIMAL` and returned as decimal strings. Database fields ending in `_utc` store UTC by convention: MySQL `DATETIME` itself does not carry time-zone information. Public flight departure times are converted to the departure airport's time zone; booking timestamps are returned with UTC information.

## Project files

| Path | Responsibility |
| --- | --- |
| `main.py` | FastAPI application, health check, flight listing, and flight details |
| `database.py` | Environment loading and database connection creation |
| `auth.py` | Registration, login, token-based user lookup, and account response models |
| `security.py` | JWT configuration, creation, and validation |
| `bookings.py` | Booking creation, personal order listing, and cancellation |
| `check_db.py` | Manual database-connection check |
| `check_concurrent_booking.py` | Two concurrent booking requests for a single-seat fixture |
| `sql/` | Numbered schema, seed-data, and permission scripts |
| `requirements.txt` | Recorded Python package versions |
| `.gitignore` | Excludes local secrets, the virtual environment, caches, and macOS metadata |

## Local setup

### 1. Prepare Python

Run these commands from the project root. For a new environment:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

For the existing configured environment, activate `.venv` and continue to the configuration and startup steps.

### 2. Prepare MySQL

MySQL Server must be running. The CLI path used in the current macOS setup is:

```bash
/usr/local/mysql/bin/mysql -u root -p
```

The application expects a database named `flight_booking` and a database account named `'flight_app'@'127.0.0.1'`.

For a fresh local setup, launch the CLI from the project root and create the database:

```sql
CREATE DATABASE IF NOT EXISTS flight_booking
CHARACTER SET utf8mb4;
```

Then apply the baseline scripts in dependency order:

```sql
SOURCE sql/001_airports.sql;
SOURCE sql/002_flight_instances.sql;
SOURCE sql/003_seed_flights.sql;
SOURCE sql/004_app_user.sql;
SOURCE sql/005_users.sql;
SOURCE sql/006_bookings.sql;
SOURCE sql/009_booking_cancellation_permissions.sql;
```

The application-account script uses `IDENTIFIED BY RANDOM PASSWORD`. Keep the generated password for the local `.env` configuration. The numbered scripts were built incrementally during development; the full sequence has not yet been retested on a clean machine. Schema creation, account creation, and seed inserts are not a repeatable migration system. An already configured database can skip this bootstrap section.

The application account's current privileges are:

| Scope | Privilege |
| --- | --- |
| `flight_booking.*` | `SELECT` |
| `flight_booking.users` | `INSERT` |
| `flight_booking.bookings` | `INSERT` |
| `bookings.status`, `bookings.cancelled_at_utc` | `UPDATE` |
| `flight_instances.seats_available` | `UPDATE` |

`007_seed_concurrency_flight.sql` and `008_seed_rollback_flight.sql` create dedicated test fixtures and are separate from the baseline seed data. The proposed administrator-role script is also outside the confirmed baseline.

### 3. Configure the environment

Create `.env` in the project root:

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=flight_app
DB_NAME=flight_booking
DB_PASSWORD="replace_with_your_database_password"
JWT_SECRET="replace_with_a_generated_signing_secret"
```

Generate a signing secret locally:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Use the generated value for `JWT_SECRET`. `.env` is excluded from Git. Website-user passwords and the MySQL application-account password have separate purposes.

### 4. Check the connection and start the API

```bash
python check_db.py
python -m uvicorn main:app --reload
```

The connection check prints the connected database account, database name, and flight count. The flight count depends on which seed and test fixtures have been inserted.

- Interactive API documentation: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/health

The health endpoint checks that the API process responds; it does not test database readiness. `--reload` is used for local development.

## API endpoints

| Method | Endpoint | Authentication | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | API liveness |
| `GET` | `/flights` | Public | List flights; optional `departure_date=YYYY-MM-DD` |
| `GET` | `/flights/{flight_id}` | Public | Retrieve a flight instance |
| `POST` | `/auth/register` | Public | Register a customer |
| `POST` | `/auth/login` | Public | Verify credentials and return an access token |
| `GET` | `/auth/me` | Bearer token | Retrieve the current user |
| `POST` | `/bookings` | Bearer token | Reserve one seat and create an order |
| `GET` | `/bookings` | Bearer token | List the current user's orders |
| `POST` | `/bookings/{booking_id}/cancel` | Bearer token | Cancel an owned booking |

Registration accepts `email`, `password`, and `display_name`. The current registration policy requires passwords of 12–128 characters. Clients cannot assign their own role.

To exercise authenticated endpoints in `/docs`, log in, copy `access_token`, and paste only its value into **Authorize**. The client sends it as:

```http
Authorization: Bearer <access-token>
```

A booking request contains only the instance identifier:

```json
{
  "flight_instance_id": 1
}
```

The server obtains the owner from the validated token and the price from MySQL. A successful request creates a new order and returns `201`. Booking creation currently has no idempotency key: repeated successful requests can create multiple orders if seats remain. Cancellation is repeat-safe.

## Transaction behavior

### Booking

1. Begin a transaction.
2. Conditionally decrement seats for the requested instance only when inventory remains and its scheduled departure is still in the future.
3. Check the affected-row count and retrieve the instance's price and currency.
4. Recheck the departure cutoff and insert the booking with a price snapshot.
5. Commit both changes, or roll back on failure.

The conditional InnoDB update locks the target inventory record. Order creation and inventory reservation use the same database connection and transaction.

### Cancellation

1. Conditionally change an owned `CONFIRMED` booking to `CANCELLED` and record its cancellation time.
2. Check the departure cutoff for a newly cancelled booking.
3. Return one seat only if this request changed the booking's status, with an upper bound of the instance capacity.
4. Commit the status and inventory changes together, or roll them back.

An already cancelled order returns success without another inventory increment. Missing and other users' orders return `404` through the ownership-filtered lookup.

## Checks completed locally

These are development integration checks reported during implementation, not load-test benchmarks.

| Scenario | Observed result |
| --- | --- |
| Register a valid customer | `201`; stored password has an Argon2id prefix |
| Duplicate email / short password | `409` / `422` |
| Correct / incorrect login credentials | `200` with a token / `401` |
| Valid / modified token on `/auth/me` | `200` / `401` |
| Unauthenticated booking | `401` |
| Successful booking | `201`; target instance loses one seat |
| Different-date instance | Its inventory remains unchanged |
| Book a nonexistent instance | `404` |
| Two concurrent requests for one remaining seat | One `201`, one `409`; zero seats remain and one order is stored |
| Forced order-insert failure | Inventory returns to its original value; no order is stored |
| Personal order isolation | A second customer sees an empty list instead of the first customer's orders |
| Cancel an owned booking | `200`; one seat is restored |
| Repeat cancellation | `200`; inventory does not increase again |
| Cancel another customer's booking | `404`; inventory remains unchanged |

The concurrent-request helper uses a dedicated single-seat fixture. Set its `FLIGHT_ID` to the identifier generated in your database, then run:

```bash
python check_concurrent_booking.py
```

It prompts for a fresh token and prints both responses. The check consumes the fixture's seat when successful; subsequent runs against that sold-out fixture have different starting conditions.

The rollback check temporarily revoked only the application account's `INSERT` privilege on `bookings`, submitted a booking request, and then restored the privilege. The observed database error was MySQL `1142` on the order insert. Verification showed the original seat count and zero orders for that fixture.

## Next milestones

- Administrator role checks and a protected `/admin/flights` endpoint; instructions have been prepared, but validation is pending.
- Administrative management of individual dated flight instances, prices, and inventory policies.
- Analytics for booking trends, cancellations, occupancy, and booking value, with cancelled orders treated explicitly.
- A simple traveler and operations interface.
- Repeatable database migrations and automated integration tests.
- Booking-request idempotency and stronger concurrent-operation coverage.
- Later exploration of constrained natural-language search and booking assistance.

Analytics dashboards, demand forecasting, disruption-risk scoring, live airline integrations, and automatic rebooking are not implemented in the confirmed baseline. January 2027 seed departures will need future-dated replacements when exercising booking flows after those dates.
