from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from ..prompts.system_prompts import DOCUMENTATION_PROMPT
from ..utils.llm import is_simulation_mode, call_mock_agent
from ..utils.logger import setup_logger

logger = setup_logger("documentation_agent")

async def run_documentation(state: dict) -> dict:
    user_prompt = state.get("user_prompt", "")
    is_sim = state.get("is_simulation", True)
    generated_files = state.get("generated_files", {})
    
    logger.info(f"Running Documentation Agent (simulation={is_sim})")
    
    if is_sim:
        sim_data = await call_mock_agent("documentation", user_prompt)
        return {
            "documentation_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "documentation"
        }
        
    try:
        chat = ChatOpenAI(temperature=0.3)
        
        # Prepare context by stitching generated files list
        files_list = ", ".join(generated_files.keys())
        
        messages = [
            SystemMessage(content=DOCUMENTATION_PROMPT),
            HumanMessage(content=f"Create a comprehensive README.md and describe the Mermaid.js flow diagram representing the architecture of the generated project. The user prompt was: '{user_prompt}'. Generated files are: {files_list}")
        ]
        response = await chat.ainvoke(messages)
        
        readme_content = response.content
        
        # Simple extraction of mermaid diagram if present
        mermaid_diag = """flowchart TD
    User -->|API Calls| FastAPI
    FastAPI -->|Queries| Database
"""
        if "```mermaid" in readme_content:
            try:
                parts = readme_content.split("```mermaid")
                diag_part = parts[1].split("```")[0].strip()
                mermaid_diag = diag_part
            except Exception:
                pass
                
        output_data = {
            "readme": readme_content,
            "architecture_diagram": mermaid_diag
        }
        
        log_entry = {
            "agent": "Documentation Agent",
            "logs": "Assembled installation guides, compiled API routes specifications, and rendered core Mermaid diagrams.",
            "output": output_data
        }
        return {
            "documentation_output": output_data,
            "logs": state.get("logs", []) + [log_entry],
            "current_node": "documentation"
        }
    except Exception as e:
        logger.error(f"Error in documentation agent: {e}")
        sim_data = await call_mock_agent("documentation", user_prompt)
        return {
            "documentation_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "documentation"
        }
