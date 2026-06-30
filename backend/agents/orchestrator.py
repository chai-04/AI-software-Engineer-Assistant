from langgraph.graph import StateGraph, END
from .state import AgentState
from .planner import run_planner
from .research import run_research
from .generator import run_generator
from .reviewer import run_reviewer
from .testing import run_testing
from .documentation import run_documentation
from .debugger import run_debugger
from ..utils.logger import setup_logger

logger = setup_logger("orchestrator")

def route_entry(state: AgentState) -> str:
    prompt = state.get("user_prompt", "").lower()
    # Simple check for review or debug triggers
    if "review" in prompt or "analyze code" in prompt or "inspect code" in prompt:
        logger.info("Routing entry directly to Reviewer Agent")
        return "reviewer"
    elif "debug" in prompt or "error" in prompt or "stack trace" in prompt or "exception" in prompt:
        logger.info("Routing entry directly to Debugger Agent")
        return "debugger"
    else:
        logger.info("Routing entry to standard Planner Agent pipeline")
        return "planner"

def build_workflow():
    workflow = StateGraph(AgentState)

    # Register nodes
    workflow.add_node("planner", run_planner)
    workflow.add_node("research", run_research)
    workflow.add_node("generator", run_generator)
    workflow.add_node("reviewer", run_reviewer)
    workflow.add_node("testing", run_testing)
    workflow.add_node("documentation", run_documentation)
    workflow.add_node("debugger", run_debugger)

    # Set conditional entry point
    workflow.set_conditional_entry_point(
        route_entry,
        {
            "planner": "planner",
            "reviewer": "reviewer",
            "debugger": "debugger"
        }
    )

    # Standard Pipeline routing
    workflow.add_edge("planner", "research")
    workflow.add_edge("research", "generator")
    workflow.add_edge("generator", "reviewer")
    workflow.add_edge("reviewer", "testing")
    workflow.add_edge("testing", "documentation")
    workflow.add_edge("documentation", END)

    # Debugger route: debugger -> reviewer -> END
    workflow.add_edge("debugger", "reviewer")

    # Compile the graph
    compiled_graph = workflow.compile()
    return compiled_graph

# Compile globally
workflow_graph = build_workflow()
