"""Tools for the LLM agent to interact with the PPT renderer system."""

import json
import os
from typing import Dict, List, Optional, Any
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from agent.models.presentation import PresentationData, PresentationMeta, Theme, Dimensions
from agent.models.slide import Slide, Background
from agent.models.elements import TextElement, ImageElement, ShapeElement, Font
from agent.models.base import Position, Size
from agent.renderer.presentation_builder import build_presentation
from agent.renderer.slide_renderer import render_slide
from agent.renderer.element_dispatcher import render_elements
from agent.utils.normalization import normalize_slide
from agent.renderer.image_resolver import resolve_image
from agent.layout_content_merger import merge_layout_and_content


class PresentationState(BaseModel):
    """State object to track the presentation being built."""
    presentation_meta: Optional[PresentationMeta] = None
    theme: Optional[Theme] = None
    slides: List[Slide] = Field(default_factory=list)
    # python-pptx Presentation object
    current_presentation: Optional[Any] = None


# Global state for the agent session
_state = PresentationState()


@tool
def create_presentation_meta(
    title: str,
    width: float = 10.0,
    height: float = 7.5,
    primary_color: str = "#1F4E78",
    secondary_color: str = "#FFFFFF",
    accent_color: str = "#FFC000",
    background_color: str = "#FFFFFF"
) -> str:
    """Create or update the presentation metadata including title, dimensions, and theme.

    Args:
        title: The title of the presentation
        width: Slide width in inches (default: 10.0)
        height: Slide height in inches (default: 7.5)
        primary_color: Primary theme color in hex format (default: "#1F4E78")
        secondary_color: Secondary theme color in hex format (default: "#FFFFFF")
        accent_color: Accent theme color in hex format (default: "#FFC000")
        background_color: Background color in hex format (default: "#FFFFFF")

    Returns:
        A confirmation message with the presentation metadata.
    """
    global _state

    dimensions = Dimensions(width=width, height=height)
    _state.presentation_meta = PresentationMeta(
        title=title, dimensions=dimensions)
    _state.theme = Theme(
        primary_color=primary_color,
        secondary_color=secondary_color,
        accent_color=accent_color,
        background_color=background_color
    )

    return f"Created presentation metadata: '{title}' ({width}x{height} inches) with theme colors set."


@tool
def add_slide(
    slide_number: int,
    layout_type: str = "full",
    background_color: Optional[str] = None,
    background_image: Optional[str] = None
) -> str:
    """Add a new slide to the presentation.

    Args:
        slide_number: The slide number (1-indexed)
        layout_type: Layout type (e.g., "title_slide", "bullet_list", "comparison_slide", "full")
        background_color: Background color in hex format (optional)
        background_image: Path to background image file (optional)

    Returns:
        A confirmation message with the slide number.
    """
    global _state

    background = Background(color=background_color, image=background_image)
    slide = Slide(
        slide_number=slide_number,
        layout_type=layout_type,
        background=background,
        elements=[]
    )

    _state.slides.append(slide)
    return f"Added slide {slide_number} with layout type '{layout_type}'."


@tool
def add_text_element(
    slide_number: int,
    content: str,
    role: str = "body",
    x: float = 0.5,
    y: float = 1.0,
    width: float = 9.0,
    height: float = 1.5,
    font_size: int = 18,
    font_family: str = "Calibri",
    font_color: str = "#000000",
    z_index: int = 1
) -> str:
    """Add a text element to a slide.

    Args:
        slide_number: The slide number to add the element to (1-indexed)
        content: The text content (supports markdown: # headings, - bullets, **bold**, *italic*)
        role: Text role ("title", "body", "bullet", "bullet_point")
        x: X position in inches (default: 0.5)
        y: Y position in inches (default: 1.0)
        width: Width in inches (default: 9.0)
        height: Height in inches (default: 1.5)
        font_size: Font size in points (default: 18)
        font_family: Font family name (default: "Calibri")
        font_color: Font color in hex format (default: "#000000")
        z_index: Z-index for layering (default: 1)

    Returns:
        A confirmation message.
    """
    global _state

    slide = next(
        (s for s in _state.slides if s.slide_number == slide_number), None)
    if not slide:
        return f"Error: Slide {slide_number} not found. Create it first using add_slide."

    position = Position(x=x, y=y)
    size = Size(width=width, height=height)
    font = Font(size=font_size, family=font_family, color=font_color)

    text_element = TextElement(
        type="text",
        role=role,
        content=content,
        position=position,
        size=size,
        font=font,
        z_index=z_index
    )

    slide.elements.append(text_element)
    return f"Added text element to slide {slide_number} with role '{role}'."


@tool
def add_image_element(
    slide_number: int,
    source: Optional[str] = None,
    image_prompt: Optional[str] = None,
    x: float = 0.5,
    y: float = 1.0,
    width: float = 4.0,
    height: float = 3.0,
    z_index: int = 1
) -> str:
    """Add an image element to a slide.

    Args:
        slide_number: The slide number to add the element to (1-indexed)
        source: Path to image file (optional, if not provided, image_prompt will be used)
        image_prompt: Prompt for generating an image (optional, used if source not provided)
        x: X position in inches (default: 0.5)
        y: Y position in inches (default: 1.0)
        width: Width in inches (default: 4.0)
        height: Height in inches (default: 3.0)
        z_index: Z-index for layering (default: 1)

    Returns:
        A confirmation message.
    """
    global _state

    slide = next(
        (s for s in _state.slides if s.slide_number == slide_number), None)
    if not slide:
        return f"Error: Slide {slide_number} not found. Create it first using add_slide."

    if not source and not image_prompt:
        return "Error: Either 'source' or 'image_prompt' must be provided."

    position = Position(x=x, y=y)
    size = Size(width=width, height=height)

    image_element = ImageElement(
        type="image",
        source=source,
        image_prompt=image_prompt,
        position=position,
        size=size,
        z_index=z_index
    )

    slide.elements.append(image_element)
    return f"Added image element to slide {slide_number}."


@tool
def add_shape_element(
    slide_number: int,
    shape_type: str = "rectangle",
    fill_color: str = "#FFFFFF",
    x: float = 0.5,
    y: float = 0.5,
    width: float = 1.0,
    height: float = 1.0,
    z_index: int = 0
) -> str:
    """Add a shape element to a slide.

    Args:
        slide_number: The slide number to add the element to (1-indexed)
        shape_type: Type of shape (default: "rectangle")
        fill_color: Fill color in hex format (default: "#FFFFFF")
        x: X position in inches (default: 0.5)
        y: Y position in inches (default: 0.5)
        width: Width in inches (default: 1.0)
        height: Height in inches (default: 1.0)
        z_index: Z-index for layering (default: 0)

    Returns:
        A confirmation message.
    """
    global _state

    slide = next(
        (s for s in _state.slides if s.slide_number == slide_number), None)
    if not slide:
        return f"Error: Slide {slide_number} not found. Create it first using add_slide."

    position = Position(x=x, y=y)
    size = Size(width=width, height=height)

    shape_element = ShapeElement(
        type="shape",
        shape_type=shape_type,
        fill_color=fill_color,
        position=position,
        size=size,
        z_index=z_index
    )

    slide.elements.append(shape_element)
    return f"Added shape element to slide {slide_number}."


@tool
def build_and_save_presentation(output_path: str = "output.pptx") -> str:
    """Build the presentation from the current state and save it to a file.

    This function:
    1. Creates the presentation object
    2. Normalizes all slides
    3. Resolves images
    4. Renders all slides and elements
    5. Saves to the output file

    Args:
        output_path: Path where the presentation will be saved (default: "output.pptx")

    Returns:
        A confirmation message with the output path.
    """
    global _state

    if not _state.presentation_meta:
        return "Error: Presentation metadata not set. Use create_presentation_meta first."

    if not _state.slides:
        return "Error: No slides added. Use add_slide to add slides first."

    # Build presentation
    prs = build_presentation(_state.presentation_meta)
    _state.current_presentation = prs

    # Process each slide
    for slide_data in _state.slides:
        slide_data = normalize_slide(slide_data)

        # Resolve images first
        for el in slide_data.elements:
            if el.type == "image":
                resolve_image(el)

        # Render slide and elements
        slide = render_slide(prs, slide_data)
        render_elements(slide, slide_data)

    # Save presentation
    prs.save(output_path)

    return f"Presentation built and saved to '{output_path}' with {len(_state.slides)} slides."


@tool
def get_presentation_state() -> str:
    """Get the current state of the presentation being built.

    Returns:
        A JSON string describing the current presentation state.
    """
    global _state

    state_dict = {
        "presentation_meta": _state.presentation_meta.model_dump() if _state.presentation_meta else None,
        "theme": _state.theme.model_dump() if _state.theme else None,
        "slides_count": len(_state.slides),
        "slides": [
            {
                "slide_number": s.slide_number,
                "layout_type": s.layout_type,
                "elements_count": len(s.elements)
            }
            for s in _state.slides
        ]
    }

    return json.dumps(state_dict, indent=2)


@tool
def analyze_content_for_theme(content_summary: str) -> str:
    """Analyze the presentation content and suggest appropriate color themes.

    This tool analyzes the content summary and slide titles to determine the most
    appropriate color scheme based on the topic, mood, and context of the presentation.

    Args:
        content_summary: The summary text from content.json describing the presentation

    Returns:
        A JSON string with suggested color theme including primary, secondary, accent, and background colors
    """
    # This function will be called by the LLM to analyze content and suggest colors
    # The actual analysis happens in the LLM's reasoning, but we provide guidance

    return """Please analyze the content summary and suggest a professional color theme that matches the presentation's topic and tone.

    Consider:
    - Topic: What is the main subject? (tech, business, education, healthcare, etc.)
    - Tone: Professional, creative, serious, energetic, calm, etc.
    - Industry: Choose colors appropriate for the field
    - Readability: Ensure good contrast between text and background

    Return a JSON object with these hex color codes:
    {
        "primary_color": "#HEXCODE",
        "secondary_color": "#HEXCODE",
        "accent_color": "#HEXCODE",
        "background_color": "#HEXCODE",
        "reasoning": "Brief explanation of why these colors were chosen"
    }

    Example themes:
    - Tech/AI: Blues and grays (#1F4E78, #FFFFFF, #00AEEF, #F8F9FA)
    - Healthcare: Greens and whites (#2E7D32, #FFFFFF, #4CAF50, #F5F5F5)
    - Finance: Blues and whites (#1565C0, #FFFFFF, #1976D2, #FAFAFA)
    - Education: Warm colors (#FF6B35, #FFFFFF, #FF8C42, #FFF8F3)
    """


@tool
def set_presentation_theme(
    primary_color: str,
    secondary_color: str,
    accent_color: str,
    background_color: str,
    reasoning: str = ""
) -> str:
    """Set the presentation color theme based on content analysis.

    Args:
        primary_color: Main theme color (hex format, e.g., "#1F4E78")
        secondary_color: Secondary color, usually light (hex format)
        accent_color: Accent/highlight color (hex format)
        background_color: Background color (hex format)
        reasoning: Optional explanation for the color choices

    Returns:
        Confirmation message with the applied theme
    """
    global _state

    # Validate hex colors
    import re
    hex_pattern = r'^#[0-9A-Fa-f]{6}$'

    colors = {
        "primary_color": primary_color,
        "secondary_color": secondary_color,
        "accent_color": accent_color,
        "background_color": background_color
    }

    invalid_colors = []
    for name, color in colors.items():
        if not re.match(hex_pattern, color):
            invalid_colors.append(f"{name}: {color}")

    if invalid_colors:
        return f"Error: Invalid hex color format(s): {', '.join(invalid_colors)}. Use format #RRGGBB."

    # Update theme
    _state.theme = Theme(
        primary_color=primary_color,
        secondary_color=secondary_color,
        accent_color=accent_color,
        background_color=background_color
    )

    result = f"Applied presentation theme:\n"
    result += f"• Primary: {primary_color}\n"
    result += f"• Secondary: {secondary_color}\n"
    result += f"• Accent: {accent_color}\n"
    result += f"• Background: {background_color}\n"

    if reasoning:
        result += f"\nReasoning: {reasoning}"

    return result


@tool
def reset_presentation_state() -> str:
    """Reset the presentation state to start fresh.

    Returns:
        A confirmation message.
    """
    global _state
    _state = PresentationState()
    return "Presentation state reset. Ready to create a new presentation."


@tool
def load_layout_and_content_files(layout_path: str, content_path: str, output_path: str = "output.pptx", analyze_colors: bool = False) -> str:
    """Load layout.json and content.json files, merge them, and build the presentation.

    This is the main function to use when you have layout and content JSON files.
    It will:
    1. Load both JSON files
    2. Optionally analyze content for appropriate color theme
    3. Merge layout structure with content text
    4. Replace placeholders ({{TITLE}}, {{CONTENT}}) with actual content
    5. Build and save the presentation

    Args:
        layout_path: Path to layout.json file (contains design/structure)
        content_path: Path to content.json file (contains slide titles and content)
        output_path: Path where the presentation will be saved (default: "output.pptx")
        analyze_colors: Whether to analyze content and apply dynamic colors (default: False)

    Returns:
        A confirmation message with the output path and number of slides.
    """
    global _state

    try:
        # Load content for potential color analysis
        with open(content_path, 'r', encoding='utf-8') as f:
            content_data = json.load(f)

        # Merge layout and content first
        presentation_data = merge_layout_and_content(layout_path, content_path)

        # Analyze content for colors if requested
        if analyze_colors and content_data.get('summary'):
            # Simple heuristic-based color selection based on content
            summary = content_data['summary'].lower()

            # AI/Tech theme
            if any(word in summary for word in ['ai', 'artificial intelligence', 'machine learning', 'neural', 'algorithm']):
                theme_colors = {
                    'primary_color': '#1F4E78',  # Deep blue
                    'secondary_color': '#FFFFFF', # White
                    'accent_color': '#00AEEF',   # Bright blue
                    'background_color': '#F8F9FA' # Light gray
                }
                reasoning = "AI/Technology theme - Professional blue colors suitable for tech presentations"
            # Healthcare theme
            elif any(word in summary for word in ['health', 'medical', 'patient', 'treatment', 'care']):
                theme_colors = {
                    'primary_color': '#2E7D32',  # Dark green
                    'secondary_color': '#FFFFFF', # White
                    'accent_color': '#4CAF50',   # Light green
                    'background_color': '#F5F5F5' # Light gray
                }
                reasoning = "Healthcare theme - Calming green colors appropriate for medical content"
            # Finance theme
            elif any(word in summary for word in ['finance', 'business', 'investment', 'market', 'profit']):
                theme_colors = {
                    'primary_color': '#1565C0',  # Professional blue
                    'secondary_color': '#FFFFFF', # White
                    'accent_color': '#1976D2',   # Medium blue
                    'background_color': '#FAFAFA' # Light gray
                }
                reasoning = "Finance/Business theme - Trustworthy blue colors for financial presentations"
            # Education theme
            elif any(word in summary for word in ['education', 'learning', 'teaching', 'student']):
                theme_colors = {
                    'primary_color': '#FF6B35',  # Warm orange
                    'secondary_color': '#FFFFFF', # White
                    'accent_color': '#FF8C42',   # Light orange
                    'background_color': '#FFF8F3' # Cream
                }
                reasoning = "Education theme - Warm, inviting colors that encourage learning"
            # Default professional theme
            else:
                theme_colors = {
                    'primary_color': '#2C3E50',  # Dark blue-gray
                    'secondary_color': '#FFFFFF', # White
                    'accent_color': '#3498DB',   # Bright blue
                    'background_color': '#F8F9FA' # Light gray
                }
                reasoning = "Professional theme - Versatile colors suitable for general presentations"

            # Apply the custom theme
            _state.theme = Theme(**theme_colors)
            print(f"Applied content-based theme: {reasoning}")
        else:
            # Use default theme from layout
            _state.theme = presentation_data.theme

        # Update state
        _state.presentation_meta = presentation_data.presentation
        _state.slides = presentation_data.slides

        # Build presentation
        prs = build_presentation(_state.presentation_meta)
        _state.current_presentation = prs

        # Process each slide
        for slide_data in _state.slides:
            slide_data = normalize_slide(slide_data)

            # Resolve images first
            for el in slide_data.elements:
                if el.type == "image":
                    resolve_image(el)

            # Render slide and elements
            slide = render_slide(prs, slide_data)
            render_elements(slide, slide_data)

        # Save presentation
        try:
            prs.save(output_path)
        except PermissionError:
            # File might be open in another program
            import time
            # Try with a timestamped filename
            timestamp = int(time.time())
            new_output_path = f"{os.path.splitext(output_path)[0]}_{timestamp}.pptx"
            prs.save(new_output_path)
            return f"Presentation built and saved to '{new_output_path}' (original file was locked, used timestamped name) with {len(_state.slides)} slides from layout and content files."
        except Exception as save_error:
            return f"Error saving presentation to '{output_path}': {str(save_error)}. Please close the file if it's open in another program."

        return f"Presentation built and saved to '{output_path}' with {len(_state.slides)} slides from layout and content files."

    except Exception as e:
        return f"Error loading and merging files: {str(e)}"


# Export all tools
PPT_RENDERER_TOOLS = [
    load_layout_and_content_files,
    analyze_content_for_theme,
    set_presentation_theme,
    create_presentation_meta,
    add_slide,
    add_text_element,
    add_image_element,
    add_shape_element,
    build_and_save_presentation,
    get_presentation_state,
    reset_presentation_state,
]
