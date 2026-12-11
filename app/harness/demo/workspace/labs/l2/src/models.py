from pydantic import BaseModel


class Request(BaseModel):
    id: int
    title: str
    status: str = "new"
