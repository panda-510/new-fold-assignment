# Multi-Agent AI Support Assistant

A production-grade customer support assistant backend and Demo UI built with **FastAPI**, **Semantic Kernel**, and **PostgreSQL/Alembic**. Designed for fictional streaming and rental platforms, implementing robust multi-agent orchestration, safety guardrails, structured logging, and Model Context Protocol (MCP) integrations.

---

## 🚀 Features

- **FastAPI Endpoints**: Stable structured JSON response via `POST /agent/respond`.
- **Multi-Agent Orchestrator**: Uses a hub-and-spoke pattern consisting of a `TriageAgent` (semantic LLM routing with deterministic regex fallback) and 5 specialist agents:
  - `CatalogAgent`: Handles catalog queries and streaming availability lookups.
  - `SubscriptionAgent`: Retrieves active customer streaming plans.
  - `RentalHistoryAgent`: Summarizes customer rental histories.
  - `KnowledgeAgent`: Scans local markdown articles for support FAQs.
  - `HumanHandoffAgent`: Simulates escalation paths and support ticket queuing.
- **Semantic Kernel Integration**: Framework for LLM prompt invocation, agent routing, and conversational completion.
- **Robust Fallbacks**: Gracefully degrades to local templates and regex routing if the LLM is unconfigured, rate-limited, or authentication fails.
- **Safety Guardrails**: Intercepts prompt injections before tool execution and escalates sensitive mutations (like subscription cancellations) to human queues.
- **Database Migrations & Seed**: Automatic Alembic migrations that add streaming columns and map streaming plans.
- **Model Context Protocol (MCP)**: Exposes database-backed tools via a local stdio-based MCP server (`pagila-support-mcp`).
- **Modern Demo UI**: A glassmorphic dark-mode web application showing real-time chat, customer scope controls, metadata inspector logs, and structured raw JSON payloads.

---

## 🛠️ Tech Stack

- **Backend**: Python 3.12, FastAPI, Pydantic v2, Uvicorn
- **AI Orchestration**: Semantic Kernel v1.x (OpenAI Chat Connector)
- **Database**: PostgreSQL, SQLAlchemy, Alembic (Pagila sample schema)
- **Testing & Evals**: Pytest, Asyncio, structured JSON evaluations

---

## ⚙️ Quick Start

### 1. Initialize Python Environment
Create and activate a virtual environment, then install project packages in editable development mode:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
```

### 2. Configure Environment Variables
Copy the template configuration file:
```bash
cp .env.example .env
```
Update `.env` with your OpenAI API Key and local PostgreSQL credentials:
- `DATABASE_PASSWORD`: set to your local Postgres password.
- `OPENAI_API_KEY`: set to your OpenAI service API key.
- `OPENAI_MODEL`: set to `gpt-4o-mini`.

### 3. Bootstrap Pagila Database
Make the bootstrap shell script executable and run it:
```bash
chmod +x scripts/bootstrap_pagila.sh
./scripts/bootstrap_pagila.sh
```
*Note: This script downloads the Pagila schema, creates the database, restores schemas, applies Alembic migrations, and updates catalog streaming availability parameters.*

Verify connection status:
```bash
.venv/bin/python scripts/check_db.py
```

### 4. Run the API and Access the Demo UI
Start the FastAPI server:
```bash
uvicorn app.main:app --app-dir src --reload
```
Once running, open your web browser and navigate to:
**[http://localhost:8000/](http://localhost:8000/)**

The glassmorphic Demo UI allows you to interact with the assistant, specify customer IDs, trigger safety guardrails, and inspect the raw JSON metadata payload.

---

## 🧪 Testing and Evaluations

### Run Unit Tests
Execute the pytest suite (covers specialist agent routing, guardrail blocks, missing customer fallbacks, and rental/subscription lookups):
```bash
pytest
```

### Run Regression Evaluations
Execute the 10 JSON test scenarios defined under the `evals/` folder:
```bash
python scripts/eval_runner.py
```

---

## 🔌 Running the Local MCP Server

Expose the database-backed tools via stdio to any MCP client (such as Claude Desktop or Cursor):
```bash
python scripts/run_mcp_server.py
```
This runs the local server named `pagila-support-mcp` registering the `search_film_catalog` and `get_customer_streaming_subscription` tools.

---

## 📄 Project Documentation

Detailed architecture docs and codebase walkthroughs are available under the `docs/` folder:
- **[Design Document (docs/design.md)](file:///Users/adityapanda/Next%20Fold%20Assignment/docs/design.md)**: Deep-dive architecture overview, request lifecycles, database extensions, and trade-offs.
- **[Interview Guide (docs/interview_guide.md)](file:///Users/adityapanda/Next%20Fold%20Assignment/docs/interview_guide.md)**: Conceptual justifications, technology selections, and common Q&A.
- **[Code Walkthrough (docs/project_walkthrough.md)](file:///Users/adityapanda/Next%20Fold%20Assignment/docs/project_walkthrough.md)**: Folder-by-folder and class-by-class code walkthrough.
- **[AI Usage Log (docs/ai_usage.md)](file:///Users/adityapanda/Next%20Fold%20Assignment/docs/ai_usage.md)**: Summary of AI-accelerated workflows and manual reviews.
