# Software Engineer (AI) Interview Guide

This guide compiles critical technical justifications, design rationales, and common interview questions with detailed answers, designed to help explain the codebase during a technical interview.

---

## 1. Core Architecture Decisions

### Why Choose Semantic Kernel?
**Semantic Kernel (SK)** was selected over other frameworks (like LangChain or custom orchestrators) because of its enterprise-grade design, clear separation of plugins/tools, and straightforward alignment with standard software engineering practices:
- **Loose Coupling**: SK maps LLM connectors, prompts, and Python functions into a unified kernel abstraction.
- **Enterprise Alignment**: Originally built by Microsoft, it is designed for integration into C# and Python environments with a focus on safety, logging, and performance.
- **MCP Compatibility**: Semantic Kernel maps plugins cleanly to Model Context Protocol (MCP) specifications.
- **Deterministic Baseline Integration**: It allows registering chat completion services dynamically. If credentials or network connection are absent, our agents gracefully fall back to local templates without crashing the system graph.

### Why the Structured Multi-Agent Pattern?
Rather than using a single massive prompt or an unstructured agent swarm, we implement a **hub-and-spoke orchestration pattern**:
- **TriageAgent** acts as the router. It classifies requests into specific intents and chooses the appropriate specialist.
- **Specialists** (`CatalogAgent`, `SubscriptionAgent`, etc.) own exactly one business domain. They execute specific tools and format domain-focused answers.
- **Guardrails** act as pre- and post-processing filters, isolating safety verification from agent logic.
- **Benefits**: This prevents "prompt bloat", decreases token consumption, isolates failures, makes it easy to add new agents, and allows writing unit tests for each agent independently.

---

## 2. Request Lifecycle & Tool Execution

### How Requests Move Through the System:
1. **Pydantic Validation**: Payload hits the FastAPI REST handler and is validated.
2. **Pre-Execution Guardrails**: Safety check runs against the input message to detect prompt injections or system prompt extraction. If flagged, execution stops immediately with a `blocked` status.
3. **Intent Routing**: The request is routed to `TriageAgent`, which selects the specialist agent (LLM routing with regex heuristic fallback).
4. **Keyword Extraction**: Specialist agent parses search keywords from the raw customer input.
5. **Tool Resolution**: The agent calls its corresponding typed `BaseTool` class.
6. **Repository Execution**: The tool queries database tables using parameterized raw SQL queries (or scans local KB markdown files).
7. **Conversational Synthesis**: If an OpenAI service is configured, the specialist sends the query and search results to the LLM to format a natural customer-friendly response. If offline, it uses a local template.
8. **Post-Execution Guardrails**: The output is evaluated for safety (e.g., subscription mutations require human handoff). If flagged, the output is rewritten, the agent is mapped to `HumanHandoffAgent`, and the status is changed to `escalated`.
9. **Structured Return**: The API serializes the response.

---

## 3. Database Layer & Security

### How Database Queries are Kept Safe:
- We use **SQLAlchemy parameterized queries** (using `text(...)` objects with named parameters). We **never** concatenate raw strings inside SQL statements, preventing SQL Injection vulnerabilities.
- Database operations are encapsulated inside the **Repository Pattern** (`CatalogRepository`, `SubscriptionRepository`, etc.). This isolates SQL dialect specifications from tools, making it easy to swap PostgreSQL with SQLite or another storage engine.
- We restrict queries to read-only semantics for customer requests. Unauthenticated database writes or direct subscription deletions are prohibited by the orchestrator guardrails.

---

## 4. Common Interview Q&As

### Q1: Why did you choose raw SQL strings with SQLAlchemy instead of a full ORM like SQLModel or SQLAlchemy Models?
**Answer:**
"Using parameterized raw SQL via SQLAlchemy `text()` allowed us to interact directly with the existing Pagila schema without having to map all 15+ complex pre-existing database tables (films, inventory, rentals, categories, film_category) into Python ORM models. This keeps the codebase lightweight and highly performant. The database queries remain explicit and reviewable, which is ideal for a technical showcase. However, we did use a declarative ORM model (`StreamingSubscription`) for the new table we introduced via Alembic, demonstrating proficiency in both ORM configuration and raw SQL optimization."

### Q2: How does the system protect against cross-customer data leaks?
**Answer:**
"Cross-customer data exposure is managed at three levels:
1. **Schema Validation**: The API payload maps the `customer_id` explicitly.
2. **Guardrail Restrictions**: The `GuardrailService` prevents personalized agents (`SubscriptionAgent`, `RentalHistoryAgent`) from executing if the `customer_id` is missing in the payload, forcing a fallback request for customer credentials.
3. **Parameterized Scoping**: Every database lookup tool forces scoping by `customer_id` (e.g. `WHERE customer_id = :customer_id`). The specialist agents only request database records matching the validated request context, ensuring customer A cannot query customer B's rental history."

### Q3: What is Model Context Protocol (MCP) and how is this project prepared for it?
**Answer:**
"Model Context Protocol (MCP) is an open standard that allows LLMs to interact with external tools and data sources via a uniform protocol. 
In this project, every tool is designed with MCP-ready metadata (typed schemas, name, description, auth requirements, error contract). 
Furthermore, we built a local stdio-based MCP server in [src/app/mcp/server.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/mcp/server.py) and a runner script in [scripts/run_mcp_server.py](file:///Users/adityapanda/Next%20Fold%20Assignment/scripts/run_mcp_server.py). 
This server exposes our database-backed catalog search and subscription tools. Any MCP-compatible host (like Claude Desktop or Cursor) can connect to this script via standard input/output streams and dynamically invoke our tools."

### Q4: If the OpenAI API key is revoked or rate-limited, does the server crash?
**Answer:**
"No, the server will continue to respond. All LLM calls (routing, agent response generation) are wrapped inside try-except blocks. If an `AuthenticationError`, network timeout, or service error occurs, the agents catch the exception, log the details, and fall back to local deterministic templates. For instance, the `TriageAgent` will fall back to regex-based heuristic routing, and `CatalogAgent` will format its response using a local Python string template. This ensures high availability and robustness."

### Q5: How would you scale the current architecture to handle 10,000 requests per minute?
**Answer:**
"To scale this system for production:
1. **Async Database Connections**: Swap the synchronous SQL engine with async PostgreSQL drivers (like `asyncpg`) to prevent thread blocking during query execution.
2. **Caching Layer**: Place a Redis cache in front of the Catalog search repository and subscription lookups to reduce PostgreSQL load.
3. **Token Calibration / Prompt Caching**: Cache prompt templates and use LLM providers that support prompt caching to reduce token latencies.
4. **Queue-Backed Human Handoff**: Replace the mock handoff repository with an asynchronous message broker (like RabbitMQ or AWS SQS) that feeds tickets directly into Zendesk or Salesforce.
5. **Horizontal Scaling**: Containerize the FastAPI app with Docker and deploy on Kubernetes with an ingress load balancer."
