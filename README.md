# AI Software Engineer Assistant

An autonomous, multi-agent AI Software Engineer Assistant that handles the complete Software Development Lifecycle (SDLC). The system utilizes **LangGraph** to coordinate specialized agents (Planner, Researcher, Code Generator, Code Reviewer, Tester, Documentation, Debugger) to design, search, write, test, audit, and document software components based on developer requirements.

## Features

- **Multi-Agent Orchestration**: Specialized LangGraph workflow with dynamic routing (e.g. general requests start with Planner, debug questions route directly to Debugger, reviews go to Code Reviewer).
- **Interactive High-Tech Dashboard**: Features streaming log cards, active agent sequence maps (stepper), file explorers, test coverage visualizers, and code review score meters.
- **Python Code Sandbox**: Subprocess execution environment allowing developers to test generated files directly inside the editor and view stdout/stderr output in real-time.
- **Dual API Modes**:
  - **Simulation Mode (Default)**: Instantly runs high-fidelity multi-agent SDLC workflows locally for preset templates (JWT Auth, WebSocket Chat, Todo Board CRUD) without requiring paid API keys.
  - **Live Mode**: Synchronizes system environment variables to coordinate live LangChain/OpenAI LLM calls.

## Project Structure

```text
ai-software-engineer-assistant/
├── backend/
│   ├── agents/           # LangGraph Agent state definition and node files
│   ├── database/         # SQLite schema & SQLAlchemy engine
│   ├── prompts/          # Reusable system prompt blueprints
│   ├── tools/            # Web search, safe execution python sandbox
│   ├── utils/            # Simulation engines & loggers
│   └── main.py           # FastAPI server
├── frontend/
│   ├── src/              # React components & UI states
│   └── tailwind.config.js# Styling configurations
├── docker/               # Container images configurations
└── tests/                # Pytest automation cases
```

## Setup Instructions

### Local Execution (No Docker)

#### 1. Backend Setup
1. Navigate to the backend directory and build a virtual environment:
   ```bash
   cd backend
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the FastAPI development server:
   ```bash
   uvicorn main:app --reload
   ```
   The backend will be running at `http://localhost:8000`.

#### 2. Frontend Setup
1. Open a new terminal and navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Launch the Vite dev server:
   ```bash
   npm run dev
   ```
   The web portal will open at `http://localhost:5173`.

### Container Setup (Using Docker Compose)

To build and launch both backend and frontend environments automatically:
```bash
docker-compose up --build
```
- Frontend portal will be served on: `http://localhost:3000`
- FastAPI server will run on: `http://localhost:8000`

---

## Verification and Testing

### Automated Backend Tests
Run the automated pytest cases to verify endpoints, database models, and sandbox executions:
```bash
cd backend
pytest ../tests/
```
