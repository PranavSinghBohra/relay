import asyncio
import httpx
import psycopg
from app.config import settings


async def send_pending():
    async with await psycopg.AsyncConnection.connect(settings.database_url) as conn:
        cursor = await conn.execute(
            """
            SELECT deliveries.id , receivers.url, events.event_type, events.payload
            FROM deliveries 
            JOIN receivers ON deliveries.receiver_id = receivers.id
            JOIN events ON deliveries.event_id = events.id
            WHERE deliveries.status = 'pending'
            """
        )
        rows = await cursor.fetchall()

    for row in rows:
        order = {"event_type": row[2], "payload": row[3]}

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(row[1], json=order)

        except httpx.RequestError:
            print(row[0], "Could not send")
            continue

        print(row[0], response.status_code)

        if response.is_success:
            async with await psycopg.AsyncConnection.connect(settings.database_url) as conn:
                await conn.execute(
                    "UPDATE deliveries SET status = 'delivered' WHERE id = %s",
                    (row[0],),
                )

async def main():
    while True:
        await send_pending()
        await asyncio.sleep(5)


asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)