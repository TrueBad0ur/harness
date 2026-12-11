from fastapi import FastAPI

from .handlers import router

app = FastAPI(title="requests")
app.include_router(router)
