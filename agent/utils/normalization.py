def normalize_slide(slide):
    slide.elements = sorted(slide.elements, key=lambda e: e.z_index)
    return slide
