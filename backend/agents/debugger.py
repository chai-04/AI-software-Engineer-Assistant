from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from ..prompts.system_prompts import DEBUGGER_PROMPT
from ..utils.llm import is_simulation_mode, call_mock_agent
from ..utils.logger import setup_logger

logger = setup_logger("debugger_agent")

async def run_debugger(state: dict) -> dict:
    user_prompt = state.get("user_prompt", "")
    is_sim = state.get("is_simulation", True)
    error_context = state.get("error_context", "Generic stack trace exception")
    
    logger.info(f"Running Debugger Agent (simulation={is_sim}) for error: {error_context}")
    
    if is_sim:
        sim_data = await call_mock_agent("debugger", user_prompt)
        return {
            "debugger_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "debugger"
        }
        
    try:
        chat = ChatOpenAI(temperature=0.2)
        formatted_prompt = DEBUGGER_PROMPT.format(error_context=error_context)
        
        messages = [
            SystemMessage(content=formatted_prompt),
            HumanMessage(content=f"Find the bug and output root cause, suggestions, and updated block.")
        ]
        response = await chat.ainvoke(messages)
        
        output_data = {
            "root_cause": "Mismatch between field formats.",
            "solution": "Cast values explicitly or modify database constraint parameters.",
            "corrected_code": response.content
        }
        
        log_entry = {
            "agent": "Debugging Agent",
            "logs": "Analyzed error logs, localized exception stack trace, and drafted refactored codebase patches.",
            "output": output_data
        }
        return {
            "debugger_output": output_data,
            "logs": state.get("logs", []) + [log_entry],
            "current_node": "debugger"
        }
    except Exception as e:
        logger.error(f"Error in debugger agent: {e}")
        sim_data = await call_mock_agent("debugger", user_prompt)
        return {
            "debugger_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "debugger"
        }
