# PPT Renderer Agent - Usage Guide

## Overview

The PPT Renderer Agent now works with two JSON files:
- **layout.json**: Contains the design structure, element positions, sizes, and placeholders
- **content.json**: Contains the actual slide titles and content text

The agent merges these files, replacing placeholders like `{{TITLE}}` and `{{CONTENT}}` with actual content, then builds the presentation.

## Quick Start

### Direct Mode (Fastest - No LLM)

```bash
python -m agent.main --direct --layout agent/layout.json --content agent/content.json --output output.pptx
```

### Agent Mode (Uses LLM)

```bash
python -m agent.main --layout agent/layout.json --content agent/content.json --output output.pptx
```

### With Custom Model

```bash
python -m agent.main --model llama3.2 --layout agent/layout.json --content agent/content.json
```

## File Structure

### layout.json Structure

```json
{
  "presentation": {
    "dimensions": {
      "width": 13.33,
      "height": 7.5,
      "unit": "inches"
    }
  },
  "slides": [
    {
      "slide_number": 1,
      "layout_type": "title",
      "elements": [
        {
          "id": "title_shape_1",
          "type": "shape",
          "role": "title",
          "shape_type": "rounded_rectangle",
          "text": "{{TITLE}}",
          "position": { "x": 0.0625, "y": 0.1875, "unit": "inches" },
          "size": { "width": 12.1875, "height": 2.3125, "unit": "inches" }
        },
        {
          "id": "content_shape_1",
          "type": "shape",
          "role": "content",
          "shape_type": "rounded_rectangle",
          "text": "{{CONTENT}}",
          "position": { "x": 0.0625, "y": 0.4375, "unit": "inches" },
          "size": { "width": 12.1875, "height": 2.3125, "unit": "inches" }
        }
      ]
    }
  ]
}
```

### content.json Structure

```json
{
  "slides": [
    {
      "slide type": "Title slide",
      "slide title": "What is Agentic AI?",
      "slide content": "**Agentic AI** refers to artificial intelligence systems..."
    },
    {
      "slide type": "Bullet point slide",
      "slide title": "Key Features",
      "slide content": "- **Autonomy**: Can operate independently\n- **Decision-making**: Capable of making choices..."
    }
  ],
  "summary": "Agentic AI represents a significant leap forward..."
}
```

## How It Works

1. **Load Files**: Reads both `layout.json` and `content.json`
2. **Match Slides**: Matches slides by index (layout slide 0 → content slide 0)
3. **Replace Placeholders**: 
   - `{{TITLE}}` → replaced with `slide title` from content.json
   - `{{CONTENT}}` → replaced with `slide content` from content.json
4. **Convert Elements**: 
   - Shapes with text placeholders become both a shape (background) and text element (foreground)
   - Images are preserved as-is
   - Text elements get their placeholders replaced
5. **Build Presentation**: Uses the existing renderer functions to create the PPT file

## Command Line Options

- `--layout PATH`: Path to layout.json (default: `agent/layout.json`)
- `--content PATH`: Path to content.json (default: `agent/content.json`)
- `--output PATH`: Output PPTX file path (default: `output.pptx`)
- `--model NAME`: Ollama model name (default: `qwen2.5-coder:7b`)
- `--temperature FLOAT`: LLM temperature (default: `0`)
- `--direct`: Build directly without LLM (faster)
- `--interactive`: Interactive chat mode

## Examples

### Basic Usage

```bash
# Direct mode (recommended for production)
python -m agent.main --direct

# Agent mode (for customization via LLM)
python -m agent.main
```

### Custom Files

```bash
python -m agent.main --direct --layout my_layout.json --content my_content.json --output my_presentation.pptx
```

### Interactive Mode

```bash
python -m agent.main --interactive
```

In interactive mode, you can:
- Ask the agent to modify the presentation
- Use natural language to adjust layouts
- Reset and start over

## Placeholder System

The system supports these placeholders in layout.json elements:

- `{{TITLE}}`: Replaced with the slide's title from content.json
- `{{CONTENT}}`: Replaced with the slide's content from content.json

Placeholders can appear in:
- Shape elements with a `text` field
- Text elements with a `text` or `content` field

## Element Types

### Shapes
- Shapes with text placeholders are rendered as:
  1. A background shape (for styling)
  2. A text element on top (for the actual content)

### Text Elements
- Direct text elements with placeholders get replaced
- Supports markdown formatting (bold, italic, bullets)

### Images
- Images are preserved as-is
- Can have `source` (file path) or `image_prompt` (for generation)

## Troubleshooting

### Files Not Found
Make sure both `layout.json` and `content.json` exist in the specified paths.

### Placeholders Not Replaced
Check that:
- Content slide has `slide title` and `slide content` fields
- Layout element has `text` field with `{{TITLE}}` or `{{CONTENT}}`
- Slides are matched by index (first layout slide → first content slide)

### JSON Syntax Errors
Validate your JSON files:
```bash
python -m json.tool agent/layout.json
python -m json.tool agent/content.json
```

## Integration

The merger function can also be used programmatically:

```python
from agent.layout_content_merger import merge_layout_and_content
from renderer.presentation_builder import build_presentation
from renderer.slide_renderer import render_slide
from renderer.element_dispatcher import render_elements
from utils.normalization import normalize_slide
from renderer.image_resolver import resolve_image

# Merge layout and content
presentation_data = merge_layout_and_content("layout.json", "content.json")

# Build presentation
prs = build_presentation(presentation_data.presentation)

for slide_data in presentation_data.slides:
    slide_data = normalize_slide(slide_data)
    for el in slide_data.elements:
        if el.type == "image":
            resolve_image(el)
    slide = render_slide(prs, slide_data)
    render_elements(slide, slide_data.elements)

prs.save("output.pptx")
```

