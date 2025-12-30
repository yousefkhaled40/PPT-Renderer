# PPT Renderer LLM Agent

An intelligent agent that uses LLM (Large Language Model) capabilities to create PowerPoint presentations through natural language instructions.

## Overview

The PPT Renderer Agent leverages LangChain and LangGraph to orchestrate an LLM that can:
- Understand natural language descriptions of presentations
- Use tools to create presentations, slides, and elements
- Automatically structure and render PowerPoint files

## Architecture

The agent consists of three main components:

1. **Tools** (`agent/tools.py`): Wraps all functions from `models/`, `renderer/`, and `utils/` into LangChain tools that the LLM can use
2. **Orchestrator** (`agent/orchestrator.py`): Manages the agent's workflow using LangGraph
3. **Main** (`agent/main.py`): Command-line interface for the agent

## Available Tools

The agent has access to the following tools:

- `create_presentation_meta`: Set presentation title, dimensions, and theme colors
- `add_slide`: Add a new slide with layout type and background
- `add_text_element`: Add text elements with markdown support
- `add_image_element`: Add images (from file or generate from prompt)
- `add_shape_element`: Add shapes (rectangles, etc.)
- `build_and_save_presentation`: Build and save the final presentation
- `get_presentation_state`: Check current state of the presentation
- `reset_presentation_state`: Start a new presentation

## Installation

Ensure you have the required dependencies:

```bash
pip install -r requirements.txt
# or
uv sync
```

You'll also need Ollama installed and running with a model (e.g., `llama3.2`):

```bash
# Install Ollama from https://ollama.ai
ollama pull llama3.2
```

## Usage

### Command Line

#### Single Prompt Mode

```bash
python -m agent.main "Create a presentation about Python with 3 slides"
```

#### Interactive Mode

```bash
python -m agent.main --interactive
```

#### With Custom Model

```bash
python -m agent.main --model llama3.1 "Create a sales presentation"
```

### Python API

```python
from agent.orchestrator import create_agent

# Create agent
agent = create_agent(model_name="llama3.2", temperature=0.7)

# Create presentation
prompt = """
Create a presentation about "Machine Learning" with:
- Title slide
- Overview slide with bullet points
- Conclusion slide
Save to "ml_presentation.pptx"
"""

response = agent.run(prompt)
print(response)
```

### Streaming Mode

```python
from agent.orchestrator import create_agent

agent = create_agent()

for event in agent.stream("Create a 3-slide presentation about AI"):
    for node_name, node_output in event.items():
        if node_name == "agent":
            messages = node_output.get("messages", [])
            for msg in messages:
                if hasattr(msg, "content") and msg.content:
                    print(msg.content)
```

## Example Prompts

### Simple Presentation

```
Create a presentation titled "Introduction to Python" with 3 slides:
1. Title slide
2. Features slide with bullet points
3. Conclusion slide
Save to "python_intro.pptx"
```

### Detailed Presentation

```
Create a professional business presentation titled "Q4 Sales Report" with:
- Title slide with subtitle "Year-End Review"
- Overview slide with key metrics
- Comparison slide showing Q3 vs Q4
- Conclusion slide
Use colors: primary #1F4E78, accent #FFC000
Save to "sales_report.pptx"
```

### Presentation with Images

```
Create a presentation about "Nature Photography" with:
- Title slide with an image prompt: "beautiful landscape photography"
- Content slide with text about photography techniques
- Image slide with another image
Save to "photography.pptx"
```

## How It Works

1. **User Input**: You provide a natural language description
2. **LLM Processing**: The LLM analyzes the request and decides which tools to use
3. **Tool Execution**: Tools are called to build the presentation structure
4. **Rendering**: The presentation is built using the existing renderer functions
5. **Output**: A PowerPoint file is generated

## State Management

The agent maintains a global state (`PresentationState`) that tracks:
- Presentation metadata (title, dimensions, theme)
- List of slides with their elements
- Current presentation object

You can check the state at any time using the `get_presentation_state` tool, or reset it with `reset_presentation_state`.

## Integration with Existing Codebase

The agent seamlessly integrates with the existing PPT renderer:
- Uses `models/` for data structures
- Uses `renderer/` for rendering logic
- Uses `utils/` for normalization and utilities

All existing functions are wrapped as tools, so the agent has full access to the renderer's capabilities.

## Troubleshooting

### Model Not Found

If you get an error about the model not being found:
```bash
ollama pull llama3.2
```

### Ollama Not Running

Make sure Ollama is running:
```bash
ollama serve
```

### Import Errors

Ensure all dependencies are installed:
```bash
pip install langchain langchain-ollama langgraph pydantic python-pptx
```

## Advanced Usage

### Custom Model Configuration

```python
from agent.orchestrator import PPTRendererAgent

agent = PPTRendererAgent(
    model_name="llama3.1",
    temperature=0.5  # Lower temperature for more deterministic output
)
```

### Direct Tool Access

You can also use the tools directly:

```python
from agent.tools import create_presentation_meta, add_slide, add_text_element, build_and_save_presentation

# Create presentation
create_presentation_meta.invoke({
    "title": "My Presentation",
    "width": 10.0,
    "height": 7.5
})

# Add slide
add_slide.invoke({
    "slide_number": 1,
    "layout_type": "title_slide"
})

# Add text
add_text_element.invoke({
    "slide_number": 1,
    "content": "Hello World",
    "role": "title"
})

# Build and save
build_and_save_presentation.invoke({
    "output_path": "output.pptx"
})
```

## License

Same as the main project.

