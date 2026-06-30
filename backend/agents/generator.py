from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from ..prompts.system_prompts import GENERATOR_PROMPT
from ..utils.llm import is_simulation_mode, call_mock_agent
from ..utils.logger import setup_logger

logger = setup_logger("generator_agent")

async def run_generator(state: dict) -> dict:
    user_prompt = state.get("user_prompt", "")
    is_sim = state.get("is_simulation", True)
    planner_output = state.get("planner_output", {})
    folder_structure = planner_output.get("folder_structure", {})
    
    logger.info(f"Running Code Generator Agent (simulation={is_sim}) for: {user_prompt}")
    
    if is_sim:
        sim_data = await call_mock_agent("generator", user_prompt)
        return {
            "generated_files": sim_data["output"]["files"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "generator"
        }
        
    generated_files = {}
    logs_detail = []
    
    try:
        chat = ChatOpenAI(temperature=0.2)
        
        # Generate code file-by-file based on planner's layout
        for file_path, desc in folder_structure.items():
            logger.info(f"Generating file: {file_path}")
            messages = [
                SystemMessage(content=GENERATOR_PROMPT),
                HumanMessage(content=f"Create a complete, fully functioning file content for file '{file_path}'. Context/Description: {desc}. The overall project is: {user_prompt}")
            ]
            response = await chat.ainvoke(messages)
            
            # Simple sanitization to strip markdown fences (```python ... ```) if the LLM outputted them
            content = response.content.strip()
            if content.startswith("```"):
                lines = content.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                content = "\n".join(lines)
                
            generated_files[file_path] = content
            logs_detail.append(f"Successfully generated code for {file_path}")
            
        log_entry = {
            "agent": "Code Generator Agent",
            "logs": "\n".join(logs_detail),
            "output": {"files": generated_files}
        }
        return {
            "generated_files": generated_files,
            "logs": state.get("logs", []) + [log_entry],
            "current_node": "generator"
        }
    except Exception as e:
        logger.error(f"Error in generator agent: {e}")
        sim_data = await call_mock_agent("generator", user_prompt)
        return {
            "generated_files": sim_data["output"]["files"],
            "logs": state.get("logs", []) + [sim_data, {"agent": "Code Generator Agent", "logs": f"Error occurred during generation: {str(e)}. Fallback to simulator.", "output": None}],
            "current_node": "generator"
        }
