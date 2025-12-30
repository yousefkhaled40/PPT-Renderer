from pydantic import BaseModel


class Position(BaseModel):
    x: float
    y: float


class Size(BaseModel):
    width: float
    height: float
