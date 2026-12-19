# Acme Smart Support

**AI-Powered Customer Support & Intelligent Ticket Management System**

Acme Smart Support is a full-stack customer support demo. Customers create an account, ask questions grounded in company documents, review their conversation history, and track support tickets. Admins get a protected operations dashboard and can update ticket status and priority.

## Features

- Customer registration and login with Argon2 password hashing and signed JWT bearer tokens.
- Customer and admin roles. Customers can only see their own conversations and tickets; admin routes enforce role checks.
- RAG assistant with Gemini generation and Gemini embeddings + FAISS when configured. A local lexical retriever and excerpt response work without API credentials.
- Source filenames and a retrieval confidence score returned with each answer.
- Low-confidence or ungrounded requests trigger an automatic, prioritized ticket and a unique `ACM-000001` reference.
- SQLite persistence for accounts, conversation messages, retrieval confidence, and tickets. The original demo SQLite schema migrates on startup.
- Admin metrics for customers, total/status/priority ticket counts, retrieval confidence, escalations, recent tickets, customer activity, and common complaint subjects.
- A responsive Streamlit workspace with Chat, Conversations, Tickets, Account, and role-specific Dashboard navigation; source badges, reference excerpts, and confidence indicators.
- Request IDs, structured application logs, validation errors, OpenAPI docs, Docker Compose, and GitHub Actions CI.

## Architecture

```mermaid
flowchart LR
  C[Customer] --> UI[Streamlit UI]
  A[Support admin] --> UI
  UI -->|JWT bearer API| API[FastAPI]
  API --> AUTH[Auth and role checks]
  API --> RAG[Retriever and assistant]
  RAG --> DOCS[Company Markdown]
  RAG -. configured .-> EMB[Gemini embeddings + FAISS]
  RAG -. configured .-> GEN[Gemini generation]
  API --> DB[(SQLite)]
  DB --- USERS[Users and roles]
  DB --- HISTORY[Conversations and messages]
  DB --- TICKETS[Prioritized support tickets]
```

## Technology

| Area | Technology |
|---|---|
| Backend and API | Python, FastAPI, Pydantic |
| Customer and admin interface | Streamlit |
| Database | SQLite |
| Authentication | Argon2, JWT bearer tokens |
| AI | Google Gemini API |
| Retrieval | LangChain text splitting, Gemini embeddings, FAISS; lexical fallback |
| API docs | OpenAPI / Swagger UI |
| Delivery | Docker Compose, GitHub Actions |

## Application Screenshots

### 1. Login and Authentication
![Login Page](./screenshots/01-login.png)

### 2. Customer Chat Interface
![Chat Interface](./screenshots\02-chat-interface.png)

### 3. AI-Powered Responses
![AI Response](./screenshots/03-ai-response.png)

### 4. Conversation History
![Conversations](./screenshots/04-conversations.png)

### 5. Support Ticket Management
![Tickets](./screenshots/05-tickets.png)

### 6. User Account
![Account](./screenshots/06-account.png)

### 7. Admin Dashboard
![Admin Dashboard](./screenshots/07-admin-dashboard.png)

### 8. API Documentation
![API Documentation](./screenshots/08-api-docs.png)

## Quick start

Requires Python 3.10+ (Python 3.11 recommended).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`: set `JWT_SECRET_KEY` to a long random secret (at least 32 random characters). `GEMINI_API_KEY` is optional. Without it, document lookup and grounded excerpt answers use the local fallback. To create an admin, set both `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` before first launch. Admin registration is intentionally not public.

Run the backend from the project root:

```powershell
$env:PYTHONPATH = "backend"
uvicorn app.main:app --reload --app-dir backend
```

In a second terminal:

```powershell
streamlit run frontend/streamlit_app.py
```

Open [http://localhost:8501](http://localhost:8501). Swagger UI is at [http://localhost:8000/docs](http://localhost:8000/docs); health is at `/health`. The database is stored in `data/support.db`. Place company-owned Markdown documents in `knowledge/`; they are split and indexed at backend startup.

### Docker

Copy `.env.example` to `.env`, set a strong JWT key, then run:

```bash
docker compose up --build
```

The UI is on port 8501 and the API on port 8000. Docker Compose stores SQLite data in a named volume.

## API guide

All `/api` routes except registration and login require `Authorization: Bearer <access_token>`. Swagger supports bearer token entry after login. Customer accounts are created with role `customer`; an admin account is created only from the bootstrap environment values.

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public | Create customer account |
| `POST` | `/api/auth/login` | Public | Get access token |
| `POST` | `/api/chat` | Customer | Ask or continue a conversation |
| `GET` | `/api/conversations` | Customer | List own conversations |
| `GET` | `/api/conversations/{id}` | Owner | Read conversation history |
| `POST` | `/api/tickets` | Customer | Create a ticket |
| `GET` | `/api/tickets` | Customer / admin | List own or all tickets |
| `GET` | `/api/tickets/{ticket_key}` | Owner / admin | Track a ticket |
| `PATCH` | `/api/tickets/{ticket_key}/status` | Admin | Set `open`, `in_progress`, `resolved`, or `closed` |
| `PATCH` | `/api/tickets/{ticket_key}/priority` | Admin | Set `low`, `normal`, `high`, or `urgent` |
| `GET` | `/api/admin/dashboard` | Admin | Customer, ticket, complaint, and AI metrics |
| `GET` | `/health` | Public | Service and retrieval status |

### Sample requests and responses

Create an account:

```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"full_name":"Taylor Customer","email":"taylor@example.com","password":"a-long-password-123"}'
```

Sign in, then send the returned token:

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"taylor@example.com","password":"a-long-password-123"}'

curl -X POST http://localhost:8000/api/chat \
  -H 'Authorization: Bearer YOUR_ACCESS_TOKEN' -H 'Content-Type: application/json' \
  -d '{"message":"What is the return window?"}'
```

Example chat response:

```json
{
  "conversation_id": "f540...",
  "reply": "Unused items ... within 30 days ... [company_faq.md]",
  "sources": ["company_faq.md"],
  "confidence": 0.42,
  "escalated": false,
  "ticket": null
}
```

When the retriever cannot find relevant information, the response includes `escalated: true` and a ticket reference. Continue a conversation by sending its `conversation_id` in the next chat request.

## Database design

```mermaid
erDiagram
  USERS ||--o{ CONVERSATIONS : owns
  USERS ||--o{ TICKETS : submits
  CONVERSATIONS ||--o{ MESSAGES : contains
  CONVERSATIONS o|--o{ TICKETS : context
  USERS { int id PK; string email UK; string full_name; string password_hash; string role }
  CONVERSATIONS { string id PK; int user_id FK; datetime created_at; datetime updated_at }
  MESSAGES { int id PK; string conversation_id FK; string role; text content; float confidence; string sources; text reference_text }
  TICKETS { int id PK; string ticket_key UK; int user_id FK; string conversation_id FK; string status; string priority; text subject; text description }
```

## Development and tests

Install dependencies, then from the project root:

```bash
PYTHONPATH=backend pytest -q backend/tests
```

Tests cover registration, duplicate accounts, login, ownership boundaries, ticket priorities and IDs, automatic low-confidence escalation, conversation persistence, and request validation. CI runs the same suite on pushes and pull requests without a Gemini key.

## Repository layout

```text
backend/app/api/        Auth, chat, ticket, and admin endpoints
backend/app/core/       Configuration and password/JWT security
backend/app/services/   Assistant, knowledge retrieval, and ticket logic
backend/app/database.py SQLite schema and in-place migration
backend/tests/          API and workflow tests
frontend/               Streamlit customer app and admin dashboard
frontend/api_client.py  Authenticated API client and friendly errors
frontend/ui/            Shared theme, source, status, and ticket components
frontend/views/         Auth, chat, conversation, ticket, account, and dashboard screens
knowledge/              Company support source documents
data/                   Local SQLite database (ignored by Git)
screenshots/             Add product screenshots here
.github/workflows/       Automated CI
```

## Demo assets and publishing

This repository includes eight screenshots demonstrating the customer interface, AI-powered responses, ticket management, admin dashboard, and API documentation. See the Application Screenshots section above.
## Security and deployment notes

Set secrets only in environment variables or a secret manager; do not commit `.env`. Configure a long random `JWT_SECRET_KEY`, rotate bootstrap credentials after first launch, and use HTTPS at the deployment edge. SQLite is suitable for a single-instance demo; a multi-instance deployment should move to a managed database. Add rate limiting, account recovery, retention controls, and monitoring before a public launch. Retrieval confidence is a heuristic; review it against real company questions before using it as an operational SLA.

## License

MIT. See [LICENSE](LICENSE).
