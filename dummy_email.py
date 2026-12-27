from fastapi import FastAPI, HTTPException
import asyncio

app = FastAPI()


# making app fail on purpose
FAIL = False

# making it slow
# DELAY = 15
DELAY = 0

@app.post("/hooks")
async def receive(body: dict):
    print(body)

    await asyncio.sleep(DELAY)

    if FAIL:
        raise HTTPException(status_code=500, detail="Failing on purpose")
    
    return {"received": True}