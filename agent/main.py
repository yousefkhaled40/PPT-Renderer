"""Main entry point for the PPT Renderer LLM Agent."""

from agent.tools import load_layout_and_content_files
import os
import argparse
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Import tools (needed for both direct and agent modes)


def main():
    """Main function to run the PPT Renderer agent."""
    parser = argparse.ArgumentParser(
        description="LLM Agent for creating PowerPoint presentations from layout.json and content.json"
    )
    parser.add_argument(
        "--layout",
        type=str,
        default="agent/layout.json",
        help="Path to layout.json file (default: agent/layout.json)"
    )
    parser.add_argument(
        "--content",
        type=str,
        default="agent/content.json",
        help="Path to content.json file (default: agent/content.json)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output.pptx",
        help="Output file path for the presentation (default: output.pptx)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="qwen3:4b",
        help="Ollama model name to use (default: qwen3:4b)"
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0,
        help="Temperature for the LLM (default: 0)"
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run in interactive mode (chat with the agent)"
    )
    parser.add_argument(
        "--direct",
        action="store_true",
        help="Directly build presentation without LLM (faster, no agent interaction)"
    )

    args = parser.parse_args()

    # Check if files exist
    if not os.path.exists(args.layout):
        print(f"Error: Layout file not found: {args.layout}")
        return

    if not os.path.exists(args.content):
        print(f"Error: Content file not found: {args.content}")
        return

    # Direct mode: just merge and build without LLM
    if args.direct:
        print(f"Loading layout from: {args.layout}")
        print(f"Loading content from: {args.content}")
        print(f"Building presentation...")

        result = load_layout_and_content_files.invoke({
            "layout_path": args.layout,
            "content_path": args.content,
            "output_path": args.output,
            "analyze_colors": True
        })

        print(f"\n{result}")
        print(f"\nPresentation saved to: {args.output}")
        return

    # Create agent (only import when needed)
    from agent.orchestrator import create_agent
    agent = create_agent(model_name=args.model, temperature=args.temperature)

    if args.interactive:
        # Interactive mode
        print("PPT Renderer Agent - Interactive Mode")
        print("Type 'quit' or 'exit' to end the session")
        print("Type 'reset' to start a new presentation")
        print("-" * 50)

        while True:
            try:
                user_input = input("\nYou: ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ["quit", "exit"]:
                    print("Goodbye!")
                    break

                if user_input.lower() == "reset":
                    from agent.tools import reset_presentation_state
                    result = reset_presentation_state.invoke({})
                    print(f"Agent: {result}")
                    continue

                # Run agent
                response = agent.run(user_input)
                print(f"Agent: {response}")

            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")

    else:
        # Default mode: use layout and content files
        print(f"Loading layout from: {args.layout}")
        print(f"Loading content from: {args.content}")
        print("-" * 50)

        # Create prompt for the agent
        prompt = f"""Load the layout from '{args.layout}' and content from '{args.content}', then build and save the presentation to '{args.output}'.

Simply call load_layout_and_content_files to process the files and create the PowerPoint presentation. The layout.json already contains all the styling and color information needed."""

        # Use agent to load and process the layout
        print("Processing layout with agent...")
        response = agent.run(prompt)
        print(f"Agent: {response}")
        print(f"\nPresentation saved to: {args.output}")


if __name__ == "__main__":
    main()
