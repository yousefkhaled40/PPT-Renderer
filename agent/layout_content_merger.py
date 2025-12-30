"""Utility to merge layout.json and content.json files into a presentation structure."""

import json
from typing import Dict, List, Any, Optional
from agent.models.presentation import PresentationData, PresentationMeta, Theme, Dimensions
from agent.models.slide import Slide, Background
from agent.models.elements import TextElement, ImageElement, ShapeElement, Font, Fill, Line, TextStyle, Margin
from agent.models.base import Position, Size

# Slide margins to ensure content doesn't touch edges
# Adjust this value to change the margin size around slide content
SLIDE_MARGIN_INCHES = 0.25  # 1/4 inch margin on all sides


def load_layout_and_content(layout_path: str, content_path: str) -> Dict[str, Any]:
    """Load layout.json and content.json files.

    Args:
        layout_path: Path to layout.json file
        content_path: Path to content.json file

    Returns:
        Dictionary with 'layout' and 'content' keys
    """
    with open(layout_path, 'r', encoding='utf-8') as f:
        layout = json.load(f)

    with open(content_path, 'r', encoding='utf-8') as f:
        content = json.load(f)

    return {"layout": layout, "content": content}


def replace_placeholders(text: str, title: str, content: str) -> str:
    """Replace {{TITLE}} and {{CONTENT}} placeholders with actual content.

    Args:
        text: Text with placeholders
        title: Title text to replace {{TITLE}}
        content: Content text to replace {{CONTENT}}

    Returns:
        Text with placeholders replaced
    """
    if not text:
        return text

    text = text.replace("{{TITLE}}", title)
    text = text.replace("{{CONTENT}}", content)
    return text


def convert_layout_element_to_model_element(
    element: Dict[str, Any],
    slide_title: str,
    slide_content: str
) -> List[Any]:
    """Convert a layout element to model element(s).

    If element has text with placeholders, converts to TextElement.
    Otherwise, converts to appropriate element type.

    Args:
        element: Element dictionary from layout.json
        slide_title: Title for placeholder replacement
        slide_content: Content for placeholder replacement

    Returns:
        List of model elements (may be 1 or 2 if shape+text)
    """
    elements = []

    # Extract position and size
    pos = element.get("position", {})
    size_dict = element.get("size", {})

    # Apply slide margins only to elements that would otherwise touch the edges
    x_pos = pos.get("x", 0)
    y_pos = pos.get("y", 0)
    width = size_dict.get("width", 1.0)
    height = size_dict.get("height", 1.0)

    # Add margin if element is at the left edge
    if x_pos == 0:
        x_pos = SLIDE_MARGIN_INCHES
        width = max(0.5, width - SLIDE_MARGIN_INCHES)  # Reduce width to maintain right edge

    # Add margin if element is at the top edge
    if y_pos == 0:
        y_pos = SLIDE_MARGIN_INCHES
        height = max(0.5, height - SLIDE_MARGIN_INCHES)  # Reduce height to maintain bottom edge

    position = Position(x=x_pos, y=y_pos)
    size = Size(width=width, height=height)

    element_type = element.get("type", "text")
    role = element.get("role", "body")
    z_index = element.get("z_index", 0)

    # Check if element has text with placeholders
    element_text = element.get("text", "")
    has_text_placeholder = element_text and (
        "{{TITLE}}" in element_text or "{{CONTENT}}" in element_text)

    if element_type == "shape":
        shape_type = element.get("shape_type", "rectangle")
        fill_color = element.get("fill_color", "#FFFFFF")

        # Extract new properties from layout
        fill_data = element.get("fill", {})
        fill = Fill(
            color=fill_data.get("color", fill_color),
            opacity=fill_data.get("opacity", 1.0)
        ) if fill_data else None

        line_data = element.get("line", {})
        line = Line(
            color=line_data.get("color", "#000000"),
            width=line_data.get("width", 0.0),
            opacity=line_data.get("opacity", 1.0)
        ) if line_data else None

        text_style_data = element.get("text_style", {})
        text_style = None
        if text_style_data:
            margin_data = text_style_data.get("margin", {})
            margin = Margin(
                top=margin_data.get("top", 0.0),
                right=margin_data.get("right", 0.0),
                bottom=margin_data.get("bottom", 0.0),
                left=margin_data.get("left", 0.0),
                unit=margin_data.get("unit", "inches")
            ) if margin_data else None

            text_style = TextStyle(
                font_family=text_style_data.get("font_family", "Calibri"),
                font_size=text_style_data.get("font_size", 18),
                bold=text_style_data.get("bold", False),
                italic=text_style_data.get("italic", False),
                underline=text_style_data.get("underline", False),
                color=text_style_data.get("color", "#000000"),
                align=text_style_data.get("align", "left"),
                valign=text_style_data.get("valign", "top"),
                line_spacing=text_style_data.get("line_spacing", 1.0),
                margin=margin
            )

        # If shape has text with placeholders, create a text element instead
        # (shapes with text should be rendered as textboxes, not shapes with text)
        if has_text_placeholder:
            # Create text element (textbox will serve as the "shape" with text)
            replaced_text = replace_placeholders(
                element_text, slide_title, slide_content)
            font = Font(
                size=text_style.font_size if text_style else (
                    44 if role == "title" else 18),
                family=text_style.font_family if text_style else "Calibri",
                color=text_style.color if text_style else "#000000"
            )

            text_element = TextElement(
                type="text",
                role=role,
                content=replaced_text,
                position=position,
                size=size,
                font=font,
                z_index=z_index,
                text_style=text_style
            )
            elements.append(text_element)
        else:
            # Just create the shape
            shape_element = ShapeElement(
                type="shape",
                shape_type=shape_type,
                fill_color=fill.color if fill else fill_color,
                position=position,
                size=size,
                z_index=z_index,
                border=element.get("border"),
                fill=fill,
                line=line,
                text_style=text_style
            )
            elements.append(shape_element)

    elif element_type == "text":
        # Text element - replace placeholders
        text_content = element.get("text", element.get("content", ""))
        replaced_text = replace_placeholders(
            text_content, slide_title, slide_content)

        # Extract text_style from element
        text_style_data = element.get("text_style", {})
        text_style = None
        if text_style_data:
            margin_data = text_style_data.get("margin", {})
            margin = Margin(
                top=margin_data.get("top", 0.0),
                right=margin_data.get("right", 0.0),
                bottom=margin_data.get("bottom", 0.0),
                left=margin_data.get("left", 0.0),
                unit=margin_data.get("unit", "inches")
            ) if margin_data else None

            text_style = TextStyle(
                font_family=text_style_data.get("font_family", "Calibri"),
                font_size=text_style_data.get("font_size", 18),
                bold=text_style_data.get("bold", False),
                italic=text_style_data.get("italic", False),
                underline=text_style_data.get("underline", False),
                color=text_style_data.get("color", "#000000"),
                align=text_style_data.get("align", "left"),
                valign=text_style_data.get("valign", "top"),
                line_spacing=text_style_data.get("line_spacing", 1.0),
                margin=margin
            )

        # Fallback to old font structure for compatibility
        font_dict = element.get("font", {})
        font = Font(
            size=text_style.font_size if text_style else font_dict.get(
                "size", 44 if role == "title" else 18),
            family=text_style.font_family if text_style else font_dict.get(
                "family", "Calibri"),
            color=text_style.color if text_style else font_dict.get(
                "color", "#000000")
        )

        text_element = TextElement(
            type="text",
            role=role,
            content=replaced_text,
            position=position,
            size=size,
            font=font,
            z_index=z_index,
            text_style=text_style
        )
        elements.append(text_element)

    elif element_type == "image":
        # Use path property if available, otherwise fall back to source
        image_source = element.get("path") or element.get("source")

        image_element = ImageElement(
            type="image",
            source=image_source,
            image_prompt=element.get("image_prompt"),
            content=element.get("content"),
            position=position,
            size=size,
            z_index=z_index,
            border=element.get("border")
        )
        elements.append(image_element)

    return elements


def merge_layout_and_content(layout_path: str, content_path: str) -> PresentationData:
    """Merge layout.json and content.json into a PresentationData object.

    Args:
        layout_path: Path to layout.json file
        content_path: Path to content.json file

    Returns:
        PresentationData object ready for rendering
    """
    data = load_layout_and_content(layout_path, content_path)
    layout = data["layout"]
    content = data["content"]

    # Extract presentation metadata
    pres_meta = layout.get("presentation", {})
    dimensions = pres_meta.get("dimensions", {})

    presentation_meta = PresentationMeta(
        title=content.get("summary", "Presentation")[:50] or "Presentation",
        dimensions=Dimensions(
            width=dimensions.get("width", 10.0),
            height=dimensions.get("height", 7.5)
        )
    )

    # Extract theme if present
    theme_dict = layout.get("theme", {})
    theme = Theme(
        primary_color=theme_dict.get("primary_color", "#1F4E78"),
        secondary_color=theme_dict.get("secondary_color", "#FFFFFF"),
        accent_color=theme_dict.get("accent_color", "#FFC000"),
        background_color=theme_dict.get("background_color", "#FFFFFF")
    )

    # Process slides
    layout_slides = layout.get("slides", [])
    content_slides = content.get("slides", [])

    if not layout_slides:
        raise ValueError("No slides found in layout.json")

    slides = []

    for idx, layout_slide in enumerate(layout_slides):
        slide_number = layout_slide.get("slide_number", idx + 1)
        layout_type = layout_slide.get("layout_type", "full")

        # Get corresponding content (by index)
        slide_content = content_slides[idx] if idx < len(
            content_slides) else {}
        slide_title = slide_content.get("slide title", f"Slide {slide_number}")
        slide_content_text = slide_content.get("slide content", "")

        # Process elements
        layout_elements = layout_slide.get("elements", [])
        model_elements = []

        for layout_element in layout_elements:
            converted_elements = convert_layout_element_to_model_element(
                layout_element,
                slide_title,
                slide_content_text
            )
            model_elements.extend(converted_elements)

        # Create slide
        slide = Slide(
            slide_number=slide_number,
            layout_type=layout_type,
            background=Background(color=None, image=None),
            elements=model_elements
        )

        slides.append(slide)

    # Create PresentationData
    presentation_data = PresentationData(
        presentation=presentation_meta,
        theme=theme,
        slides=slides
    )

    return presentation_data
