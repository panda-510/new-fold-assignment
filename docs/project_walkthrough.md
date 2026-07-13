# Codebase Technical Walkthrough

This document provides a technical walkthrough of every important folder, file, class, service, repository, and tool in the codebase, detailing how they interact.

---

## 1. Folder Structure Explanation

The codebase is organized as follows:

```
├── alembic/                         # Alembic database migration environment
│   ├── env.py                       # Configures database connection and metadata reflection
│   └── versions/                    # Versioned schema migration files
├── docs/                            # Architectural design and interview guides
├── evals/                           # Evaluation JSON test cases
├── knowledge_base/                  # Markdown files acting as local support articles
├── scripts/                         # Command-line entry points and helper scripts
├── src/
│   └── app/
│       ├── api/                     # FastAPI setup and endpoints
│       ├── agents/                  # Multi-agent orchestrator specialist agents
│       ├── core/                    # Settings configuration and logging setup
│       ├── db/                      # Database engine and session builder
│       ├── dependencies/            # Application dependency injection container
│       ├── guardrails/              # Safety check validation layer
│       ├── mcp/                     # Model Context Protocol stdio server adapter
│       ├── models/                  # SQLAlchemy model classes
│       ├── repositories/            # SQL query and local file access layers
│       ├── schemas/                 # Pydantic schema contracts for APIs and tools
│       ├── services/                # Business logic orchestrators
│       ├── static/                  # Glassmorphic HTML5 single-page Demo UI
│       ├── tools/                   # LLM tools executing specific tasks
│       ├── utils/                   # FastAPI request dependency hooks
│       └── main.py                  # ASGI execution entry point
└── tests/                           # Unit tests verifying application behaviors
```

---

## 2. Core Service and APIs

### [src/app/main.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/main.py)
The primary entry point. It imports the FastAPI app factory `create_app()` and runs it.

### [src/app/api/app.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/api/app.py)
Constructs the FastAPI application. Sets up metadata, mounts the router, and defines the `lifespan` context manager. On startup, the lifespan manager loads settings, configures logging, initializes the `ApplicationContainer` dependency graph, and binds it to `app.state.container`. On shutdown, it safely closes the database connection pool.

### [src/app/api/routes.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/api/routes.py)
Defines the REST endpoints:
- `GET /`: Returns the glassmorphic [index.html](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/static/index.html) single-page app via `FileResponse`.
- `POST /agent/respond`: Takes an `AgentRequest` JSON body, resolves the `SupportAgentService` dependency, calls `service.respond()`, and returns the validated `AgentResponse`.

### [src/app/services/support.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/services/support.py)
The transaction boundary wrapper. It receives requests from the route layer and forwards them directly to the orchestrator.

### [src/app/services/orchestrator.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/services/orchestrator.py)
The core coordinator class [SupportAgentOrchestrator](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/services/orchestrator.py) managing execution flow:
- Validates the incoming request against pre-execution guardrails.
- Routes the request through `TriageAgent` to resolve intent and select the agent.
- delegates to the specialist agent.
- Evaluates the specialist response against post-execution safety rules.
- Sanitizes the answer text and maps the final `guardrail_result` and `next_action`.

---

## 3. Specialists and Agents

All specialist agents inherit from [BaseAgent](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/agents/base.py) and store an optional Semantic Kernel reference.

### [src/app/agents/triage.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/agents/triage.py)
Classifies incoming requests. It submits the request to the Semantic Kernel LLM utilizing `TRIAGE_PROMPT`. If successful, it parses the returned JSON string into a `TriageDecision`. If offline or parsing fails, it falls back to a regex-based `heuristic_route`.

### [src/app/agents/catalog.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/agents/catalog.py)
Handles movie catalog searches. It extracts titles or categories using `extract_catalog_keyword()`, runs the `SearchFilmCatalogTool`, and inputs the results into `CATALOG_PROMPT` to synthesize a grounded natural response.

### [src/app/agents/subscription.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/agents/subscription.py)
Handles customer plan inquiries. It checks for a valid `customer_id` (returning a credential request if missing), calls `GetCustomerStreamingSubscriptionTool`, and formats the subscription status via `SUBSCRIPTION_PROMPT`.

### [src/app/agents/rental_history.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/agents/rental_history.py)
Summarizes rental histories. It validates the customer ID, runs `GetCustomerRentalHistoryTool`, and outputs a conversational summary using `RENTAL_HISTORY_PROMPT`.

### [src/app/agents/knowledge.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/agents/knowledge.py)
Resolves general support questions. It calls `SearchKnowledgeBaseTool` to query local files, and outputs a response referencing sources via `KNOWLEDGE_PROMPT`. If no matching article is found, it returns a static fallback and prompts a human support offer.

### [src/app/agents/handoff.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/agents/handoff.py)
Manages escalations. It runs the `CreateHandoffTicketTool` to generate a simulated support ticket, and drafts a polite handoff response using `HANDOFF_PROMPT`.

---

## 4. Tools and Repositories

All tools inherit from [BaseTool](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/tools/base.py) and validate parameters utilizing Pydantic.

### [src/app/tools/catalog.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/tools/catalog.py)
Resolves `search_film_catalog`. Hits `CatalogRepository` inside a database transaction block.

### [src/app/repositories/catalog.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/repositories/catalog.py)
Performs database queries on Pagila. Checks if the Alembic migration has applied `streaming_available` columns, and searches film records using parameterized `ILIKE` filters on titles or categories.

### [src/app/tools/subscription.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/tools/subscription.py)
Resolves `get_customer_streaming_subscription`. Calls `SubscriptionRepository`.

### [src/app/repositories/subscription.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/repositories/subscription.py)
Queries `streaming_subscription` records by `customer_id` using parameterized SQL.

### [src/app/tools/rental_history.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/tools/rental_history.py)
Resolves `get_customer_rental_history`. Calls `RentalHistoryRepository`.

### [src/app/repositories/rental_history.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/repositories/rental_history.py)
Performs a parameterized multi-table join across `customer`, `rental`, `inventory`, `film`, and `category` tables to compile a list of a customer's recent rentals.

### [src/app/tools/knowledge_base.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/tools/knowledge_base.py)
Resolves `search_kb`. Calls `KnowledgeBaseRepository`.

### [src/app/repositories/knowledge_base.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/repositories/knowledge_base.py)
Scans markdown files located under the `knowledge_base` folder. It cleans queries, filters out generic terms (like "policy" or "support" in isolation) and stopwords, and ranks files based on keyword hit counts.

### [src/app/tools/handoff.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/tools/handoff.py)
Resolves `create_handoff_ticket`. Invokes `HandoffRepository`.

### [src/app/repositories/handoff.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/repositories/handoff.py)
Simulates support ticket creation by generating a randomized uuid ticket string and placing it in the configured handoff queue.
