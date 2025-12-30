import os
from pptx.util import Inches
from agent.renderer.image_resolver import is_image_format_supported, convert_to_png_if_needed


def render_image(slide, el, slide_data):
    """Render an image element on a slide.

    Handles unsupported formats by converting them to PNG first.
    """
    if not el.source:
        print(f"[WARN] Image element has no source, skipping")
        return

    # Ensure the image format is supported before rendering
    image_path = el.source
    if not is_image_format_supported(image_path):
        # Try to convert to PNG
        converted = convert_to_png_if_needed(image_path)
        if converted:
            image_path = converted
            el.source = converted  # Update element source
        else:
            print(f"[WARN] Cannot convert unsupported image format: {image_path}, skipping")
            return

    try:
        # Convert dimensions to inches
        left = Inches(el.position.x)
        top = Inches(el.position.y)
        target_width = Inches(el.size.width) if el.size.width and el.size.width > 0 else None
        target_height = Inches(el.size.height) if el.size.height and el.size.height > 0 else None

        # Add the picture - let python-pptx determine initial size
        pic = slide.shapes.add_picture(image_path, left, top)

        # If specific dimensions are requested, resize the picture shape
        if target_width is not None and target_height is not None:
            # Scale to fit within the bounds while maintaining aspect ratio
            pic_aspect = pic.width / pic.height
            target_aspect = target_width / target_height

            if pic_aspect > target_aspect:
                # Image is wider than target - fit by width
                pic.width = target_width
                pic.height = int(target_width / pic_aspect)
            else:
                # Image is taller than target - fit by height
                pic.height = target_height
                pic.width = int(target_height * pic_aspect)

            # Center the image within the target bounds if it's smaller
            if pic.width < target_width:
                extra_width = target_width - pic.width
                pic.left = left + (extra_width // 2)
            if pic.height < target_height:
                extra_height = target_height - pic.height
                pic.top = top + (extra_height // 2)

        elif target_width is not None:
            # Scale maintaining aspect ratio
            aspect_ratio = pic.height / pic.width
            pic.width = target_width
            pic.height = int(target_width * aspect_ratio)
        elif target_height is not None:
            # Scale maintaining aspect ratio
            aspect_ratio = pic.width / pic.height
            pic.height = target_height
            pic.width = int(target_height * aspect_ratio)

    except Exception as e:
        print(f"[WARN] Failed to add image {os.path.basename(image_path)}: {e}, skipping")
        return
