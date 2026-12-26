from fastapi import FastAPI, status
from pydantic import BaseModel, Field, ConfigDict
from contextlib import asynccontextmanager
from psycopg.types.json import Jsonb
import uuid
from datetime import datetime, timezone
from app.db import pool

@asynccontextmanager
async def lifespan(app: FastAPI):
    await pool.open(wait=True, timeout=10.0)
    # print("Relay starting")
    yield
    await pool.close()
    # print("Relay stopping") 


app = FastAPI(lifespan=lifespan)


class Event(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    event_type: str = Field(min_length=3, description="What happened, e.g. order.created")
    payload: dict


@app.get("/health")
async def health_check(): 
    return {"status": "healthy"}


@app.post("/events", status_code=status.HTTP_201_CREATED)
async def create_event(event: Event):
    event_id = uuid.uuid4()
    created_at = datetime.now(timezone.utc)
    async with pool.connection() as conn:
        await conn.execute(
            "INSERT INTO events (id, event_type, payload, created_at) "
            "VALUES (%s, %s, %s, %s)",
            (event_id, event.event_type, Jsonb(event.payload), created_at),
        )

        await conn.execute(
            "INSERT INTO deliveries (event_id, receiver_id, status) "
            "SELECT %s , receiver_id, 'pending' "
            "FROM subscriptions WHERE event_type=%s",
            (event_id, event.event_type)
        )
    return {"id": event_id, **event.model_dump()}

