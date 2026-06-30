import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from ..prompts.system_prompts import REVIEWER_PROMPT
from ..utils.llm import is_simulation_mode, call_mock_agent
from ..utils.logger import setup_logger

logger = setup_logger("reviewer_agent")

async def run_reviewer(state: dict) -> dict:
    user_prompt = state.get("user_prompt", "")
    is_sim = state.get("is_simulation", True)
    generated_files = state.get("generated_files", {})
    
    logger.info(f"Running Code Review Agent (simulation={is_sim})")
    
    if is_sim:
        sim_data = await call_mock_agent("reviewer", user_prompt)
        return {
            "review_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "reviewer"
        }
        
    try:
        chat = ChatOpenAI(temperature=0.2)
        
        # Prepare context by stitching generated files
        files_context = ""
        for file_path, code in generated_files.items():
            files_context += f"--- FILE: {file_path} ---\n{code}\n\n"
            
        messages = [
            SystemMessage(content=REVIEWER_PROMPT),
            HumanMessage(content=f"Review these generated files and output the assessment in the required JSON structure:\n{files_context}")
        ]
        response = await chat.ainvoke(messages)
        output_data = json.loads(response.content)
        
        log_entry = {
            "agent": "Code Review Agent",
            "logs": f"Completed security review and design pattern compliance audits. Quality Score: {output_data.get('score', 0)}/100.",
            "output": output_data
        }
        return {
            "review_output": output_data,
            "logs": state.get("logs", []) + [log_entry],
            "current_node": "reviewer"
        }
    except Exception as e:
        logger.error(f"Error in code reviewer: {e}")
        sim_data = await call_mock_agent("reviewer", user_prompt)
        return {
            "review_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "reviewer"
        }
