from fastapi import APIRouter

from .models import Request

router = APIRouter()
_store: dict[int, Request] = {}


@router.post("/requests")
def create(item: Request):
    _store[item.id] = item
    return item


@router.get("/requests/{item_id}")
def get(item_id: int):
    return _store[item_id]
