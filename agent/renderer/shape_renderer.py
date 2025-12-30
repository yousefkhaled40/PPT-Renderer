from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.util import Inches
from pptx.dml.color import RGBColor


def render_shape(slide, el, slide_data):
    # Map shape_type to MSO_AUTO_SHAPE_TYPE
    shape_type_map = {
        "rectangle": MSO_AUTO_SHAPE_TYPE.RECTANGLE,
        "rounded_rectangle": MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE,
        "ellipse": MSO_AUTO_SHAPE_TYPE.OVAL,
        "circle": MSO_AUTO_SHAPE_TYPE.OVAL,
        "triangle": MSO_AUTO_SHAPE_TYPE.ISOSCELES_TRIANGLE,
    }

    shape_type = shape_type_map.get(el.shape_type, MSO_AUTO_SHAPE_TYPE.RECTANGLE)

    shape = slide.shapes.add_shape(
        shape_type,
        Inches(el.position.x),
        Inches(el.position.y),
        Inches(el.size.width),
        Inches(el.size.height)
    )

    # Apply fill properties
    if hasattr(el, 'fill') and el.fill:
        if el.fill.opacity < 1.0:
            # Semi-transparent fill
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor.from_string(
                el.fill.color.replace("#", "")
            )
            # Note: python-pptx has limited opacity support for shapes
        else:
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor.from_string(
                el.fill.color.replace("#", "")
            )
    else:
        # Fallback to fill_color property
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(
            el.fill_color.replace("#", "")
        )

    # Apply line properties
    if hasattr(el, 'line') and el.line:
        shape.line.color.rgb = RGBColor.from_string(
            el.line.color.replace("#", "")
        )
        shape.line.width = Inches(el.line.width) if el.line.width > 0 else 0
        # Note: python-pptx has limited opacity support for lines

    # If shape has text_style, it might be a textbox-like shape
    # For now, we'll just handle the visual styling
