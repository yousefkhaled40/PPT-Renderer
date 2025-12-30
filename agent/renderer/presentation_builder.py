from pptx import Presentation
from pptx.util import Inches


def build_presentation(meta):
    prs = Presentation()
    prs.slide_width = Inches(meta.dimensions.width)
    prs.slide_height = Inches(meta.dimensions.height)
    return prs
