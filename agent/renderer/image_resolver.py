import os
from uuid import uuid4

# Folder where generated images will be saved
IMAGE_DIR = "generated_images"

# Supported image formats by python-pptx
SUPPORTED_FORMATS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.wmf'}


def is_image_format_supported(file_path: str) -> bool:
    """Check if image file format is supported by python-pptx.

    Args:
        file_path: Path to image file

    Returns:
        True if format is supported, False otherwise
    """
    # First check actual file format using PIL (more reliable than extension)
    try:
        from PIL import Image
        with Image.open(file_path) as img:
            format_name = img.format
            # PIL format names: PNG, JPEG, GIF, BMP, TIFF, WMF
            # AVIF, WEBP, etc. are not supported
            supported_pil_formats = {
                'PNG', 'JPEG', 'GIF', 'BMP', 'TIFF', 'WMF'}
            if format_name in supported_pil_formats:
                return True
            else:
                # Format is not supported (e.g., AVIF, WEBP)
                return False
    except Exception:
        # If PIL can't open it, check extension as fallback
        pass

    # Fallback: check extension
    ext = os.path.splitext(file_path)[1].lower()
    if ext in SUPPORTED_FORMATS:
        return True

    return False


def convert_to_png_if_needed(file_path: str) -> str:
    """Convert unsupported image format to PNG if possible.

    Args:
        file_path: Path to image file

    Returns:
        Path to PNG file (original or converted)
    """
    if is_image_format_supported(file_path):
        return file_path

    try:
        from PIL import Image
        # Convert to PNG
        img = Image.open(file_path)
        # Convert RGBA to RGB if needed (for JPEG compatibility)
        if img.mode == 'RGBA':
            # Create white background
            rgb_img = Image.new('RGB', img.size, (255, 255, 255))
            # Use alpha channel as mask
            rgb_img.paste(img, mask=img.split()[3])
            img = rgb_img
        elif img.mode != 'RGB':
            img = img.convert('RGB')

        # Save as PNG
        png_path = os.path.splitext(file_path)[0] + '.png'
        img.save(png_path, 'PNG')
        print(f"[INFO] Converted {os.path.basename(file_path)} to PNG format")
        return png_path
    except Exception as e:
        print(f"[WARN] Could not convert {os.path.basename(file_path)}: {e}")
        return None


def create_minimal_png(file_path: str, width: int = 100, height: int = 100, color: tuple = (200, 200, 200)):
    """Create a minimal valid PNG file.

    Args:
        file_path: Path where to save the PNG
        width: Image width in pixels
        height: Image height in pixels
        color: RGB color tuple (default: light gray)
    """
    try:
        from PIL import Image
        # Create a simple colored image
        img = Image.new('RGB', (width, height), color)
        img.save(file_path, 'PNG')
        return True
    except ImportError:
        # Fallback: Create a minimal valid PNG using base64 encoded 1x1 pixel
        # This is a valid 1x1 transparent PNG
        minimal_png = (
            b'\x89PNG\r\n\x1a\n'
            b'\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
            b'\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xdb\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        with open(file_path, "wb") as f:
            f.write(minimal_png)
        return True


def resolve_image(element):
    """
    Resolves the image source for a slide element.
    Uses existing images from generated_images folder - does not create placeholders.

    Steps:
    1. If element.source exists as a file, return it (handles both absolute and relative paths).
    2. If element.image_prompt exists, look for existing images in generated_images folder.
    3. If no existing image found, skip (don't create placeholder).
    4. Sets element.source to the resolved file path.
    """

    # Debug: print what we're trying to resolve
    print(
        f"[DEBUG] Resolving image - source: '{element.source}', prompt: '{getattr(element, 'image_prompt', 'None')}'")

    # 1️⃣ Check if source exists (handle both absolute and relative paths)
    if element.source:
        # Try the source as-is
        if os.path.exists(element.source):
            print(f"[DEBUG] Found source directly: {element.source}")
            # Validate and convert format if needed
            if not is_image_format_supported(element.source):
                converted = convert_to_png_if_needed(element.source)
                if converted:
                    element.source = converted
                    print(f"[DEBUG] Converted to: {converted}")
                    return converted
                else:
                    print(
                        f"[WARN] Unsupported image format: {element.source}, skipping")
                    return None
            print(
                f"[INFO] Using specified image: {os.path.basename(element.source)}")
            return element.source
        else:
            print(f"[DEBUG] Source not found directly: {element.source}")

        # Handle paths starting with /generated_images/ or /generated_images
        if element.source.startswith('/generated_images/') or element.source.startswith('\\generated_images\\'):
            # Extract filename from path
            filename = os.path.basename(element.source)
            gen_path = os.path.join(IMAGE_DIR, filename)
            if os.path.exists(gen_path):
                # Validate and convert format if needed
                if not is_image_format_supported(gen_path):
                    converted = convert_to_png_if_needed(gen_path)
                    if converted:
                        element.source = converted
                        return converted
                    else:
                        print(
                            f"[WARN] Unsupported image format: {gen_path}, skipping")
                        return None
                element.source = gen_path
                return gen_path

        # Try removing leading slash and check
        source_path = element.source.lstrip('/\\')
        if os.path.exists(source_path):
            # Validate and convert format if needed
            if not is_image_format_supported(source_path):
                converted = convert_to_png_if_needed(source_path)
                if converted:
                    element.source = converted
                    return converted
                else:
                    print(
                        f"[WARN] Unsupported image format: {source_path}, skipping")
                    return None
            element.source = source_path
            return source_path

        # Try relative to generated_images folder
        if 'generated_images' in element.source:
            # Extract filename from path
            filename = os.path.basename(element.source)
            gen_path = os.path.join(IMAGE_DIR, filename)
            if os.path.exists(gen_path):
                # Validate and convert format if needed
                if not is_image_format_supported(gen_path):
                    converted = convert_to_png_if_needed(gen_path)
                    if converted:
                        element.source = converted
                        return converted
                    else:
                        print(
                            f"[WARN] Unsupported image format: {gen_path}, skipping")
                        return None
                element.source = gen_path
                return gen_path

    # 2️⃣ If image_prompt exists, look for existing images in generated_images folder
    if getattr(element, "image_prompt", None):
        print(f"[DEBUG] Image prompt exists, looking for images in generated_images")
        # Check if generated_images folder exists and has images
        if os.path.exists(IMAGE_DIR):
            # Get all image files in the folder
            image_files = [
                f for f in os.listdir(IMAGE_DIR)
                if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))
            ]
            print(f"[DEBUG] Found {len(image_files)} image files")

            if image_files:
                # Prefer logo3.png if it exists (as seen in layout.json)
                preferred_file = None
                if 'logo3.png' in image_files:
                    preferred_file = 'logo3.png'
                    print(f"[DEBUG] Found logo3.png, using it as preferred")
                else:
                    # Use the first available supported image
                    for img_file in image_files:
                        img_path = os.path.join(IMAGE_DIR, img_file)
                        if is_image_format_supported(img_path):
                            preferred_file = img_file
                            print(
                                f"[DEBUG] Using first available image: {img_file}")
                            break

                if preferred_file:
                    file_path = os.path.join(IMAGE_DIR, preferred_file)
                    print(f"[DEBUG] Selected file: {file_path}")
                    # Validate and convert format if needed
                    if not is_image_format_supported(file_path):
                        converted = convert_to_png_if_needed(file_path)
                        if converted:
                            element.source = converted
                            print(
                                f"[INFO] Using converted image from generated_images: {os.path.basename(converted)}")
                            return converted
                        else:
                            print(
                                f"[WARN] Could not convert {preferred_file}, skipping")
                            return None

                    print(
                        f"[INFO] Using existing image from generated_images: {os.path.basename(file_path)}")
                    element.source = file_path
                    return file_path

        # No existing images found - skip instead of creating placeholder
        print(
            f"[WARN] No existing image found in {IMAGE_DIR} for prompt: {element.image_prompt[:50]}...")
        return None

    # 3️⃣ No source available, skip
    print(f"[WARN] No source or prompt provided for image element, skipping.")
    return None
