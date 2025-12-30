from pptx.dml.color import RGBColor
from .layout_resolver import resolve_layout


def render_background(slide, bg):
    if bg.color:
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string(
            bg.color.replace("#", "")
        )


def render_slide(prs, slide_data):
    # Use blank layout (index 6) to have full control over element positioning
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    render_background(slide, slide_data.background)

    # Note: layout_regions is set but may not be used - we position elements explicitly
    # slide.layout_regions = resolve_layout(prs, slide_data)

    return slide


# def render_slide(prs, slide_data):
#     slide = prs.slides.add_slide(prs.slide_layouts[6])
#     render_background(slide, slide_data.background)

#     slide.layout_regions = resolve_layout(slide, slide_data)

#     return slide
