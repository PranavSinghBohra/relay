import psycopg
from app.config import settings

with psycopg.connect(settings.database_url) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM events;")
        row = cur.fetchone()

print(row)