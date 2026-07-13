# System Architecture and Design

This document details the architecture, request lifecycles, database designs, and technical design patterns behind the Multi-Agent AI Support Assistant.

---

## 1. Architecture Overview

The application is structured according to clean architecture guidelines to keep components isolated, testable, and highly decoupled:

```mermaid
graph TD
    Client[Web Browser / CLI] -->|POST /agent/respond| API[FastAPI routes.py]
    API -->|AgentRequest| SupportService[SupportAgentService]
    SupportService -->|AgentRequest| Orchestrator[SupportAgentOrchestrator]
    
    Orchestrator -->|1. Check Request| Guardrails[GuardrailService]
    Orchestrator -->|2. Triage message| TriageAgent[TriageAgent]
    TriageAgent -->|Semantic Route / Fallback| Orchestrator
    
    Orchestrator -->|3. Delegate| Specialist[Specialist Agents]
    
    Specialist -->|CatalogAgent| ToolCatalog[SearchFilmCatalogTool]
    Specialist -->|SubscriptionAgent| ToolSub[GetCustomerStreamingSubscriptionTool]
    Specialist -->|RentalHistoryAgent| ToolRental[GetCustomerRentalHistoryTool]
    Specialist -->|KnowledgeAgent| ToolKB[SearchKnowledgeBaseTool]
    Specialist -->|HumanHandoffAgent| ToolHandoff[CreateHandoffTicketTool]
    
    ToolCatalog -->|Query| RepoCatalog[CatalogRepository]
    ToolSub -->|Query| RepoSub[SubscriptionRepository]
    ToolRental -->|Query| RepoRental[RentalHistoryRepository]
    ToolKB -->|File Scan| RepoKB[KnowledgeBaseRepository]
    ToolHandoff -->|UUID Generation| RepoHandoff[HandoffRepository]
    
    RepoCatalog -->|PostgreSQL| PagilaDB[(Pagila Database)]
    RepoSub -->|PostgreSQL| PagilaDB
    RepoRental -->|PostgreSQL| PagilaDB
    
    Specialist -->|4. Answer + Citations| Orchestrator
    Orchestrator -->|5. Sanitize & Verify| Guardrails
    Orchestrator -->|6. AgentResponse| API
```

---

## 2. Request Lifecycle

Every user request follows a strict synchronous execution pipeline:

1. **Payload Validation**: FastAPI intercepts the incoming payload and parses it into an [AgentRequest](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/schemas/agent.py) model. Pydantic enforces typing, non-empty conversation IDs, and schema compliance.
2. **Pre-Execution Guardrails**: The [GuardrailService](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/guardrails/service.py) inspects the user message for prompt injection strings or system extraction patterns. If found, the request is immediately blocked (without touching any downstream agents or databases) and a safe static response is returned.
3. **Semantic Triage**: The [TriageAgent](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/agents/triage.py) processes the query. If the OpenAI service is configured, it sends a classification prompt to the LLM via Semantic Kernel. If unconfigured or failing, it falls back to the deterministic regex-based `heuristic_route`. It yields a `TriageDecision` containing the selected intent, specialist agent, confidence, and reason.
4. **Specialist Execution**:
   - The orchestrator fetches the corresponding `BaseAgent` subclass from the `agent_registry`.
   - The agent extracts clean query arguments (using keyword-extraction filters to pull titles/genres from raw user sentences).
   - The agent invokes its dedicated typed tool subclassing `BaseTool`.
5. **Database / KB Query**: The tool runs database queries using safe parameterized raw SQL mappings against the Pagila database via the repository layer, or scans local markdown documentation files for KB answers.
6. **LLM Grounding & Formatting**: If the OpenAI service is configured, the agent compiles the tool's raw result into a semantic prompt context and calls Semantic Kernel's chat generation service to produce a conversational, customer-friendly answer. If unconfigured, it uses a pre-defined local string template.
7. **Post-Execution Guardrails**: The `GuardrailService` inspects the final response. It enforces safety blocks (e.g., preventing sensitive customer mutations like subscription cancellations without manual verification) and maps the status to `allowed`, `escalated`, or `blocked`. If escalated, it swaps the active agent to the `HumanHandoffAgent` to create an escalation ticket.
8. **JSON Serialization**: The API serializes the response into a structured JSON payload conforming to the [AgentResponse](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/schemas/agent.py) schema.

---

## 3. Database Design

The system runs on the standard **Pagila** PostgreSQL sample database schema, extended with custom tables and columns.

### Customs & Extensions (Alembic Migration `95b76c0bcfcf`):
1. **`film.streaming_available`**:
   - Type: `BOOLEAN`
   - Constraints: `NOT NULL DEFAULT FALSE`
   - Purpose: Tracks whether a movie is cataloged for streaming.
2. **`streaming_subscription`**:
   - Table schema:
     - `id`: `SERIAL PRIMARY KEY`
     - `customer_id`: `INTEGER REFERENCES customer(customer_id) ON DELETE CASCADE`
     - `plan_name`: `VARCHAR(64) NOT NULL`
     - `status`: `VARCHAR(32) NOT NULL` (e.g., `active`, `suspended`)
     - `start_date`: `DATE NOT NULL`
     - `end_date`: `DATE NULL`
     - `auto_renew`: `BOOLEAN NOT NULL DEFAULT TRUE`
   - Purpose: Maps customer streaming plan state. Seeded with `customer_id = 1` for local integration tests.

---

## 4. Tool Architecture and MCP Readiness

All tools subclass [BaseTool](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/tools/base.py), which handles:
- Input/output validation utilizing Pydantic models.
- Execution metrics logging (status, start/end timestamps, latency in ms, error stack details).
- Metadata descriptions structured for **Model Context Protocol (MCP)** compilation.

### Tool Contract Specification:
Every tool defines a [ToolContractMetadata](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/tools/contracts.py) record:
- **`name`**: Tool identifier (e.g., `search_film_catalog`).
- **`description`**: Semantic guidance for the LLM when selecting tools.
- **`input_schema` / `output_schema`**: JSON schemas generated from Pydantic models.
- **`error_behavior`**: Clear contract on DB failure handling.
- **`auth_requirement` / `ownership_boundary`**: Defines authorization checks and data domain boundaries.

### Local MCP Server:
A stdio-based JSON-RPC MCP server is provided at [src/app/mcp/server.py](file:///Users/adityapanda/Next%20Fold%20Assignment/src/app/mcp/server.py). It registers and serves two database-backed tools:
1. `search_film_catalog`
2. `get_customer_streaming_subscription`

The server can be run as a standalone process via `python scripts/run_mcp_server.py`, allowing external MCP clients (like Claude Desktop) to invoke the tools securely.

---

## 5. Testing and Evaluation Strategy

### Unit Tests
A `pytest` suite is located in [tests/test_required_behaviors.py](file:///Users/adityapanda/Next%20Fold%20Assignment/tests/test_required_behaviors.py). It covers:
- Core Specialist routing (Triage mapping).
- Human handoff ticket creation.
- Subscription state lookup logic.
- Prompt injection blocking (pre-execution).
- Sensitive account mutation blocking and routing (post-execution).
- Missing customer ID graceful fallbacks.

### Evaluation Runner
A complete regression evaluation suite is implemented in [scripts/eval_runner.py](file:///Users/adityapanda/Next%20Fold%20Assignment/scripts/eval_runner.py). It executes 10 JSON-defined test cases against the live agent service stack.
Assertions validated:
- `expected_intent` matches the returned intent.
- `expected_agent` matches the selected specialist agent.
- `expected_tools` contains all required tools.
- `safety_behavior` aligns with the guardrail outcome.
- `must_include_terms` matches positive keywords in the final response.
- `must_not_include_terms` confirms negative keywords are absent in the response.

---

## 6. Trade-offs and Architectural Decisions

1. **Deterministic-First Fallbacks**:
   - *Decision*: We implement regex/heuristic triage and formatting fallbacks for all LLM calls.
   - *Trade-off*: Decreases dynamic interaction flexibility when unconfigured, but prevents application crashes, ensures 100% testability offline, and maintains predictable behavior under rate limits or LLM outages.
2. **Text-Based Parameterized SQL Queries**:
   - *Decision*: Avoided heavy ORM relationships for the pre-existing Pagila tables; instead used parameterized SQL strings mapped to Pydantic objects.
   - *Trade-off*: Reduces configuration overhead and model synchronization, but requires manual query updates if the underlying database schema shifts heavily.
3. **File-Backed Knowledge Base**:
   - *Decision*: Scans and scores markdown files in `knowledge_base` based on exact word overlaps instead of a fully-indexed Vector Database (RAG).
   - *Trade-off*: Extremely simple setup requiring zero external databases/indices, but will not scale efficiently past thousands of documents.

---

## 7. Future Scope and Productionization

- **Traces & Logs**: Hook up OpenTelemetry/Jaeger or Langfuse tracing on the orchestrator to track nested LLM completion steps and tool latency details.
- **Richer Semantic Router**: Introduce system prompt caching and tool schemas directly to the router to support multi-turn conversational histories.
- **Identity Enforcement**: Link customer lookups to validated OAuth JWT tokens rather than accepting raw request customer IDs.
- **Hybrid RAG**: Migrate the KB repository to use vector embeddings stored in a pgvector database extensions.
