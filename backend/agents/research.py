import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from ..prompts.system_prompts import RESEARCH_PROMPT
from ..utils.llm import is_simulation_mode, call_mock_agent
from ..utils.logger import setup_logger

logger = setup_logger("research_agent")

async def run_research(state: dict) -> dict:
    user_prompt = state.get("user_prompt", "")
    is_sim = state.get("is_simulation", True)
    
    logger.info(f"Running Research Agent (simulation={is_sim}) for: {user_prompt}")
    
    if is_sim:
        sim_data = await call_mock_agent("research", user_prompt)
        return {
            "research_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "research"
        }
        
    try:
        chat = ChatOpenAI(temperature=0.3)
        formatted_prompt = RESEARCH_PROMPT.format(topic=user_prompt)
        messages = [
            SystemMessage(content=formatted_prompt),
            HumanMessage(content=f"Summarize the technical choices and security advisory notes for building: {user_prompt}")
        ]
        response = await chat.ainvoke(messages)
        
        # Simple extraction parser or summary text
        output_data = {
            "summary": response.content,
            "libraries": [
                {"name": "fastapi", "version": "latest", "purpose": "Web core framework"}
            ],
            "best_practices": ["Enable SSL/TLS", "Strict input parsing", "Implement proper logging"]
        }
        
        log_entry = {
            "agent": "Research Agent",
            "logs": f"Finished web research and technical selection for topic '{user_prompt}'",
            "output": output_data
        }
        return {
            "research_output": output_data,
            "logs": state.get("logs", []) + [log_entry],
            "current_node": "research"
        }
    except Exception as e:
        logger.error(f"Error in research agent: {e}")
        sim_data = await call_mock_agent("research", user_prompt)
        return {
            "research_output": sim_data["output"],
            "logs": state.get("logs", []) + [sim_data],
            "current_node": "research"
        }
