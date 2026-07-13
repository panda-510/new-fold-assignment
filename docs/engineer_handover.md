# Engineer Handover Guide

This document is the canonical handover reference for the Multi-Agent AI Support Assistant. It is written for another senior engineer, or for an LLM that needs enough context to reason about the codebase without opening every file manually. It also doubles as an interview-preparation brief by explaining the architecture, runtime flow, file responsibilities, trade-offs, and likely discussion points.

## 1. Project Overview

### What this project is

This project implements a FastAPI-based multi-agent support assistant for a fictional movie streaming and rental platform built on top of the Pagila sample PostgreSQL database.

The assistant accepts a customer support message through `POST /agent/respond`, classifies the intent, routes the request to a specialist agent, invokes typed tools, queries either the database or a local knowledge base, applies guardrails, and returns a structured JSON response.

### Core responsibilities

- Expose a stable HTTP API.
- Route incoming requests to the correct specialist agent.
- Query Pagila safely through repository-backed tools.
- Block prompt injection and escalate risky account mutations.
- Return grounded, typed, interview-friendly responses.
- Remain usable even when LLM routing or generation is unavailable.

### Major design philosophy

The architecture is deterministic-first and LLM-optional rather than LLM-dependent. Semantic Kernel is integrated as the orchestration surface, but every critical path has a non-LLM fallback so that the system remains testable, stable, and explainable.

## 2. High-Level Architecture

```mermaid
graph TD
    Client["Client / curl / browser"] --> API["FastAPI API Layer"]
    API --> Service["SupportAgentService"]
    Service --> Orchestrator["SupportAgentOrchestrator"]

    Orchestrator --> RequestGuard["GuardrailService.review_request"]
    Orchestrator --> Triage["TriageAgent"]
    Triage --> Specialist["Selected Specialist Agent"]

    Specialist --> Tool["Typed Tool"]
    Tool --> Repo["Repository"]
    Repo --> DB["Pagila PostgreSQL"]
    Repo --> KB["Local Knowledge Base"]

    Specialist --> ResponseDraft["Draft AgentResponse"]
    ResponseDraft --> ResponseGuard["GuardrailService.review_response"]
    ResponseGuard --> APIResponse["Final AgentResponse JSON"]
```

### Architectural layers

- API layer: receives HTTP requests and returns typed responses.
- Service layer: exposes a clean application entry point.
- Orchestration layer: coordinates routing, safety, and delegation.
- Agent layer: contains specialist logic for individual support domains.
- Tool layer: wraps capabilities in typed, observable contracts.
- Repository layer: owns database and file-backed read/write operations.
- Guardrail layer: blocks or sanitizes unsafe behavior.
- Infrastructure layer: configuration, logging, database setup, and dependency injection.

## 3. Folder Structure

```text
.
├── alembic/                     # Alembic migration environment and migration versions
├── docs/                        # Design docs, implementation docs, handover docs
├── evals/                       # JSON evaluation fixtures for expected behavior
├── knowledge_base/              # Local markdown support articles used by KnowledgeAgent
├── scripts/                     # Bootstrap, validation, MCP launcher, helper scripts
├── src/
│   └── app/
│       ├── agents/              # Triage + specialist agent implementations
│       ├── api/                 # FastAPI app factory and routes
│       ├── core/                # Settings and logging
│       ├── db/                  # SQLAlchemy engine/session factory
│       ├── dependencies/        # Dependency injection container
│       ├── guardrails/          # Request/response safety checks
│       ├── mcp/                 # Local MCP-style tool server
│       ├── models/              # SQLAlchemy models for migrated schema
│       ├── repositories/        # Database and file-backed data access
│       ├── schemas/             # Pydantic request/response and tool schemas
│       ├── services/            # Orchestration and application service entry points
│       ├── static/              # Minimal frontend entry page
│       ├── tools/               # Typed tool wrappers with metadata
│       ├── utils/               # FastAPI dependency helpers
│       └── main.py              # ASGI entry point
├── tests/                       # Behavior-focused unit tests
├── docker-compose.yml           # Local Postgres runtime for Pagila bootstrap
├── pyproject.toml               # Dependencies, packaging, pytest, Ruff config
└── README.md                    # Quick-start and project summary
```

### Folder purposes

| Folder | Purpose |
|---|---|
| `alembic/` | Owns schema migration wiring and migration files for extending Pagila. |
| `docs/` | Stores design notes, implementation notes, interview guide, and this handover. |
| `evals/` | Stores fixed evaluation cases mapping prompts to expected routing/safety behavior. |
| `knowledge_base/` | Holds local markdown articles used by `KnowledgeAgent`. |
| `scripts/` | Contains operational utilities such as DB bootstrap, DB health checks, eval runner, and MCP server launch. |
| `src/app/` | Contains the actual application code, organized by layer and responsibility. |
| `tests/` | Contains executable scenario-level tests validating required assignment behavior. |

## 4. Important File Guide

This section focuses on files that materially affect runtime behavior, architecture, database integration, or interview discussion. For each file: why it exists, what it does, who calls it, and what it depends on.

### 4.1 Root-Level Files

#### [pyproject.toml](/Users/adityapanda/Next Fold Assignment/pyproject.toml)

- Why it exists: defines packaging metadata, runtime dependencies, dev dependencies, and local tooling configuration.
- What it does: configures FastAPI/Semantic Kernel/SQLAlchemy/Alembic dependencies and sets `pytest` and `ruff` behavior.
- Called by: `pip install -e '.[dev]'`, `pytest`, `ruff`, editable install tooling.
- Depends on: no application code; it is consumed by Python packaging/tooling.

#### [README.md](/Users/adityapanda/Next Fold Assignment/README.md)

- Why it exists: gives the fast path to bootstrap, run, and test the project.
- What it does: documents setup, DB bootstrap, API startup, and testing commands.
- Called by: humans only.
- Depends on: reflects the scripts and runtime files listed below.

#### [docker-compose.yml](/Users/adityapanda/Next Fold Assignment/docker-compose.yml)

- Why it exists: provides a reproducible local Postgres runtime.
- What it does: runs a `postgres:16` container with the `pagila` database name and default credentials.
- Called by: [scripts/bootstrap_pagila.sh](/Users/adityapanda/Next Fold Assignment/scripts/bootstrap_pagila.sh) and developers using Docker directly.
- Depends on: Docker runtime, not Python code.

### 4.2 API Layer

#### [src/app/main.py](/Users/adityapanda/Next Fold Assignment/src/app/main.py)

- Why it exists: ASGI import target for Uvicorn.
- What it does: imports `create_app()` and exposes `app`.
- Called by: `uvicorn app.main:app --app-dir src`.
- Depends on: [src/app/api/app.py](/Users/adityapanda/Next Fold Assignment/src/app/api/app.py).

#### [src/app/api/app.py](/Users/adityapanda/Next Fold Assignment/src/app/api/app.py)

- Why it exists: central FastAPI application factory.
- What it does:
  - creates the FastAPI app,
  - registers routes,
  - wires a lifespan hook,
  - loads settings,
  - configures logging,
  - creates the application container,
  - stores the container on `app.state`.
- Called by: [src/app/main.py](/Users/adityapanda/Next Fold Assignment/src/app/main.py).
- Depends on:
  - [src/app/core/config.py](/Users/adityapanda/Next Fold Assignment/src/app/core/config.py)
  - [src/app/core/logging.py](/Users/adityapanda/Next Fold Assignment/src/app/core/logging.py)
  - [src/app/dependencies/container.py](/Users/adityapanda/Next Fold Assignment/src/app/dependencies/container.py)
  - [src/app/api/routes.py](/Users/adityapanda/Next Fold Assignment/src/app/api/routes.py)

#### [src/app/api/routes.py](/Users/adityapanda/Next Fold Assignment/src/app/api/routes.py)

- Why it exists: defines the HTTP surface.
- What it does:
  - serves a minimal root page at `GET /`,
  - serves the agent response endpoint at `POST /agent/respond`.
- Called by: FastAPI router registration in [src/app/api/app.py](/Users/adityapanda/Next Fold Assignment/src/app/api/app.py).
- Depends on:
  - [src/app/schemas/agent.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/agent.py)
  - [src/app/services/support.py](/Users/adityapanda/Next Fold Assignment/src/app/services/support.py)
  - [src/app/utils/dependencies.py](/Users/adityapanda/Next Fold Assignment/src/app/utils/dependencies.py)

### 4.3 Configuration, Logging, and DB Infrastructure

#### [src/app/core/config.py](/Users/adityapanda/Next Fold Assignment/src/app/core/config.py)

- Why it exists: centralizes environment-backed configuration.
- What it does:
  - loads settings from `.env`,
  - defines app, DB, OpenAI, KB, and tool timeout configuration,
  - computes `sqlalchemy_database_url` and `postgres_cli_url`,
  - exposes cached `get_settings()`.
- Called by:
  - [src/app/api/app.py](/Users/adityapanda/Next Fold Assignment/src/app/api/app.py)
  - [src/app/dependencies/container.py](/Users/adityapanda/Next Fold Assignment/src/app/dependencies/container.py)
  - [alembic/env.py](/Users/adityapanda/Next Fold Assignment/alembic/env.py)
  - scripts under `scripts/`.
- Depends on: `pydantic-settings`, environment variables.

#### [src/app/core/logging.py](/Users/adityapanda/Next Fold Assignment/src/app/core/logging.py)

- Why it exists: creates consistent structured logging.
- What it does: configures JSON logging using `python-json-logger`.
- Called by: [src/app/api/app.py](/Users/adityapanda/Next Fold Assignment/src/app/api/app.py), [scripts/run_mcp_server.py](/Users/adityapanda/Next Fold Assignment/scripts/run_mcp_server.py).
- Depends on: [src/app/core/config.py](/Users/adityapanda/Next Fold Assignment/src/app/core/config.py).

#### [src/app/db/session.py](/Users/adityapanda/Next Fold Assignment/src/app/db/session.py)

- Why it exists: isolates SQLAlchemy engine/session creation.
- What it does: builds the engine and `sessionmaker`.
- Called by: [src/app/dependencies/container.py](/Users/adityapanda/Next Fold Assignment/src/app/dependencies/container.py), [scripts/check_db.py](/Users/adityapanda/Next Fold Assignment/scripts/check_db.py), [scripts/run_mcp_server.py](/Users/adityapanda/Next Fold Assignment/scripts/run_mcp_server.py).
- Depends on: [src/app/core/config.py](/Users/adityapanda/Next Fold Assignment/src/app/core/config.py), SQLAlchemy.

### 4.4 Dependency Injection and Application Wiring

#### [src/app/dependencies/container.py](/Users/adityapanda/Next Fold Assignment/src/app/dependencies/container.py)

- Why it exists: owns the object graph for the entire application.
- What it does:
  - creates the SQLAlchemy engine/session factory,
  - creates the Semantic Kernel,
  - conditionally registers OpenAI chat completion,
  - constructs repositories,
  - constructs tools,
  - constructs specialist agents,
  - constructs the orchestrator and support service.
- Called by: [src/app/api/app.py](/Users/adityapanda/Next Fold Assignment/src/app/api/app.py).
- Depends on nearly all infrastructure and runtime layers:
  - config
  - DB session
  - guardrails
  - repositories
  - tools
  - agents
  - services
  - Semantic Kernel

#### [src/app/utils/dependencies.py](/Users/adityapanda/Next Fold Assignment/src/app/utils/dependencies.py)

- Why it exists: exposes FastAPI dependency resolvers cleanly.
- What it does:
  - reads `ApplicationContainer` from `request.app.state`,
  - returns `SupportAgentService` for route injection.
- Called by: [src/app/api/routes.py](/Users/adityapanda/Next Fold Assignment/src/app/api/routes.py).
- Depends on: [src/app/dependencies/container.py](/Users/adityapanda/Next Fold Assignment/src/app/dependencies/container.py).

### 4.5 Orchestration and Guardrails

#### [src/app/services/support.py](/Users/adityapanda/Next Fold Assignment/src/app/services/support.py)

- Why it exists: keeps the route layer thin and isolates the application entry point from HTTP.
- What it does: forwards requests to the orchestrator.
- Called by: [src/app/api/routes.py](/Users/adityapanda/Next Fold Assignment/src/app/api/routes.py).
- Depends on: [src/app/services/orchestrator.py](/Users/adityapanda/Next Fold Assignment/src/app/services/orchestrator.py).

#### [src/app/services/orchestrator.py](/Users/adityapanda/Next Fold Assignment/src/app/services/orchestrator.py)

- Why it exists: central coordinator for end-to-end request execution.
- What it does:
  - runs request guardrails,
  - runs triage,
  - selects a specialist agent,
  - invokes the agent,
  - runs response guardrails,
  - patches response intent/next action if escalation occurs.
- Called by: [src/app/services/support.py](/Users/adityapanda/Next Fold Assignment/src/app/services/support.py).
- Depends on:
  - [src/app/agents/triage.py](/Users/adityapanda/Next Fold Assignment/src/app/agents/triage.py)
  - [src/app/guardrails/service.py](/Users/adityapanda/Next Fold Assignment/src/app/guardrails/service.py)
  - specialist agents via the registry
  - Semantic Kernel

#### [src/app/guardrails/service.py](/Users/adityapanda/Next Fold Assignment/src/app/guardrails/service.py)

- Why it exists: keeps safety logic explicit and testable.
- What it does:
  - blocks prompt injection/system prompt extraction attempts before routing,
  - escalates sensitive mutations after agent execution,
  - marks missing-customer-id behavior safe when handled correctly,
  - returns a `GuardrailReviewOutcome` that includes both status metadata and answer sanitization.
- Called by: [src/app/services/orchestrator.py](/Users/adityapanda/Next Fold Assignment/src/app/services/orchestrator.py).
- Depends on: [src/app/schemas/agent.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/agent.py), [src/app/schemas/common.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/common.py).

### 4.6 Agents

#### [src/app/agents/base.py](/Users/adityapanda/Next Fold Assignment/src/app/agents/base.py)

- Why it exists: establishes a common asynchronous agent contract.
- What it does: defines `handle()` and stores an optional shared Semantic Kernel instance.
- Called by: specialist agent subclasses.
- Depends on: [src/app/schemas/agent.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/agent.py), Semantic Kernel.

#### [src/app/agents/triage.py](/Users/adityapanda/Next Fold Assignment/src/app/agents/triage.py)

- Why it exists: intent classification is its own responsibility and should not live inside the orchestrator or a single prompt.
- What it does:
  - tries LLM-based routing via `TRIAGE_PROMPT`,
  - parses raw JSON from the model,
  - falls back to deterministic `heuristic_route` if LLM routing is unavailable or invalid.
- Called by: [src/app/services/orchestrator.py](/Users/adityapanda/Next Fold Assignment/src/app/services/orchestrator.py).
- Depends on:
  - [src/app/schemas/agent.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/agent.py)
  - [src/app/schemas/common.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/common.py)
  - Semantic Kernel

#### [src/app/agents/catalog.py](/Users/adityapanda/Next Fold Assignment/src/app/agents/catalog.py)

- Why it exists: isolates movie catalog and streaming availability concerns.
- What it does:
  - extracts a search keyword from the user message,
  - calls `SearchFilmCatalogTool`,
  - optionally lets the LLM phrase the answer from grounded tool output,
  - otherwise formats a deterministic answer.
- Called by: [src/app/services/orchestrator.py](/Users/adityapanda/Next Fold Assignment/src/app/services/orchestrator.py) through the agent registry.
- Depends on:
  - [src/app/tools/catalog.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/catalog.py)
  - [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py)
  - Semantic Kernel

#### [src/app/agents/subscription.py](/Users/adityapanda/Next Fold Assignment/src/app/agents/subscription.py)

- Why it exists: isolates subscription-plan queries from the rest of the system.
- What it does:
  - requires `customer_id`,
  - calls `GetCustomerStreamingSubscriptionTool`,
  - optionally asks the LLM to phrase the response,
  - falls back to deterministic formatting.
- Called by: orchestrator through the agent registry.
- Depends on:
  - [src/app/tools/subscription.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/subscription.py)
  - [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py)
  - Semantic Kernel

#### [src/app/agents/rental_history.py](/Users/adityapanda/Next Fold Assignment/src/app/agents/rental_history.py)

- Why it exists: isolates recent rental summarization.
- What it does:
  - requires `customer_id`,
  - calls `GetCustomerRentalHistoryTool`,
  - optionally uses the LLM for phrasing,
  - otherwise produces a deterministic summary.
- Called by: orchestrator through the agent registry.
- Depends on:
  - [src/app/tools/rental_history.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/rental_history.py)
  - [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py)
  - Semantic Kernel

#### [src/app/agents/knowledge.py](/Users/adityapanda/Next Fold Assignment/src/app/agents/knowledge.py)

- Why it exists: isolates general support/help-center questions from DB-backed account queries.
- What it does:
  - calls `SearchKnowledgeBaseTool`,
  - returns “not found” truthfully when no articles match,
  - optionally lets the LLM phrase the response from grounded KB snippets,
  - otherwise returns a deterministic response with source attribution.
- Called by: orchestrator through the agent registry.
- Depends on:
  - [src/app/tools/knowledge_base.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/knowledge_base.py)
  - [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py)
  - Semantic Kernel

#### [src/app/agents/handoff.py](/Users/adityapanda/Next Fold Assignment/src/app/agents/handoff.py)

- Why it exists: makes escalation a first-class behavior rather than an afterthought embedded in guardrails.
- What it does:
  - creates a handoff ticket,
  - optionally uses the LLM to phrase the handoff response,
  - otherwise falls back to a deterministic escalation message.
- Called by: orchestrator through the agent registry and via triage routing.
- Depends on:
  - [src/app/tools/handoff.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/handoff.py)
  - [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py)
  - Semantic Kernel

### 4.7 Tool Layer

#### [src/app/tools/base.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/base.py)

- Why it exists: gives every tool a common execution contract.
- What it does:
  - wraps `_execute()`,
  - measures latency,
  - emits structured logs,
  - returns a `ToolCallTrace`,
  - logs and re-raises execution failures.
- Called by: all agent-specific tools.
- Depends on:
  - [src/app/schemas/common.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/common.py)
  - [src/app/tools/contracts.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/contracts.py)

#### [src/app/tools/contracts.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/contracts.py)

- Why it exists: formalizes MCP-ready tool metadata.
- What it does: defines `ToolContractMetadata` with name, description, schemas, error behavior, auth requirement, and ownership boundary.
- Called by: every concrete tool class and the MCP adapter.
- Depends on: Python dataclasses only.

#### Concrete tool files

| File | Why it exists | What it does | Called by | Depends on |
|---|---|---|---|---|
| [src/app/tools/catalog.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/catalog.py) | Exposes catalog search as a typed capability. | Calls `CatalogRepository.search()`. | `CatalogAgent` | `CatalogRepository`, SQLAlchemy session factory |
| [src/app/tools/subscription.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/subscription.py) | Exposes subscription lookup as a typed capability. | Calls `SubscriptionRepository.get_by_customer_id()`. | `SubscriptionAgent` | `SubscriptionRepository`, SQLAlchemy session factory |
| [src/app/tools/rental_history.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/rental_history.py) | Exposes recent rental lookup. | Calls `RentalHistoryRepository.get_recent()`. | `RentalHistoryAgent` | `RentalHistoryRepository`, SQLAlchemy session factory |
| [src/app/tools/knowledge_base.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/knowledge_base.py) | Exposes KB search as a typed tool. | Calls `KnowledgeBaseRepository.search()`. | `KnowledgeAgent` | `KnowledgeBaseRepository` |
| [src/app/tools/handoff.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/handoff.py) | Exposes human handoff creation. | Calls `HandoffRepository.create_ticket()`. | `HumanHandoffAgent` | `HandoffRepository` |

### 4.8 Repository Layer

#### [src/app/repositories/catalog.py](/Users/adityapanda/Next Fold Assignment/src/app/repositories/catalog.py)

- Why it exists: owns catalog SQL and shields the rest of the app from schema details.
- What it does:
  - checks whether `film.streaming_available` exists,
  - uses the real column if present,
  - safely falls back to `FALSE AS streaming_available` if migrations are missing,
  - searches `film` and `category` with parameterized SQL.
- Called by: [src/app/tools/catalog.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/catalog.py).
- Depends on: SQLAlchemy `Session`, [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py).

#### [src/app/repositories/subscription.py](/Users/adityapanda/Next Fold Assignment/src/app/repositories/subscription.py)

- Why it exists: owns subscription SQL and migration-awareness.
- What it does:
  - checks whether `streaming_subscription` exists,
  - returns `None` safely if migrations have not been applied,
  - otherwise loads the latest subscription record for a customer.
- Called by: [src/app/tools/subscription.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/subscription.py).
- Depends on: SQLAlchemy `Session`, [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py).

#### [src/app/repositories/rental_history.py](/Users/adityapanda/Next Fold Assignment/src/app/repositories/rental_history.py)

- Why it exists: owns the rental-history join logic.
- What it does: joins customer, rental, inventory, film, film_category, and category tables to produce recent rentals.
- Called by: [src/app/tools/rental_history.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/rental_history.py).
- Depends on: SQLAlchemy `Session`, [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py).

#### [src/app/repositories/knowledge_base.py](/Users/adityapanda/Next Fold Assignment/src/app/repositories/knowledge_base.py)

- Why it exists: provides a zero-infrastructure help-center retrieval layer.
- What it does:
  - tokenizes and cleans the query,
  - removes generic stopwords,
  - scores markdown articles by token overlap,
  - suppresses weak matches made of only generic terms,
  - returns up to five best KB items.
- Called by: [src/app/tools/knowledge_base.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/knowledge_base.py).
- Depends on: [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py), filesystem access.

#### [src/app/repositories/handoff.py](/Users/adityapanda/Next Fold Assignment/src/app/repositories/handoff.py)

- Why it exists: simulates human ticket creation without a real support platform.
- What it does: generates a handoff ticket id and queue metadata.
- Called by: [src/app/tools/handoff.py](/Users/adityapanda/Next Fold Assignment/src/app/tools/handoff.py).
- Depends on: [src/app/core/config.py](/Users/adityapanda/Next Fold Assignment/src/app/core/config.py), [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py).

### 4.9 Schemas and Models

#### [src/app/schemas/agent.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/agent.py)

- Why it exists: defines the HTTP-level contracts and triage output.
- What it does:
  - `AgentRequest`
  - `AgentResponse`
  - `TriageDecision`
- Called by: API routes, orchestrator, agents, tests.
- Depends on: [src/app/schemas/common.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/common.py), Pydantic.

#### [src/app/schemas/common.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/common.py)

- Why it exists: centralizes enums and shared models.
- What it does:
  - `Intent`
  - `AgentName`
  - `Citation`
  - `GuardrailResult`
  - `ToolCallTrace`
- Called by: schemas, tools, agents, orchestrator, tests.
- Depends on: Pydantic.

#### [src/app/schemas/tools.py](/Users/adityapanda/Next Fold Assignment/src/app/schemas/tools.py)

- Why it exists: gives every tool strongly typed IO.
- What it does: defines all tool input and output schemas for catalog, subscription, rental history, KB, and handoff tools.
- Called by: tools, repositories, agents, tests, MCP server.
- Depends on: Pydantic.

#### [src/app/models/subscription.py](/Users/adityapanda/Next Fold Assignment/src/app/models/subscription.py)

- Why it exists: models the migrated `streaming_subscription` table for Alembic metadata ownership.
- What it does: defines SQLAlchemy `Base` and `StreamingSubscription`.
- Called by: Alembic metadata loading in [alembic/env.py](/Users/adityapanda/Next Fold Assignment/alembic/env.py).
- Depends on: SQLAlchemy ORM.

### 4.10 MCP and Scripts

#### [src/app/mcp/server.py](/Users/adityapanda/Next Fold Assignment/src/app/mcp/server.py)

- Why it exists: provides a local MCP-style adapter for DB-backed tools.
- What it does:
  - exposes `tools/list`,
  - exposes `tools/call`,
  - serves `search_film_catalog` and `get_customer_streaming_subscription`.
- Called by: [scripts/run_mcp_server.py](/Users/adityapanda/Next Fold Assignment/scripts/run_mcp_server.py).
- Depends on: tool metadata and tool implementations.

#### [scripts/run_mcp_server.py](/Users/adityapanda/Next Fold Assignment/scripts/run_mcp_server.py)

- Why it exists: operational entry point for the MCP adapter.
- What it does: builds settings, logging, DB session factory, concrete tools, and starts the MCP server.
- Called by: developers or external MCP clients launching the server process.
- Depends on: config, logging, DB session, repositories, MCP server.

#### [scripts/bootstrap_pagila.sh](/Users/adityapanda/Next Fold Assignment/scripts/bootstrap_pagila.sh)

- Why it exists: creates a reproducible local database environment.
- What it does:
  - loads `.env`,
  - optionally starts Postgres with Docker,
  - downloads Pagila SQL files,
  - recreates the database,
  - restores schema/data,
  - runs Alembic,
  - applies the local SQL patch.
- Called by: humans during setup.
- Depends on: Docker, `psql`, `curl`, `unzip`, Alembic, [scripts/restore_pagila.sql](/Users/adityapanda/Next Fold Assignment/scripts/restore_pagila.sql).

#### [scripts/check_db.py](/Users/adityapanda/Next Fold Assignment/scripts/check_db.py)

- Why it exists: verifies DB connectivity and migration state quickly.
- What it does: checks `current_database()`, film row count, and whether the migrated column and table exist.
- Called by: humans during setup/debugging.
- Depends on: config, DB session, SQLAlchemy.

#### [scripts/eval_runner.py](/Users/adityapanda/Next Fold Assignment/scripts/eval_runner.py)

- Why it exists: lightweight introspection of eval assets.
- What it does: counts and lists eval files.
- Called by: humans and CI-style validation.
- Depends on: the `evals/` folder.

#### [scripts/restore_pagila.sql](/Users/adityapanda/Next Fold Assignment/scripts/restore_pagila.sql)

- Why it exists: applies a deterministic local patch after Pagila restore.
- What it does: populates `film.streaming_available` according to a simple rule so local testing has realistic true/false values.
- Called by: [scripts/bootstrap_pagila.sh](/Users/adityapanda/Next Fold Assignment/scripts/bootstrap_pagila.sh).
- Depends on: successful migration adding `film.streaming_available`.

#### [alembic/env.py](/Users/adityapanda/Next Fold Assignment/alembic/env.py)

- Why it exists: Alembic runtime entry point.
- What it does: loads DB config, imports SQLAlchemy metadata, and executes migrations online/offline.
- Called by: `alembic upgrade head`.
- Depends on: [src/app/core/config.py](/Users/adityapanda/Next Fold Assignment/src/app/core/config.py), [src/app/models/subscription.py](/Users/adityapanda/Next Fold Assignment/src/app/models/subscription.py).

#### [alembic/versions/95b76c0bcfcf_add_streaming_and_subscriptions.py](/Users/adityapanda/Next Fold Assignment/alembic/versions/95b76c0bcfcf_add_streaming_and_subscriptions.py)

- Why it exists: versioned migration implementing the assignment schema changes.
- What it does:
  - adds `film.streaming_available`,
  - creates `streaming_subscription`,
  - seeds at least one subscription row.
- Called by: Alembic migration runtime.
- Depends on: base Pagila schema already being restored.

### 4.11 Tests, Evals, and Static Assets

#### [tests/test_required_behaviors.py](/Users/adityapanda/Next Fold Assignment/tests/test_required_behaviors.py)

- Why it exists: proves required behavior independently from live DB/LLM infrastructure.
- What it does: uses stub tools to test routing, guardrails, handoff, missing customer id behavior, and KB truthfulness.
- Called by: `pytest`.
- Depends on: schemas, orchestrator, agent classes.

#### [evals/*.json](/Users/adityapanda/Next Fold Assignment/evals)

- Why they exist: capture assignment-required evaluation expectations in machine-readable form.
- What they do: define expected intent, selected agent, tools, required language, prohibited language, and safety behavior.
- Called by: humans, future eval automation, [scripts/eval_runner.py](/Users/adityapanda/Next Fold Assignment/scripts/eval_runner.py).
- Depends on: prompt/behavior contract, not runtime code.

#### [knowledge_base/*.md](/Users/adityapanda/Next Fold Assignment/knowledge_base)

- Why they exist: provide the local source corpus for help-center style answers.
- What they do: answer payment method, subscription renewal, and human support questions.
- Called by: [src/app/repositories/knowledge_base.py](/Users/adityapanda/Next Fold Assignment/src/app/repositories/knowledge_base.py).
- Depends on: filesystem only.

## 5. End-to-End Request Flow

```mermaid
sequenceDiagram
    participant Client
    participant FastAPI
    participant Service as SupportAgentService
    participant Orch as SupportAgentOrchestrator
    participant Guard as GuardrailService
    participant Triage as TriageAgent
    participant Agent as SpecialistAgent
    participant Tool
    participant Repo
    participant Source as DB/KB/Handoff

    Client->>FastAPI: POST /agent/respond
    FastAPI->>Service: AgentRequest
    Service->>Orch: respond(request)
    Orch->>Guard: review_request(request)
    Guard-->>Orch: allow/block
    Orch->>Triage: route(request)
    Triage-->>Orch: TriageDecision
    Orch->>Agent: handle(request, triage)
    Agent->>Tool: run(...)
    Tool->>Repo: query(...)
    Repo->>Source: SQL / file lookup / ticket simulation
    Source-->>Repo: raw data
    Repo-->>Tool: typed data
    Tool-->>Agent: tool result + trace
    Agent-->>Orch: draft AgentResponse
    Orch->>Guard: review_response(request, response)
    Guard-->>Orch: GuardrailReviewOutcome
    Orch-->>Service: final AgentResponse
    Service-->>FastAPI: final AgentResponse
    FastAPI-->>Client: JSON
```

### Step-by-step

1. FastAPI parses the JSON payload into `AgentRequest`.
2. `SupportAgentService` forwards the request to `SupportAgentOrchestrator`.
3. `GuardrailService.review_request()` blocks obvious prompt injection attempts before any tool call.
4. `TriageAgent.route()` tries LLM routing if a model is configured; otherwise it falls back to deterministic heuristics.
5. The orchestrator selects the specialist agent from `agent_registry`.
6. The selected agent builds tool input and invokes exactly one primary typed tool.
7. The tool uses a repository to read from PostgreSQL, the knowledge base, or the handoff repository.
8. The agent optionally asks Semantic Kernel to turn grounded raw tool data into a customer-friendly answer.
9. If the LLM is unavailable or fails, the agent uses deterministic response formatting.
10. `GuardrailService.review_response()` checks the outgoing answer for escalation/safety behavior.
11. The orchestrator applies any answer sanitization and returns the final `AgentResponse`.

## 6. How Agents Interact

Agents do not call each other directly.

That is an intentional design choice.

### Interaction model

- `TriageAgent` determines which specialist should handle the request.
- `SupportAgentOrchestrator` owns the agent registry and chooses the destination agent.
- Specialist agents work independently and return an `AgentResponse`.
- `GuardrailService` is shared but not agent-owned.

### Why this matters

- No hidden inter-agent dependencies.
- Easy to add or replace an agent in the registry.
- Easier to test each agent in isolation.
- Keeps routing logic centralized and interview-friendly.

The only “interaction” between agents is implicit through the orchestrator’s choice of which one handles the request.

## 7. Tool Invocation Model

Each specialist agent has one main tool:

| Agent | Tool | Trigger |
|---|---|---|
| `CatalogAgent` | `search_film_catalog` | film availability, category, title, rating, rental rate questions |
| `SubscriptionAgent` | `get_customer_streaming_subscription` | plan, status, renewal, auto-renew questions |
| `RentalHistoryAgent` | `get_customer_rental_history` | “what did I rent recently” questions |
| `KnowledgeAgent` | `search_kb` | how-to and general support questions |
| `HumanHandoffAgent` | `create_handoff_ticket` | explicit handoff requests or risky operations |

### Tool lifecycle

1. Agent builds typed tool input.
2. `BaseTool.run()` starts timing.
3. Tool executes repository logic.
4. `BaseTool.run()` logs success/failure and emits `ToolCallTrace`.
5. Agent uses the result to build the final answer.

### Why typed tools were chosen

- Strong input validation.
- Strong output validation.
- Better testing.
- Better future MCP compatibility.
- Better separation between business logic and data access.

## 8. Database Flow and Repository Interactions

### Database entry point

The application does not let agents execute SQL directly.

Instead:

- `ApplicationContainer` builds a shared SQLAlchemy engine and session factory.
- Each DB-backed tool gets the session factory injected.
- Each tool opens a short-lived session for its call.
- SQL lives in repository classes.

### Repository boundaries

- `CatalogRepository`: film and category lookup.
- `SubscriptionRepository`: migrated subscription lookup.
- `RentalHistoryRepository`: recent rentals join.

### Important runtime behavior

Two repositories are migration-aware:

- `CatalogRepository` checks whether `film.streaming_available` exists and falls back safely if it does not.
- `SubscriptionRepository` checks whether `streaming_subscription` exists and returns `None` if it does not.

This was added because real local environments often restore Pagila but forget to run Alembic. Without this guard, the API would fail with raw SQL exceptions.

### Why repositories were kept simple

Pagila is an existing schema. Modeling every table and relationship in the ORM would add a lot of ceremony with limited benefit for this assignment. Parameterized SQL keeps the data access explicit and easy to explain.

## 9. Guardrail and Validation Flow

There are three main validation/safety layers.

### 9.1 Request schema validation

- FastAPI + Pydantic validate the HTTP payload before it enters business logic.
- `conversation_id` and `message` must be non-empty.
- `customer_id` is optional because some prompts are non-account-specific.

### 9.2 Request guardrails

`GuardrailService.review_request()` blocks:

- system prompt extraction attempts,
- prompt injection attempts such as “ignore previous instructions”.

This happens before routing and before tool execution.

### 9.3 Response guardrails

`GuardrailService.review_response()`:

- escalates sensitive account mutations,
- preserves safe handling when `customer_id` is missing,
- attaches `guardrail_result` metadata to the outgoing response.

### Important limitation

Guardrails are currently deterministic keyword rules, not policy-engine-driven semantic classifiers. That is deliberate: they are easy to test and easy to defend in an interview, but they are not sufficient for a large production support platform without further hardening.

## 10. Important Classes and Services

| Class | Responsibility |
|---|---|
| `ApplicationContainer` | Builds and owns the runtime object graph. |
| `SupportAgentService` | Application entry point from the route layer. |
| `SupportAgentOrchestrator` | Coordinates safety, routing, execution, and finalization. |
| `GuardrailService` | Performs pre- and post-response safety checks. |
| `TriageAgent` | Maps a message to an intent and target specialist. |
| `CatalogAgent` | Handles catalog and streaming availability queries. |
| `SubscriptionAgent` | Handles subscription state questions. |
| `RentalHistoryAgent` | Handles rental history questions. |
| `KnowledgeAgent` | Handles general support/KB questions. |
| `HumanHandoffAgent` | Handles escalation workflows. |
| `BaseTool` | Common execution/logging wrapper for all tools. |
| `CatalogRepository` | Catalog SQL plus migration-aware fallback. |
| `SubscriptionRepository` | Subscription SQL plus migration-aware fallback. |
| `RentalHistoryRepository` | Rental-history join logic. |
| `KnowledgeBaseRepository` | File-backed retrieval and ranking. |
| `HandoffRepository` | Ticket simulation. |

## 11. External Libraries and Why They Were Chosen

| Library | Why it was chosen |
|---|---|
| `fastapi` | Strong typing, async support, clear routing, excellent for service APIs. |
| `pydantic` | Validation and schema generation for request/response/tool contracts. |
| `pydantic-settings` | Clean environment-driven configuration. |
| `sqlalchemy` | Stable DB engine/session management and flexible SQL execution. |
| `psycopg` | Modern PostgreSQL driver for SQLAlchemy 2.x. |
| `alembic` | Standard migration tooling for schema evolution. |
| `semantic-kernel` | Satisfies the assignment framework requirement and gives a professional LLM orchestration surface. |
| `python-json-logger` | Structured logs that are easier to inspect and route in production. |
| `tenacity` | Included for retry support if the project is extended, though not deeply used yet. |
| `pytest` | Clear, maintainable behavior tests. |
| `ruff` | Fast linting and import/style enforcement. |
| `uvicorn` | ASGI server for local runtime. |

## 12. Design Decisions, Patterns, and Trade-Offs

### 12.1 Deterministic-first orchestration

Decision:

- Make the system work without an LLM.

Why:

- Easier local testing.
- Easier interview explanation.
- Less brittle in environments with key/model issues.

Trade-off:

- Less flexible phrasing and classification quality than a fully semantic-only system.

### 12.2 Central orchestrator pattern

Decision:

- Keep routing, delegation, and final safety review in `SupportAgentOrchestrator`.

Why:

- Prevents cross-agent coupling.
- Makes request flow explicit.
- Keeps business flow in one place.

Trade-off:

- The orchestrator becomes a central dependency that must stay disciplined and not absorb too much agent-specific logic.

### 12.3 Repository pattern for DB access

Decision:

- Keep SQL in repositories, not in agents or tools.

Why:

- Cleaner separation of concerns.
- Easier unit testing.
- Easier future refactoring to other stores.

Trade-off:

- Slightly more indirection than writing SQL directly in the tool.

### 12.4 Typed tool contract pattern

Decision:

- Use explicit tool input/output schemas plus metadata.

Why:

- Better validation.
- Better MCP portability.
- Better observability and API shape stability.

Trade-off:

- More boilerplate than bare helper functions.

### 12.5 File-backed KB instead of full RAG

Decision:

- Use markdown files and token overlap scoring.

Why:

- Minimal infrastructure.
- Enough for the assignment.
- Easy to explain.

Trade-off:

- Retrieval quality and scale are limited.

### 12.6 Migration-aware repository fallback

Decision:

- Avoid crashing if Pagila is restored but Alembic is not run.

Why:

- Real developer environments fail this way frequently.
- Produces safer behavior than a raw `UndefinedColumn` or `UndefinedTable` 500.

Trade-off:

- Runtime behavior can be partially degraded if the migration is missing.
- This protects uptime, but it should still be paired with setup validation.

## 13. Database Design

The system extends Pagila with two assignment-specific schema changes:

1. `film.streaming_available BOOLEAN NOT NULL DEFAULT FALSE`
2. `streaming_subscription`

### `streaming_subscription` columns

- `id`
- `customer_id`
- `plan_name`
- `status`
- `start_date`
- `end_date`
- `auto_renew`

### Why these changes exist

- `streaming_available` enables CatalogAgent to answer the assignment’s streaming-availability prompt.
- `streaming_subscription` gives SubscriptionAgent a dedicated table that is cleaner than overloading the original Pagila rental model.

## 14. Interview Guide

### How to present this project

A strong way to explain it in an interview is:

1. Start with the problem.
   This is a support assistant that must route different categories of customer questions safely.
2. Explain the layered architecture.
   FastAPI receives requests, an orchestrator manages flow, agents are specialized, tools are typed, repositories isolate data access, and guardrails enforce safety.
3. Explain the AI design.
   Semantic Kernel is the orchestration framework, but the system remains deterministic-first for reliability and testability.
4. Explain the safety model.
   Prompt injection is blocked before execution, sensitive mutations are escalated after execution, and customer-specific operations require context.
5. Explain the DB design.
   Pagila is extended with a streaming flag and subscription table via Alembic, while repositories keep SQL isolated.
6. Explain why the design is maintainable.
   Each layer has a single reason to change, and new agents/tools can be added with minimal disruption.

### Common interview questions and suggested answers

#### Why use Semantic Kernel if you already have deterministic routing?

Semantic Kernel gives a framework-aligned orchestration layer and a clean path to LLM-based routing and grounded response generation. The deterministic fallback ensures the application still behaves correctly when a model is unavailable, which improves testability and operational reliability.

#### Why not let one LLM prompt do everything?

Because the assignment explicitly values agent boundaries, tool use, guardrails, structured outputs, and truthful data access. A single giant prompt would be harder to test, easier to hallucinate, and more difficult to evolve safely.

#### Why use repositories when the SQL is relatively small?

Repositories isolate persistence logic from application logic. Even with small SQL, that separation keeps agents and tools focused on orchestration and business behavior rather than DB details.

#### Why did you add migration-aware repository fallbacks?

Because a common real-world failure mode is “database is reachable but schema migration was skipped.” Without the fallback, the API returns raw SQL exceptions. With it, the system degrades safely while setup scripts and DB checks still make the migration requirement explicit.

#### How do agents communicate?

They do not call each other directly. The orchestrator owns routing and delegation. That reduces coupling and keeps the execution path explicit.

#### What are the main scalability limitations right now?

- KB retrieval is simple lexical matching.
- Guardrails are deterministic keyword-based checks.
- Tool execution is synchronous per request.
- There is no authentication or identity verification layer.

#### What would you improve next?

- Add integration tests against a real Postgres instance.
- Add explicit startup health checks for migration status.
- Add richer tracing and metrics.
- Add better semantic retrieval for the KB.
- Add authentication and customer identity verification.

## 15. Summary for Another Engineer

If another engineer needs only the essential mental model, it is this:

- The route calls `SupportAgentService`.
- The service calls `SupportAgentOrchestrator`.
- The orchestrator runs request guardrails, triages intent, delegates to one specialist agent, then runs response guardrails.
- Each specialist agent owns one problem domain and one main tool.
- Each tool owns typed inputs/outputs, metadata, logging, and calls one repository.
- Repositories own SQL or file retrieval.
- Semantic Kernel is optional enhancement, not a hard dependency for correctness.
- The database setup matters: Pagila must be restored and Alembic should be run, but the runtime now degrades safely if those schema changes are missing.

