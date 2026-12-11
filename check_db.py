from contextlib import closing
from pathlib import Path
import os

import mysql.connector
from dotenv import load_dotenv


env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, interpolate=False)

with closing(mysql.connector.connect(
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
    connection_timeout=5,
)) as connection:
    with closing(connection.cursor(dictionary=True)) as cursor:
        cursor.execute(
            "SELECT CURRENT_USER() AS db_user, DATABASE() AS db_name"
        )
        print(cursor.fetchone())

        cursor.execute(
            "SELECT COUNT(*) AS flight_count FROM flight_instances"
        )
        print(cursor.fetchone())