from psycopg_pool import ConnectionPool

from main.config import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD
)

DATABASE_URL = (
    f"host={DB_HOST} "
    f"port={DB_PORT} "
    f"dbname={DB_NAME} "
    f"user={DB_USER}"
)

if DB_PASSWORD:
    DATABASE_URL += f" password={DB_PASSWORD}"

pool = ConnectionPool(
    conninfo=DATABASE_URL,
    min_size=1,
    max_size=10,
    timeout=30,
    open=False
)

print("Pool maximum connections:", pool.max_size)

print("PostgreSQL connection pool created!")

