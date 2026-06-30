from typing import Dict, List, Any, TypedDict

class AgentState(TypedDict):
    # Conversations
    conversation_id: int
    user_prompt: str
    
    # State tracking
    current_node: str
    logs: List[Dict[str, Any]]
    
    # Outputs from specific agents
    planner_output: Dict[str, Any]
    research_output: Dict[str, Any]
    generated_files: Dict[str, str]
    review_output: Dict[str, Any]
    test_output: Dict[str, Any]
    documentation_output: Dict[str, Any]
    debugger_output: Dict[str, Any]
    
    # Controls
    error_context: str
    is_simulation: bool
    status: str  # 'running', 'success', 'failed'
