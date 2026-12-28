from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel, Field, ConfigDict, HttpUrl
from contextlib import asynccontextmanager
from psycopg.types.json import Jsonb
from psycopg.errors import ForeignKeyViolation, UniqueViolation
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


class Receiver(BaseModel):
    url: HttpUrl = Field(description="Where to send the event, e.g. https://example.com/hooks")


class Subscription(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    receiver_id: uuid.UUID 
    event_type: str = Field(min_length=3, description="What happened, e.g. order.created")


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



@app.post("/receivers", status_code=status.HTTP_201_CREATED)
async def create_receiver(receiver: Receiver):
    receiver_id = uuid.uuid4()

    try:
        async with pool.connection() as conn:
            await conn.execute(
                "INSERT INTO receivers (id, url) "
                "VALUES (%s, %s)",
                (receiver_id, str(receiver.url))
            )
    
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="receiver already exists")

    return {"id": receiver_id, **receiver.model_dump()}



@app.post("/subscriptions", status_code=status.HTTP_201_CREATED)
async def create_subscription(subscription: Subscription):
    try:
        async with pool.connection() as conn:
            await conn.execute(
                "INSERT INTO subscriptions (receiver_id, event_type) "
                "VALUES (%s, %s)",
                (subscription.receiver_id, subscription.event_type)
            )
    
    except ForeignKeyViolation:
        raise HTTPException(status_code=404, detail="receiver not found")

    except UniqueViolation:
        raise HTTPException(status_code=409, detail="subscription already exists")

    return subscription