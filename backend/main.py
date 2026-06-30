from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os

from .database.connection import engine, Base, get_db
from .database import models
from .agents.orchestrator import workflow_graph
from .tools.sandbox import execute_python_code
from .utils import llm
from .utils.logger import setup_logger

logger = setup_logger("main_app")

# Initialize SQLite database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Software Engineer Assistant Backend", version="1.0.0")

# CORS setup for React frontend interaction
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In development, allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Schemas
class ChatRequest(BaseModel):
    message: str

class SettingsUpdate(BaseModel):
    simulation_mode: bool
    openai_key: Optional[str] = None
    tavily_key: Optional[str] = None

class CodeExecutionRequest(BaseModel):
    code: str

class DebugRequest(BaseModel):
    error_context: str
    code_context: Optional[str] = None

# Routes
@app.get("/api/conversations")
async def get_conversations(db: Session = Depends(get_db)):
    conversations = db.query(models.Conversation).order_by(models.Conversation.updated_at.desc()).all()
    return conversations

@app.post("/api/conversations")
async def create_conversation(db: Session = Depends(get_db)):
    conv = models.Conversation()
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv

@app.delete("/api/conversations/{conv_id}")
async def delete_conversation(conv_id: int, db: Session = Depends(get_db)):
    conv = db.query(models.Conversation).filter(models.Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
    return {"detail": "Conversation deleted"}

@app.get("/api/conversations/{conv_id}/messages")
async def get_messages(conv_id: int, db: Session = Depends(get_db)):
    messages = db.query(models.Message).filter(models.Message.conversation_id == conv_id).order_by(models.Message.created_at.asc()).all()
    return messages

@app.post("/api/conversations/{conv_id}/chat")
async def run_chat_pipeline(conv_id: int, request: ChatRequest, db: Session = Depends(get_db)):
    # Verify conversation exists
    conv = db.query(models.Conversation).filter(models.Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    # Save User message
    user_msg = models.Message(
        conversation_id=conv_id,
        role="user",
        content=request.message
    )
    db.add(user_msg)
    db.commit()
    
    # Check current simulation mode toggle
    sim_mode = llm.is_simulation_mode()
    
    # Initialize LangGraph State
    initial_state = {
        "conversation_id": conv_id,
        "user_prompt": request.message,
        "current_node": "init",
        "logs": [],
        "planner_output": {},
        "research_output": {},
        "generated_files": {},
        "review_output": {},
        "test_output": {},
        "documentation_output": {},
        "debugger_output": {},
        "error_context": "",
        "is_simulation": sim_mode,
        "status": "running"
    }
    
    logger.info(f"Invoking LangGraph for conversation {conv_id} (simulation={sim_mode})")
    
    # Execute workflow graph
    try:
        final_state = await workflow_graph.ainvoke(initial_state)
    except Exception as e:
        logger.error(f"LangGraph execution crashed: {e}")
        raise HTTPException(status_code=500, detail=f"Agent workflow execution failed: {str(e)}")
        
    # Save files to DB if generated
    generated_files = final_state.get("generated_files", {})
    for path, code in generated_files.items():
        # Check if file exists in DB
        db_file = db.query(models.File).filter(
            models.File.conversation_id == conv_id,
            models.File.file_path == path
        ).first()
        if db_file:
            db_file.content = code
        else:
            db_file = models.File(
                conversation_id=conv_id,
                file_path=path,
                content=code,
                type="source"
            )
            db.add(db_file)
            
    # Also save test files if present
    test_output = final_state.get("test_output", {})
    test_files = test_output.get("test_files", {}) if test_output else {}
    for path, code in test_files.items():
        db_file = db.query(models.File).filter(
            models.File.conversation_id == conv_id,
            models.File.file_path == path
        ).first()
        if db_file:
            db_file.content = code
        else:
            db_file = models.File(
                conversation_id=conv_id,
                file_path=path,
                content=code,
                type="test"
            )
            db.add(db_file)
            
    # Save documentation if present
    doc_output = final_state.get("documentation_output", {})
    if doc_output and doc_output.get("readme"):
        path = "README.md"
        code = doc_output.get("readme")
        db_file = db.query(models.File).filter(
            models.File.conversation_id == conv_id,
            models.File.file_path == path
        ).first()
        if db_file:
            db_file.content = code
        else:
            db_file = models.File(
                conversation_id=conv_id,
                file_path=path,
                content=code,
                type="documentation"
            )
            db.add(db_file)

    db.commit()

    # Save Assistant summary message containing the details
    assistant_content = f"Project '{planner_output_title(final_state)}' generated successfully."
    if "review" in request.message.lower() or "inspect" in request.message.lower():
        score = final_state.get("review_output", {}).get("score", 0)
        assistant_content = f"Static analysis complete. Code Review Quality Score: {score}/100."
    elif "debug" in request.message.lower() or "error" in request.message.lower():
        assistant_content = f"Debugging completed. Identified root cause and provided source patch recommendations."

    assistant_msg = models.Message(
        conversation_id=conv_id,
        role="assistant",
        content=assistant_content,
        agent_type=final_state.get("current_node"),
        agent_logs=final_state.get("logs") # Save the full agent traversal logs!
    )
    db.add(assistant_msg)
    
    # Update conversation title based on planner output if it's the default
    if conv.title == "New Conversation" and final_state.get("planner_output"):
        title = final_state.get("planner_output", {}).get("project_title", "New Project")
        conv.title = title
        
    db.commit()
    
    return {
        "message": assistant_msg,
        "logs": final_state.get("logs"),
        "files": list(generated_files.keys()) + list(test_files.keys())
    }

@app.get("/api/conversations/{conv_id}/files")
async def get_files(conv_id: int, db: Session = Depends(get_db)):
    files = db.query(models.File).filter(models.File.conversation_id == conv_id).all()
    return files

@app.get("/api/settings")
async def get_settings(db: Session = Depends(get_db)):
    sim_val = db.query(models.Setting).filter(models.Setting.key == "simulation_mode").first()
    openai_val = db.query(models.Setting).filter(models.Setting.key == "openai_key").first()
    tavily_val = db.query(models.Setting).filter(models.Setting.key == "tavily_key").first()
    
    # Sync global python config
    sim_mode = sim_val.value.lower() == "true" if sim_val else llm.is_simulation_mode()
    
    return {
        "simulation_mode": sim_mode,
        "openai_key": openai_val.value if openai_val else "",
        "tavily_key": tavily_val.value if tavily_val else ""
    }

@app.post("/api/settings")
async def save_settings(update: SettingsUpdate, db: Session = Depends(get_db)):
    # Save to db
    for key, val in [
        ("simulation_mode", str(update.simulation_mode)),
        ("openai_key", update.openai_key or ""),
        ("tavily_key", update.tavily_key or "")
    ]:
        db_set = db.query(models.Setting).filter(models.Setting.key == key).first()
        if db_set:
            db_set.value = val
        else:
            db_set = models.Setting(key=key, value=val)
            db.add(db_set)
            
    db.commit()
    
    # Sync to global python state
    llm.set_simulation_mode(update.simulation_mode)
    if update.openai_key:
        os.environ["OPENAI_API_KEY"] = update.openai_key
    if update.tavily_key:
        os.environ["TAVILY_API_KEY"] = update.tavily_key
        
    return {"detail": "Settings updated"}

@app.post("/api/sandbox/run")
async def run_code(request: CodeExecutionRequest):
    result = execute_python_code(request.code)
    return result

def planner_output_title(state: dict) -> str:
    plan = state.get("planner_output")
    if plan and isinstance(plan, dict):
        return plan.get("project_title", "Generated Project")
    return "Generated Project"
