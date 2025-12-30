from typing import Literal, Optional, Union
from pydantic import BaseModel
from .base import Position, Size


class Fill(BaseModel):
    color: Optional[str] = "#FFFFFF"
    opacity: Optional[float] = 1.0


class Line(BaseModel):
    color: Optional[str] = "#000000"
    width: Optional[float] = 0.0
    opacity: Optional[float] = 1.0


class Margin(BaseModel):
    top: Optional[float] = 0.0
    right: Optional[float] = 0.0
    bottom: Optional[float] = 0.0
    left: Optional[float] = 0.0
    unit: Optional[str] = "inches"


class TextStyle(BaseModel):
    font_family: Optional[str] = "Calibri"
    font_size: Optional[int] = 18
    bold: Optional[bool] = False
    italic: Optional[bool] = False
    underline: Optional[bool] = False
    color: Optional[str] = "#000000"
    align: Optional[str] = "left"
    valign: Optional[str] = "top"
    line_spacing: Optional[float] = 1.0
    margin: Optional[Margin] = None


class BaseElement(BaseModel):
    type: str
    position: Position
    size: Size
    z_index: int = 0


class Font(BaseModel):
    size: int
    family: Optional[str] = "Calibri"
    color: Optional[str] = "#000000"


class TextElement(BaseElement):
    type: Literal["text"]
    role: str
    content: str
    font: Font
    # New properties from layout.json
    text_style: Optional[TextStyle] = None


class ImageElement(BaseElement):
    type: Literal["image"]
    source: Optional[str] = None
    image_prompt: Optional[str] = None
    content: Optional[str] = None
    border: Optional[dict] = None


class ShapeElement(BaseElement):
    type: Literal["shape"]
    shape_type: str
    fill_color: Optional[str] = "#FFFFFF"
    border: Optional[dict] = None
    # New properties from layout.json
    fill: Optional[Fill] = None
    line: Optional[Line] = None
    text_style: Optional[TextStyle] = None


Element = Union[TextElement, ImageElement, ShapeElement]
