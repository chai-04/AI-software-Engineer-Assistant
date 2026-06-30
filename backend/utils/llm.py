import os
import json
import time
from dotenv import load_dotenv
from ..prompts import system_prompts

load_dotenv()

SIMULATION_MODE = os.getenv("SIMULATION_MODE", "true").lower() == "true"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# If API key is empty, force simulation mode
if not OPENAI_API_KEY:
    SIMULATION_MODE = True

def is_simulation_mode() -> bool:
    return SIMULATION_MODE

def set_simulation_mode(val: bool):
    global SIMULATION_MODE
    SIMULATION_MODE = val

# Sim templates content database
JWT_AUTH_FILES = {
    "backend/main.py": """from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from datetime import timedelta
from sqlalchemy.orm import Session
from .database import get_db, engine, Base
from . import models, schemas, auth

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Secure JWT Auth API", version="1.0.0")

@app.post("/token", response_model=schemas.Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = auth.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/users/", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = auth.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    return auth.create_new_user(db=db, user=user)

@app.get("/users/me/", response_model=schemas.UserOut)
async def read_users_me(current_user: models.User = Depends(auth.get_current_active_user)):
    return current_user
""",
    "backend/auth.py": """import os
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from . import models, schemas, database

SECRET_KEY = os.getenv("SECRET_KEY", "SUPER_SECRET_KEY_CHANGEME_12345")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def authenticate_user(db: Session, username: str, password: str):
    user = get_user_by_username(db, username)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user_by_username(db, username=username)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: models.User = Depends(get_current_user)):
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def create_new_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(username=user.username, email=user.email, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user
""",
    "backend/models.py": """from sqlalchemy import Boolean, Column, Integer, String
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
""",
    "backend/schemas.py": """from pydantic import BaseModel, EmailStr
from typing import Optional

class UserBase(BaseModel):
    username: str
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserOut(UserBase):
    id: int
    is_active: bool

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
""",
    "backend/database.py": """import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./sql_app.db")

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
"""
}

JWT_AUTH_TESTS = {
    "tests/test_auth.py": """import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.database import Base
from backend.main import app, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="module")
def db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="module")
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()

def test_create_user(client):
    response = client.post(
        "/users/",
        json={"username": "testuser", "email": "test@example.com", "password": "securepassword"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "testuser"
    assert "id" in data

def test_login(client):
    # Try invalid login
    response = client.post(
        "/token",
        data={"username": "testuser", "password": "wrongpassword"}
    )
    assert response.status_code == 401
    
    # Try valid login
    response = client.post(
        "/token",
        data={"username": "testuser", "password": "securepassword"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
"""
}

# Web Room API templates
WEB_CHAT_FILES = {
    "backend/main.py": """from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.responses import HTMLResponse
from typing import List, Dict

app = FastAPI(title="WebSocket Chat API", version="1.0.0")

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, client_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[client_id] = websocket

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections.values():
            await connection.send_text(message)

manager = ConnectionManager()

@app.get("/")
async def get():
    return {"status": "WebSocket Chat Server Running"}

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(client_id, websocket)
    await manager.broadcast(f"Client #{client_id} joined the chat")
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(f"Client #{client_id} says: {data}")
    except WebSocketDisconnect:
        manager.disconnect(client_id)
        await manager.broadcast(f"Client #{client_id} left the chat")
"""
}

WEB_CHAT_TESTS = {
    "tests/test_chat.py": """import pytest
from fastapi.testclient import TestClient
from backend.main import app

def test_read_main():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "WebSocket Chat Server Running"}

def test_websocket():
    client = TestClient(app)
    with client.websocket_connect("/ws/test_user") as websocket:
        data = websocket.receive_text()
        assert data == "Client #test_user joined the chat"
"""
}

# Todo board templates
TODO_FILES = {
    "backend/main.py": """from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional
import uuid

app = FastAPI(title="Todo API", version="1.0.0")

class TodoItem(BaseModel):
    id: Optional[str] = None
    title: str
    description: Optional[str] = None
    completed: bool = False

todos_db: List[TodoItem] = []

@app.post("/todos/", response_model=TodoItem, status_code=status.HTTP_201_CREATED)
async def create_todo(item: TodoItem):
    item.id = str(uuid.uuid4())
    todos_db.append(item)
    return item

@app.get("/todos/", response_model=List[TodoItem])
async def read_todos():
    return todos_db

@app.get("/todos/{todo_id}", response_model=TodoItem)
async def read_todo(todo_id: str):
    for item in todos_db:
        if item.id == todo_id:
            return item
    raise HTTPException(status_code=404, detail="Todo not found")

@app.put("/todos/{todo_id}", response_model=TodoItem)
async def update_todo(todo_id: str, updated_item: TodoItem):
    for index, item in enumerate(todos_db):
        if item.id == todo_id:
            updated_item.id = todo_id
            todos_db[index] = updated_item
            return updated_item
    raise HTTPException(status_code=404, detail="Todo not found")

@app.delete("/todos/{todo_id}")
async def delete_todo(todo_id: str):
    for index, item in enumerate(todos_db):
        if item.id == todo_id:
            todos_db.pop(index)
            return {"detail": "Todo deleted successfully"}
    raise HTTPException(status_code=404, detail="Todo not found")
"""
}

TODO_TESTS = {
    "tests/test_todo.py": """import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_todo_lifecycle():
    # 1. Create a todo
    response = client.post("/todos/", json={"title": "Test Task", "description": "Write code"})
    assert response.status_code == 201
    todo = response.json()
    assert todo["title"] == "Test Task"
    todo_id = todo["id"]

    # 2. Get list
    response = client.get("/todos/")
    assert response.status_code == 200
    assert len(response.json()) > 0

    # 3. Read specific todo
    response = client.get(f"/todos/{todo_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Test Task"

    # 4. Update
    response = client.put(f"/todos/{todo_id}", json={"title": "Updated Task", "completed": True})
    assert response.status_code == 200
    assert response.json()["title"] == "Updated Task"
    assert response.json()["completed"] is True

    # 5. Delete
    response = client.delete(f"/todos/{todo_id}")
    assert response.status_code == 200
"""
}

# Fallback helper to guess the style of code based on user prompt
def get_custom_fallback_files(prompt: str):
    # Simple customization based on keyword matching
    prompt_lower = prompt.lower()
    if "jwt" in prompt_lower or "auth" in prompt_lower or "login" in prompt_lower:
        return JWT_AUTH_FILES, JWT_AUTH_TESTS, "JWT Authentication", "PyTest"
    elif "websocket" in prompt_lower or "chat" in prompt_lower or "room" in prompt_lower:
        return WEB_CHAT_FILES, WEB_CHAT_TESTS, "WebSocket Chat Server", "PyTest"
    else:
        # Default is TODO
        return TODO_FILES, TODO_TESTS, "Task Manager API", "PyTest"

async def call_mock_agent(agent_type: str, user_prompt: str, state: dict = None) -> dict:
    """
    Simulates agent outputs for backend orchestration.
    """
    time.sleep(0.5) # Simulate processing delay
    
    files, tests, title, test_framework = get_custom_fallback_files(user_prompt)

    if agent_type == "planner":
        return {
            "agent": "Planner Agent",
            "logs": f"Analyzing requirements for: {user_prompt}. Breaking down user stories...",
            "output": {
                "project_title": f"{title} Project",
                "summary": f"A production-grade, secure implementation of {user_prompt}.",
                "functional_requirements": [
                    "User must be able to issue commands",
                    "Input validation should be enforced",
                    "Endpoints must yield standardized payloads"
                ],
                "non_functional_requirements": [
                    "Must execute operations asynchronously",
                    "Response latency must remain below 100ms",
                    "Use proper structured logging"
                ],
                "database_schema_description": "SQLite relational database containing core entity records.",
                "folder_structure": {f: "Main core logic files" for f in files.keys()},
                "api_list": [
                    {"method": "POST", "path": "/api/resource", "description": "Creates new resource"},
                    {"method": "GET", "path": "/api/resource", "description": "Fetches active resources"}
                ],
                "steps": [
                    "Step 1: Conduct security research on standard implementations.",
                    "Step 2: Generate database and routing components.",
                    "Step 3: Conduct deep static code review.",
                    "Step 4: Generate comprehensive integration unit tests.",
                    "Step 5: Document installation and deployment setup."
                ]
            }
        }
        
    elif agent_type == "research":
        return {
            "agent": "Research Agent",
            "logs": f"Searching security advisory sites, FastAPI guides, and GitHub for {user_prompt} best practices...",
            "output": {
                "summary": f"Findings for {user_prompt}",
                "libraries": [
                    {"name": "fastapi", "version": "0.111.0", "purpose": "Web application framework"},
                    {"name": "pydantic", "version": "2.7.4", "purpose": "Data validation and settings management"}
                ],
                "best_practices": [
                    "Avoid exposing raw secrets in code; load from env context.",
                    "Ensure dependency injection is utilized for database connections.",
                    "Enforce strict OAuth2 password flows or HTTPS protocols."
                ]
            }
        }

    elif agent_type == "generator":
        return {
            "agent": "Code Generator Agent",
            "logs": "Writing structured project files, implementing dependency injection, setting up database tables, and declaring async routing functions...",
            "output": {
                "files": files
            }
        }

    elif agent_type == "reviewer":
        # Formulate a simulated review
        return {
            "agent": "Code Review Agent",
            "logs": "Executing static code analyzer, analyzing security constraints, identifying potential exceptions...",
            "output": {
                "score": 92,
                "issues": [
                    {
                        "file": "backend/main.py",
                        "severity": "Medium",
                        "description": "Hardcoded secret keys detected in dev environment variables.",
                        "suggestion": "Always fallback to system environments, generating high-entropy keys if missing."
                    },
                    {
                        "file": "backend/main.py",
                        "severity": "Low",
                        "description": "Lack of explicit route rate limiting.",
                        "suggestion": "Add a middleware to block denial of service attempts on authorization paths."
                    }
                ],
                "strengths": [
                    "Correct utilization of FastAPI Depends injection patterns.",
                    "Clean Separation of Concerns between models, schemas, and endpoints."
                ],
                "can_be_approved": True
            }
        }

    elif agent_type == "testing":
        return {
            "agent": "Testing Agent",
            "logs": f"Generating unit test suites using {test_framework}, compiling test clients, building mocked endpoints...",
            "output": {
                "test_framework": test_framework,
                "coverage": 94.5,
                "test_files": tests
            }
        }

    elif agent_type == "documentation":
        # Generate markdown readme and structure a mermaid diagram
        mermaid_diag = """flowchart TD
    Client[Web Client] -->|HTTP Request| API[FastAPI Server]
    API -->|Read/Write| DB[(SQLite Database)]
    API -->|Verify Signature| Auth[JWT Token Manager]
"""
        readme_content = f"""# {title} API

This is a production-ready, clean architecture implementation of **{user_prompt}** generated by the AI Software Engineer Assistant.

## Architecture

Here is the high-level request lifecycle:

```mermaid
{mermaid_diag}
```

## Setup Instructions

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
   
2. **Environment Configuration**:
   Create a `.env` file and define the configuration values:
   ```env
   DATABASE_URL=sqlite:///./app.db
   SECRET_KEY=yoursecretkey
   ```
   
3. **Run the Application**:
   ```bash
   uvicorn backend.main:app --reload
   ```

## API Specifications
- `POST /token` - Authorize client credentials and return bearer JWT.
- `GET /users/me` - Read identity profile details of the authorized user.
"""
        return {
            "agent": "Documentation Agent",
            "logs": "Formatting API lists, drafting setup directions, rendering project system map diagrams...",
            "output": {
                "readme": readme_content,
                "architecture_diagram": mermaid_diag
            }
        }

    elif agent_type == "debugger":
        return {
            "agent": "Debugging Agent",
            "logs": "Inspecting error traces, checking syntax, reviewing context variables...",
            "output": {
                "root_cause": "The error was triggered by a missing environment variable or mismatched schema definition.",
                "solution": "Import env parameters safely and verify field names in Pydantic settings.",
                "corrected_code": "# Corrected file imports and initialized fallback secret key\nSECRET_KEY = os.getenv('SECRET_KEY', 'default_fallback')"
            }
        }

    return {"error": "Unknown Agent"}
