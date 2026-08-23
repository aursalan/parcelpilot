# Overview

ParcelPilot Support Agent is an AI-powered support chatbot designed to serve both ParcelPilot customers and authorised internal support/operations staff through the same conversational interface.

The key design decision is that the agent is **user-aware and data-scoped**. Each authenticated user is associated with the account and operational data they are allowed to access. The agent uses this identity and account context
when retrieving information, ensuring that responses are based only on data available to that user.

This allows the same underlying agent to support different user contexts:

- **Customers** can ask questions about their own shipments, orders, account, tickets, and applicable policies.
- **Support / Operations staff** can investigate the customer issues and operational information available to their authorised account context.

For example, a customer can ask:
> "What's the status of my shipment?"

while an authorised support user can investigate:

> "Why was this customer's pickup missed?"

The agent determines what information is required, retrieves the relevant structured or document-based data through its tools, and responds using the available context. When a request cannot be reliably resolved or requires
human intervention, the workflow can escalate the issue.

---
# How to Run and setup
### Prerequisites

The following tools are required to run the project locally:

- Python
- Node.js and npm
- Supabase CLI
- A Supabase account/project

---

### 1. Clone the Repository

```bash
git clone https://github.com/aursalan/parcelpilot.git
cd parcelpilot
```

### 2. Configure Environment Variables

The repository contains .env.example files for the required environment
variables.

Create the corresponding .env files from the examples and provide the
credentials for your Supabase project and other required services.

Do not commit the resulting .env files to the repository.

### 3. Create the Supabase Project

Create a new project in Supabase.

After creating the project, navigate to the project directory containing
the Supabase configuration and link the local project to the remote
Supabase project:

`npx supabase link --project-ref <project-ref>`

Replace <project-ref> with the project reference of your Supabase
project.

### 4. Create the Database Schema and Seed Data

The repository contains the database migrations and synthetic
demonstration data under:

From the directory containing the Supabase configuration, run:

`npx supabase db push --include-seed`

This applies the database migrations and loads the included synthetic
seed data into the Supabase project.

No manual table creation or manual data insertion is required.

### 5. Start the Python Backend

Navigate to the backend:

cd backend

Create a Python virtual environment:

python -m venv .venv

Activate the virtual environment.

Windows:

.\.venv\Scripts\Activate.ps1

Install the backend dependencies:

pip install -r requirements.txt

Start the Python API:

python api.py

The Python backend is now running and available to the frontend.

### 6. Start the Frontend

Open a new terminal and navigate to the frontend:

cd frontend

Install the Node.js dependencies:

npm install

Start the Next.js development server:

npm run dev

The frontend can then be accessed through the local development URL
shown by Next.js.

### Database Reproducibility

The Supabase schema and synthetic demonstration data required by the
application are included in the repository.

A fresh Supabase project can therefore be prepared using:

npx supabase db push --include-seed

The seed data is synthetic data created specifically for the assessment.
No production customer data is included.


---

# Architecture

ParcelPilot is built around a Next.js frontend, a Python agent backend,
and Supabase for authentication and persistent operational data.

The application supports both customers and authorised support/operations
users. Access begins with authentication, and the authenticated user's
identity determines the data available to the agent.

A separate application-level confirmation layer is used for operations
that can modify or escalate support cases. The agent can identify and
prepare the requested action, but the application asks the user for
confirmation before executing sensitive operations.

```mermaid
flowchart LR

    User["User"]

    subgraph Frontend["Next.js"]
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
    Documents["Policy Documents"]

    User --> Login
    Login --> Auth
    Auth --> Chat

    Chat --> API
    API --> Agent

    Agent --> Query
    Agent --> Search
    Agent --> Escalate

    Query --> Data
    Search --> Documents
```

---
# Agent Design

ParcelPilot uses a single AI support agent with three tools exposed
directly to the language model:

1. `query_database`
2. `search_documents`
3. `prepare_escalation`

The agent is intentionally not given direct access to ticket mutation
operations. Creating, updating, and closing tickets are handled by the
application layer after the agent has determined that an action is
required.

This creates a separation between **reasoning** and **execution**.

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

    Confirm -->|Confirmed| Create
    Confirm -->|Confirmed| Update
    Confirm -->|Confirmed| Close
    Confirm -->|Rejected| Answer
```

---
# Tool Design 
## `query_database`

The `query_database` tool provides the agent with controlled access to
structured operational data.

The tool does not accept an `account_id` from the user or model.
Instead, it receives the authenticated user's ID and resolves the
corresponding account through the `account_users` table.

```mermaid
flowchart TD

    Agent["Support Agent"]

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

    Accounts[("accounts")]
    Orders[("orders")]
    Tickets[("tickets")]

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
```

---
## `search_documents`

The `search_documents` tool is responsible for retrieving authorized
policy and document information relevant to a user's question.

The retrieval pipeline uses semantic search rather than relying on
keyword matching alone.

```mermaid
flowchart TD

    Agent["Support Agent"]

    Search["search_documents"]

    User["authenticated_user_id"]
    Query["User Question"]

    Embed["Create Query Embedding"]

    NVIDIA["NVIDIA<br/>nemotron-3-embed-1b"]

    RPC["match_policy_documents RPC"]

    Authorized["Authorized Policy Documents"]

    Resolver["policy_resolver"]

    Resolution["Policy Resolution"]

    Result["Retrieved Documents<br/>+ Policy Resolution"]

    Agent --> Search

    Search --> Query
    Search --> User

    Query --> Embed
    Embed --> NVIDIA

    NVIDIA --> Embed

    Embed --> RPC
    User --> RPC

    RPC --> Authorized

    Authorized --> Resolver

    Resolver --> Resolution

    Resolution --> Result
    Authorized --> Result

    Result --> Search
    Search --> Agent
```

---

## `prepare_escalation`

`prepare_escalation` handles requests where the support issue needs to
be escalated to a support representative.

An important design decision is that the tool **does not create the
ticket directly**.

Instead, it:

1. Validates the authenticated user's identity.
2. Resolves the user's account through `account_users`.
3. Builds a proposed support ticket.
4. Returns the proposed ticket to the application.
5. Marks the operation as requiring confirmation.

```mermaid
flowchart TD

    Agent["Support Agent"]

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
    Confirmation -->|Rejected| Cancel

    Create --> UserID
    Create --> Account
    Create --> Ticket
```

---
# Document & Structured Data Handling

ParcelPilot separates operational data from policy and document data.
This allows the agent to use the appropriate source depending on the
type of question being asked.

```mermaid
flowchart TB

    Question["User Question"]

    Agent["Support Agent"]

    Structured["Structured Operational Data"]
    Documents["Unstructured Policy Documents"]

    DBTool["query_database"]
    SearchTool["search_documents"]

    Database[("Supabase / PostgreSQL")]

    Embeddings["NVIDIA Embeddings"]
    RPC["match_policy_documents"]
    Resolver["policy_resolver"]

    Answer["Grounded Response"]

    Question --> Agent

    Agent -->|Operational question| DBTool
    Agent -->|Policy / document question| SearchTool

    DBTool --> Database
    Database --> Structured
    Structured --> Answer

    SearchTool --> Embeddings
    Embeddings --> RPC
    RPC --> Documents
    Documents --> Resolver
    Resolver --> Answer

    Answer --> Agent
```

---

# Source Reliability & Conflict Handling

The system separates operational facts from policy information and uses
different sources depending on the type of question.

### Source Priority

For current operational state, the database is treated as the
authoritative source.

For policy questions, the system retrieves the relevant policy documents
and passes them through the policy resolver before providing an answer.

```mermaid
flowchart TD

    Question["User Question"]

    Decision{"What type of information is required?"}

    DB["Supabase / PostgreSQL"]
    Docs["Policy Documents"]

    Resolver["policy_resolver"]

    Evidence["Available Evidence"]

    Response["Agent Response"]

    Insufficient["Insufficient Evidence"]

    Question --> Decision

    Decision -->|Current operational state| DB
    Decision -->|Policy / rules| Docs

    Docs --> Resolver
    Resolver --> Evidence

    DB --> Evidence

    Evidence --> Response
    Evidence --> Insufficient

    Insufficient --> Response
```

---
# Major Technical Trade-offs

Several design decisions were made to keep the system reliable, easy to
reason about, and practical to extend.

### 1. Single Agent vs. Multi-Agent Architecture

I chose a single support agent with specialised tools instead of multiple
agents for customers, operations, policies, and escalations.

```mermaid
flowchart LR

    User["User"]

    Agent["Single Support Agent"]

    DB["query_database"]
    Docs["search_documents"]
    Escalate["prepare_escalation"]

    User --> Agent

    Agent --> DB
    Agent --> Docs
    Agent --> Escalate
```

---

# Product Note

## Additional Client Problem

In addition to answering direct support questions, I focused on reducing
the amount of manual investigation required to resolve a customer issue.

A support representative may need to look across account information,
orders, tickets, shipment status, and applicable policies before they can
respond to a customer.

The ParcelPilot Support Agent brings these sources into a single
conversational workflow.

For example, a question such as:

> "Can this shipment be cancelled?"

may require both the current operational state of the shipment and the
policy that applies to the account.

The agent can retrieve the relevant operational data, search the
applicable policy documents, resolve the policy, and provide a response
without requiring the support representative to manually search across
multiple systems.

The same workflow can also prepare actions such as creating an
escalation, while requiring explicit user confirmation before the action
is executed.

---

## What I Would Build Next

If this were developed further for ParcelPilot, I would focus on
turning the prototype into a complete support operations platform.

### 1. Richer Shipment Visibility

Integrate real-time carrier APIs so that support users can investigate
shipment events, delays, delivery exceptions, and tracking information
without switching systems.

### 2. Support Timeline

Provide a unified timeline containing:

- Customer messages
- Ticket events
- Shipment events
- Internal actions
- Escalations
- Policy decisions

This would give support representatives a complete view of an issue
before responding.

### 3. Agent Evaluation & Monitoring

Add systematic evaluation of agent responses and tool calls, including:

- Answer accuracy
- Tool selection accuracy
- Policy resolution accuracy
- Escalation accuracy
- Failed tool calls
- Unsupported answers

### 4. Stronger Operational Controls

For higher-risk operations, I would introduce configurable approval
levels based on the type of action and the user's role.

For example, closing a ticket could require a different level of
approval from issuing a financial credit.

### 5. Support Analytics

A support dashboard could show:

- Most common customer issues
- Average resolution time
- Escalation rate
- Frequently used policies
- Unresolved questions
- Agent resolution accuracy

This would allow ParcelPilot to identify recurring operational problems
rather than only resolving them individually.

---

## What I Intentionally Left Out

To keep the assessment focused on the core AI support workflow, I
intentionally left out several production-scale features.

These include:

- Real-time carrier integrations
- Automated customer notifications
- Advanced support-team administration
- Complex role and permission management
- Financial actions such as refunds or credits
- Production-grade observability and alerting
- Large-scale automated agent evaluation
- Full support analytics
- Multi-agent orchestration

These would be valuable in a production system, but implementing them
would have shifted the focus away from demonstrating the core support
agent, its tools, data handling, policy reasoning, and confirmation
workflow.

---

## Primary Product Metric

The primary metric I would use is:

### Support Resolution Time

**Average time taken by a support representative to resolve a customer
issue.**

The purpose of the product is not simply to generate an AI response.
It is to reduce the amount of investigation and manual work required
before a support issue can be resolved.

I would measure the baseline resolution time before introducing the
agent and compare it with resolution time when support representatives
use the agent.

A successful product should reduce resolution time **without reducing
resolution accuracy or increasing inappropriate escalations**.

---

## AI Tool Usage

AI coding tools were used as development assistants throughout the
implementation.

They were primarily used for:

- Exploring implementation approaches and architecture ideas.
- Debugging Python, Next.js, Supabase, and deployment issues.
- Refining the frontend UI and user experience.
- Reviewing and improving agent/tool implementations.
- Troubleshooting database migrations, seed data, and deployment
  configuration.
- Generating and refining documentation and Mermaid architecture
  diagrams.

AI assistance was used to accelerate development and debugging, while
the final system architecture, tool boundaries, database design,
confirmation workflow, product decisions, and implementation choices
were reviewed and integrated into the submitted solution.
