from fastapi import FastAPI, status
from pydantic import BaseModel, Field, ConfigDict
import uuid

app = FastAPI()


class Event(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    event_type: str = Field(min_length=3, description="What happened, e.g. order.created")
    payload: dict


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/events", status_code=status.HTTP_201_CREATED)
async def create_event(event: Event):
    return {"id": uuid.uuid4(), **event.model_dump()}

