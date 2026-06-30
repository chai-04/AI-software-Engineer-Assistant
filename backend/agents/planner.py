import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from ..prompts.system_prompts import PLANNER_PROMPT
from ..utils.llm import is_simulation_mode, call_mock_agent
from ..utils.logger import setup_logger

logger = setup_logger("planner_agent")

async def run_planner(state: dict) -> dict:
    user_prompt = state.get("user_prompt", "")
    is_sim = state.get("is_simulation", True)
    
    logger.info(f"Running Planner Agent (simulation={is_sim}) for: {user_prompt}")
    
    if is_sim:
        sim_data = await call_mock_agent("planner", user_prompt)
        return {
            "planner_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "planner"
        }
        
    try:
        chat = ChatOpenAI(temperature=0.2)
        messages = [
            SystemMessage(content=PLANNER_PROMPT),
            HumanMessage(content=f"Create a plan for building: {user_prompt}")
        ]
        response = await chat.ainvoke(messages)
        output_data = json.loads(response.content)
        
        log_entry = {
            "agent": "Planner Agent",
            "logs": f"Finished requirement breakdown and architecture plan for: '{user_prompt}'",
            "output": output_data
        }
        return {
            "planner_output": output_data,
            "logs": state.get("logs", []) + [log_entry],
            "current_node": "planner"
        }
    except Exception as e:
        logger.error(f"Error in planner: {e}")
        # Fallback to simulation data on failure
        sim_data = await call_mock_agent("planner", user_prompt)
        return {
            "planner_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data, {"agent": "Planner Agent", "logs": f"Fallback due to error: {str(e)}", "output": None}],
            "current_node": "planner"
        }
