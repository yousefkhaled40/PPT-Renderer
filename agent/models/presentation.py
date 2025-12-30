from typing import List
from pydantic import BaseModel
from .slide import Slide


class Dimensions(BaseModel):
    width: float
    height: float


class PresentationMeta(BaseModel):
    title: str
    dimensions: Dimensions


class Theme(BaseModel):
    primary_color: str
    secondary_color: str
    accent_color: str
    background_color: str


class PresentationData(BaseModel):
    presentation: PresentationMeta
    theme: Theme
    slides: List[Slide]
