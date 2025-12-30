"""LLM Agent Orchestrator for PPT Renderer using LangChain and LangGraph."""

from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from agent.tools import PPT_RENDERER_TOOLS


class AgentState(TypedDict):
    """State for the agent graph."""
    messages: Annotated[Sequence[BaseMessage], lambda x, y: x + y]


class PPTRendererAgent:
    """LLM Agent that uses tools to create PowerPoint presentations."""

    def __init__(self, model_name: str = "qwen3:4b", temperature: float = 0):
        """Initialize the agent.

        Args:
            model_name: Name of the Ollama model to use (default: "qwen3:4b")
            temperature: Temperature for the LLM (default: 0)
        """
        self.llm = ChatOllama(
            model=model_name,
            temperature=temperature,
        )

        # Bind tools to the LLM
        self.llm_with_tools = self.llm.bind_tools(PPT_RENDERER_TOOLS)

        # Create tool node
        self.tool_node = ToolNode(PPT_RENDERER_TOOLS)

        # Build the graph
        self.graph = self._build_graph()
        self.app = self.graph.compile()

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state graph."""
        graph = StateGraph(AgentState)

        # Add nodes
        graph.add_node("agent", self._call_agent)
        graph.add_node("tools", self.tool_node)

        # Set entry point
        graph.set_entry_point("agent")

        # Add edges
        graph.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue": "tools",
                "end": END
            }
        )
        graph.add_edge("tools", "agent")

        return graph

    def _call_agent(self, state: AgentState) -> AgentState:
        """Call the LLM agent."""
        messages = state["messages"]
        response = self.llm_with_tools.invoke(messages)
        return {"messages": [response]}

    def _should_continue(self, state: AgentState) -> str:
        """Determine if we should continue to tools or end."""
        messages = state["messages"]
        last_message = messages[-1]

        # If the last message has tool calls, continue to tools
        # Check multiple possible attributes for tool calls
        has_tool_calls = (
            (hasattr(last_message, "tool_calls") and last_message.tool_calls) or
            (hasattr(last_message, "tool_call_chunks") and last_message.tool_call_chunks) or
            (hasattr(last_message, "additional_kwargs") and
             "tool_calls" in getattr(last_message, "additional_kwargs", {}))
        )

        if has_tool_calls:
            return "continue"
        return "end"

    def run(self, user_input: str, config: dict = None) -> str:
        """Run the agent with user input.

        Args:
            user_input: Natural language description of what presentation to create
            config: Optional configuration for the graph execution

        Returns:
            The final response from the agent
        """
        initial_state = {
            "messages": [HumanMessage(content=user_input)]
        }

        config = config or {}
        result = self.app.invoke(initial_state, config)

        # Get the last message
        last_message = result["messages"][-1]
        return last_message.content if hasattr(last_message, "content") else str(last_message)

    def stream(self, user_input: str, config: dict = None):
        """Stream the agent's responses.

        Args:
            user_input: Natural language description of what presentation to create
            config: Optional configuration for the graph execution

        Yields:
            Messages from the agent as they are generated
        """
        initial_state = {
            "messages": [HumanMessage(content=user_input)]
        }

        config = config or {}
        for event in self.app.stream(initial_state, config):
            yield event


def create_agent(model_name: str = "qwen3:4b", temperature: float = 0) -> PPTRendererAgent:
    """Factory function to create a PPT Renderer agent.

    Args:
        model_name: Name of the Ollama model to use
        temperature: Temperature for the LLM

    Returns:
        A configured PPTRendererAgent instance
    """
    return PPTRendererAgent(model_name=model_name, temperature=temperature)
