from typing import List, Optional
from pydantic import BaseModel
from .elements import Element


class Background(BaseModel):
    color: Optional[str] = None
    image: Optional[str] = None


class Slide(BaseModel):
    slide_number: int
    layout_type: str
    background: Background
    elements: List[Element]
