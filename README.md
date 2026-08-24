# Overview

ParcelPilot is an AI-powered support chatbot designed to serve both ParcelPilot customers and authorised internal support/operations staff through the same conversational interface.

The key design decision is that the agent is **user-aware and data-scoped**. Each authenticated user is associated with the account and operational data they are allowed to access. The agent uses this identity and account context when retrieving information, ensuring that responses are based only on data available to that user.

This allows the same underlying agent to support different user contexts:

- **Customers** can ask questions about their own shipments, orders, account, tickets, and applicable policies.
- **Support / Operations Staff** can investigate the customer issues and operational information available to their authorised account context.

For example, a customer can ask:
> "What's the status of my shipment?"

while an authorised support user can investigate:

> "Why was this customer's pickup missed?"

The agent determines what information is required, retrieves the relevant structured or document-based data through its tools, and responds using the available context. When a request cannot be reliably resolved or requires human intervention, the workflow can escalate the issue.

---
# How to Run and Setup
### Prerequisites

The following tools are required to run the project locally:

- Python
- Node.js and npm
- Supabase CLI
- A Supabase account/project
- A Langsmith account/project 

### 1. Clone the Repository

```bash
git clone https://github.com/aursalan/parcelpilot.git
cd parcelpilot
```

### 2. Configure Environment Variables

The repository contains `.env.example` file in **backend** and **frontend** directory for the required environment variables. Create the corresponding `.env` files from the examples and provide the credentials for your Supabase project and other required services.

### 3. Create the Supabase Project

Create a new project in Supabase. After creating the project, navigate to the project directory **backend/supabase** containing the Supabase configuration and link the local project to the remote Supabase project:

```bash 
npx supabase link --project-ref <project-ref>
```

Replace <project-ref> with the project reference of your Supabase project.

### 4. Create the Database Schema and Seed Data

The repository contains the database migrations and synthetic demonstration data under: **backend/supabase**

From the directory containing the Supabase configuration, run:

```bash
npx supabase db push --include-seed
```

This applies the database migrations and loads the included synthetic seed data into the Supabase project. No manual table creation or manual data insertion is required.

### 5. Start the Python Backend

Navigate to the backend:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment (Windows):

```bash
.\.venv\Scripts\Activate.ps1
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

Start the Python API:

```bash
python api.py
```

The Python backend is now running and available to the frontend.

### 6. Start the Frontend

Open a new terminal and navigate to the frontend:

```bash
cd frontend
```

Install the Node.js dependencies:

```bash
npm install
```

Start the Next.js development server:

```bash
npm run dev
```
The frontend can then be accessed through the local development URL shown by Next.js.

---

# Architecture

### High Level Design 
ParcelPilot is built around a Next.js frontend, a Python agent backend, and Supabase for authentication and persistent operational data.

The application supports both customers and authorised support/operations users. Access begins with authentication, and the authenticated user's identity determines the data available to the agent.

A separate application-level confirmation layer is used for operations that can modify or escalate support cases. The agent can identify and prepare the requested action, but the application asks the user for
confirmation before executing sensitive operations.

```mermaid
flowchart LR

    User["User"]

    subgraph Frontend["Next.js Frontend"]
        Login["Login"]
        Chat["Chat Interface"]
    end

    Auth["Supabase Auth"]
    API["Python API"]
    Agent["AI Support Agent"]

    subgraph Tools["Agent Tools"]
        Query["query_database"]
        Search["search_documents"]
        Escalate["prepare_escalation"]
    end

    Data["Supabase / PostgreSQL"]

    User --> Login
    Login --> Auth
    Auth --> Chat

    Chat --> API
    API --> Agent

    Agent --> Query
    Agent --> Search
    Agent --> Escalate

    Query --> Data
    Search --> Data
    Escalate --> Data
```

### Agent Design

ParcelPilot uses a single AI support agent with three tools exposed directly to the language model:

1. `query_database`
2. `search_documents`
3. `prepare_escalation`

The agent is intentionally not given direct access to ticket mutation operations. Creating, updating, and closing tickets are handled by the application layer after the agent has determined that an action is required. This creates a separation between **reasoning** and **execution**.

```mermaid
flowchart TD

    Request["User Request"]

    Agent["AI Support Agent"]

    Decision{"Required capability?"}

    Query["query_database"]
    Search["search_documents"]
    Escalate["prepare_escalation"]

    Resolver["policy_resolver"]

    Answer["Generate Answer"]

    Action["ACTION_REQUEST"]

    Confirm["Application Confirmation"]

    Create["create_ticket"]
    Update["update_ticket"]
    Close["close_ticket"]

    Request --> Agent
    Agent --> Decision

    Decision -->|Operational data| Query
    Decision -->|Policy / documents| Search
    Decision -->|Escalation / mutation| Escalate
    Decision -->|Can answer directly| Answer

    Query --> Answer

    Search --> Resolver
    Resolver --> Answer

    Escalate --> Action
    Action --> Confirm

    Confirm -->|Confirmed| Create --> Answer
    Confirm -->|Confirmed| Update --> Answer
    Confirm -->|Confirmed| Close --> Answer
    Confirm -->|Rejected| Answer

    Answer --> Agent
    Agent --> Request
```

The agent is instrumented with LangSmith for tracing and monitoring agent and tool execution.

Tool calls are traced individually, making it possible to inspect:

- Agent execution
- Tool selection
- Tool inputs and outputs
- Database operations
- Document retrieval
- Policy resolution
- Escalation preparation
- Execution flow and latency

This provides visibility into how the agent reaches a response and helps identify incorrect tool usage, retrieval issues, and unexpected agent behaviour.

### Tool Design 
#### 1. `query_database`

The `query_database` tool provides the agent with controlled access to structured operational data. The tool does not accept an `account_id` from the user or model. Instead, it receives the authenticated user's ID and resolves the corresponding account through the `account_users` table.

```mermaid
flowchart TD

    Agent[" AI Support Agent"]

    Query["query_database"]

    User["authenticated_user_id"]

    Membership[("account_users")]
    Account["Resolved account_id"]

    subgraph Read["Read Operations"]
        GetAccount["get_account"]
        GetOrder["get_order"]
        GetTicket["get_ticket"]
    end

    subgraph Mutations["Application-Controlled Mutations"]
        Update["update_ticket"]
        Close["close_ticket"]
    end

    Accounts[("accounts")] --> Query
    Orders[("orders")]  --> Query
    Tickets[("tickets")]  --> Query

    Agent --> Query

    Query --> User
    User --> Membership
    Membership --> Account

    Account --> GetAccount
    Account --> GetOrder
    Account --> GetTicket

    GetAccount --> Accounts
    GetOrder --> Orders
    GetTicket --> Tickets

    Update --> Tickets
    Close --> Tickets
    Query --> Agent
```

#### 2. `search_documents`

The `search_documents` tool is responsible for retrieving authorized policy and document information relevant to a user's question.
The retrieval pipeline uses semantic search rather than relying on keyword matching alone.

```mermaid
flowchart TD

    Agent["AI Support Agent"]

    Search["search_documents"]

    User["authenticated_user_id"]

    RPC["match_policy_documents RPC"]

    Resolver["policy_resolver"]

    Resolution["Policy Resolution"]

    Result["Retrieved Documents<br/>+ Policy Resolution"]

    Agent --> Search

    Search --> User
    User --> RPC

    RPC --> Resolver
    Resolver --> Resolution

    Resolution --> Result

    Result --> Search
    Search --> Agent
```

#### 3. `prepare_escalation`

The `prepare_escalation` tool handles requests where the support issue needs to be escalated to a support representative.

An important design decision is that the tool **does not create the ticket directly**.

Instead, it:

1. Validates the authenticated user's identity.
2. Resolves the user's account through `account_users`.
3. Builds a proposed support ticket.
4. Returns the proposed ticket to the application.
5. Marks the operation as requiring confirmation.

```mermaid
flowchart TD

    Agent["AI Support Agent"]

    Prepare["prepare_escalation"]

    UserID["authenticated_user_id"]

    Membership[("account_users")]

    Account["Resolved account_id"]

    Preview["Ticket Preview"]

    Confirmation{"Application Confirmation"}

    Create["create_ticket"]

    Ticket[("tickets")]

    Success["Ticket Created"]

    Cancel["Action Cancelled"]

    Agent --> Prepare

    Prepare --> UserID
    UserID --> Membership
    Membership --> Account

    Account --> Preview

    Preview --> Confirmation

    Confirmation -->|Confirmed| Create
    Confirmation -->|Rejected| Cancel --> Prepare

    Create --> Ticket --> Success --> Prepare
    Prepare --> Agent
```

### Document & Structured Data Handling

ParcelPilot separates operational data from policy and document data. This allows the agent to use the appropriate source depending on the type of question being asked.

```mermaid
flowchart LR

    Agent["AI Support Agent"]

    subgraph OP["Operational Data Flow"]
        DBTool["query_database"]
    end

    subgraph POL["Policy / Document Flow"]
        SearchTool["search_documents"]
        RPC["match_policy_documents RPC"]
        Resolver["policy_resolver"]
        Policy["Policy Resolution<br/>+ Documents"]

        SearchTool --> RPC
        RPC --> Resolver
        Resolver --> Policy
    end

    Database[("Supabase / PostgreSQL")]

    Agent --> DBTool
    Agent --> SearchTool

    DBTool --> Database
    RPC --> Database

    Database --> DBTool
    Database --> RPC

    Policy --> Agent
    DBTool --> Agent
```

### Source Reliability & Conflict Handling

The system separates operational facts from policy information and uses different sources depending on the type of question.

#### 1. Source Priority

- For current operational state, the database is treated as the authoritative source.
- For policy questions, the system retrieves the relevant policy documents and passes them through the policy resolver before providing an answer.

#### 2. Structured Data Reliability
For account, order, and ticket information, the agent relies on the structured database rather than attempting to infer the current state from previous conversation context. The database lookup is also scoped to the authenticated user's account. For orders and tickets, the resolved account_id is included in the query so that a record from another account does not satisfy the request. This makes the database the source of truth for questions about current operational state.

#### 3. Policy Reliability
Policy information is handled through the document retrieval pipeline.

The search_documents tool:
- Creates a semantic embedding for the user's question.
- Retrieves authorized policy documents.
- Passes the retrieved documents to policy_resolver.
- Returns the retrieved evidence and policy resolution to the agent.

The policy resolver is responsible for determining the applicable policy when multiple policy sources are relevant. More specific policy information can therefore take precedence over global policy information.

#### 4. Insufficient Evidence

The system does not attempt to manufacture an answer when the required policy evidence is unavailable. If the document search does not return authorized documents, the policy-resolution layer returns an INSUFFICIENT_EVIDENCE result with low confidence. The agent can then avoid presenting an unsupported policy decision as fact and can instead explain that the available information is insufficient.

#### 5. Conflicting Information

When information comes from different sources, the system uses the source appropriate to the question. When a policy-specific source overrides a global policy, the policy_resolver determines the applicable policy rather than leaving the agent to arbitrarily choose between conflicting documents. For operational facts, the current database state takes precedence over information that may have appeared earlier in the conversation. The overall principle is: **Use the authoritative source for the type of claim being made, and do not fabricate an answer when sufficient evidence is unavailable.**

### Major Technical Trade-offs

Several design decisions were made to keep the system reliable, easy to reason about, and practical to extend.

#### 1. Single Agent vs. Multi-Agent Architecture

I chose a single support agent with specialised tools instead of multiple agents for customers, operations, policies, and escalations.

- A multi-agent architecture could provide stronger separation between different domains, but it would also introduce additional orchestration, state management, and communication overhead.
- For the current problem size, a single agent with well-defined tools provides a simpler architecture while still supporting both customer and internal support workflows.

#### 2. Tool-Based Access vs. Direct Database Access
The agent is not given unrestricted access to the database. Instead, database operations are exposed through application-defined functions. This makes the operations available to the agent explicit and allows the application to control how user identity and account scope are applied. The trade-off is that every new database capability requires a dedicated tool or an extension to an existing tool, but this provides
much stronger control than allowing the model to construct arbitrary database operations.

#### 3. Agent Actions vs. Application-Controlled Mutations

The agent can determine that an action is required, but consequential operations are not directly executed by the model. Instead, the agent produces an action request and the application handles confirmation and execution.
This adds an extra interaction for operations such as creating, updating, or closing tickets. The trade-off is slightly more friction for the user in exchange for a safer boundary around consequential operations.

#### 4. Semantic Document Search vs. Keyword Search

Policy documents are retrieved using semantic embeddings rather than simple keyword matching. Semantic retrieval is better suited to natural-language support questions where the wording of the user's question may differ from the wording used in the policy document. The trade-off is additional infrastructure and embedding computation compared with a simpler keyword search approach.

#### 5. Stateless Agent vs. Persistent Agent State

The Python agent is designed to remain stateless. Persistent information such as accounts, orders, tickets, and policies is stored in the underlying data systems rather than being maintained inside the agent process.
This makes deployment and scaling simpler. The trade-off is that the agent must retrieve the required context from the data sources instead of relying on persistent in-memory state.

#### 6. Shared Agent vs. Separate Customer and Operations Agents

The same underlying agent is used for both customer-facing and internal support workflows.  The distinction comes from the authenticated user's identity and the data available to that user. This avoids duplicating agent logic for two user experiences. The trade-off is that the shared agent requires stronger attention to user context and access boundaries.

#### 7. Agent Observability vs. Minimal Infrastructure

I added LangSmith tracing to make agent and tool execution observable during development and evaluation. Without tracing, debugging an agent can be difficult because the final response does not always reveal why a particular tool was selected or what information was retrieved. The trade-off is introducing an additional observability dependency and configuration requirement, but the visibility into agent behaviour is valuable for debugging and evaluating reliability.

---

# Product

### Additional Client Problem: Trust and Reliability

I chose to focus on ParcelPilot's second additional problem: **trust and reliability**.

For a support AI to be useful in a logistics environment, users need to trust that its answers are based on the right information and that it will not take consequential actions without appropriate oversight.

I addressed this by designing the support workflow around reliable information retrieval, uncertainty handling, and controlled actions. The technical implementation and the reasoning behind these decisions are described in the Architecture and Agent Design sections above.

The goal is to make the agent **appropriately confident rather than confidently wrong**, while still keeping the support workflow fast and useful.

### What I Would Build Next

Beyond the submitted scope, I would build:

- Real-time carrier integrations for shipment tracking and exceptions.
- A unified customer/ticket/shipment timeline for support teams.
- Support analytics to identify recurring issues and operational trends.
- More granular role-based approval workflows for higher-risk actions.
- Automated customer notifications for important shipment or ticket events.

### What I Intentionally Left Out

I intentionally kept the submission focused on the core support-agent
workflow.

I left out:

- Real-time carrier integrations
- Advanced support analytics
- Production-scale agent evaluation
- Complex role and permission administration
- Financial operations such as refunds or credits
- Automated customer notification workflows
- Multi-agent orchestration

### Primary Product Metric

**Correct Resolution Rate**

The percentage of support interactions where the agent's answer or proposed resolution is confirmed to be correct. This metric directly measures whether the system is trustworthy and useful, rather than simply measuring how many conversations the agent handles.

---

# AI Tool Usage

AI coding tools were used as development assistants throughout the implementation.

They were primarily used for:

- Exploring implementation approaches and architecture ideas.
- Debugging Python, Next.js, Supabase, and deployment issues.
- Refining the frontend UI and user experience.
- Reviewing and improving agent/tool implementations.
- Troubleshooting database migrations, seed data, and deployment configuration.
- Generating and refining documentation and Mermaid architecture diagrams.

AI assistance was used to accelerate development and debugging, while the final system architecture, tool boundaries, database design, confirmation workflow, product decisions, and implementation choices were reviewed and integrated.
