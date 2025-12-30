from pptx.util import Inches


def resolve_layout(prs, slide_data):
    width = prs.slide_width
    height = prs.slide_height

    regions = {}

    if slide_data.layout_type == "comparison_slide":
        half_width = width // 2
        regions = {
            "left": {
                "x": Inches(0),
                "y": Inches(0),
                "width": half_width,
                "height": height
            },
            "right": {
                "x": half_width,
                "y": Inches(0),
                "width": half_width,
                "height": height
            }
        }

    # Always have a fallback region
    regions["full"] = {
        "x": Inches(0),
        "y": Inches(0),
        "width": width,
        "height": height
    }

    return regions
