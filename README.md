# Civic Connect

**A civic issue reporting and resolution platform for citizens and municipal authorities.**

Civic Connect is a Python-based backend project for submitting, organizing, assigning, and tracking public infrastructure complaints. It uses FastAPI and SQLAlchemy and includes models and routes for authentication, complaints, departments, assignments, notifications, duplicate detection, AI-assisted classification, and SLA monitoring.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/license-TBD-lightgrey)](#license)

## Project Status

Civic Connect is currently a backend prototype. The repository contains domain models and API route modules, but it is not yet a complete production-ready application:

- API routers are not registered in `app/main.py`.
- Authentication routes contain placeholder/current-user dependencies.
- AI classification currently returns deterministic mock results.
- PostgreSQL/PostGIS and object-storage configuration are prepared, but full integrations may require additional setup.
- Dependency and test configuration files are not included in the repository.

Contributions should focus on completing these integrations and replacing placeholders with tested implementations.

## Features

### Complaint Management
- Create complaints with title, description, priority, category, address, and geographic coordinates.
- Attach evidence images.
- Track complaint status from submission through resolution or rejection.
- Maintain status history and audit records.

### Roles and Organizations
- Citizens, field workers, department officers, and administrators.
- Municipal department records.
- Worker assignments and assignment status tracking.

### Location and Evidence
- PostGIS geography fields for complaint locations.
- Historical location records with accuracy and source metadata.
- Image metadata, storage keys, image status, and image analysis results.

### Supporting Workflows
- Category and department management.
- In-app notification records.
- Duplicate-candidate models and similarity metadata.
- SLA policies, resolution deadlines, and overdue tracking.
- Mock AI image classification endpoint.

## Architecture

```text
Client
  |
  | HTTP / JSON
  v
FastAPI application
  |
  +-- API routes
  |     +-- authentication
  |     +-- users
  |     +-- complaints
  |     +-- departments and categories
  |     +-- assignments and notifications
  |     +-- AI, duplicates, SLA, and map workflows
  |
  +-- Pydantic schemas
  +-- SQLAlchemy models
  |
  +-- PostgreSQL / PostGIS
  +-- Local or S3-compatible object storage
```

## Repository Structure

```text
Civic-Connect/
├── civic_connect/
│   └── app/
│       ├── api/v1/       # Versioned FastAPI route modules
│       ├── core/         # Application and security configuration
│       ├── db/           # SQLAlchemy engine and session setup
│       ├── models/       # Database models
│       ├── schemas/      # Request and response schemas
│       └── main.py       # FastAPI application entry point
└── README.md
```

## API Overview

| Area | Route prefix | Available routes |
|---|---|---|
| Root | `/` | API information |
| Health | `/health` | Service health and version |
| Authentication | `/api/v1/auth` | Register, login, and current-user placeholders |
| Complaints | `/api/v1/complaints` | Create, list, retrieve, and update complaints |
| Users | `/api/v1/users` | User management |
| Departments | `/api/v1/departments` | Department management |
| Categories | `/api/v1/categories` | Complaint category management |
| Assignments | `/api/v1/assignments` | Complaint assignment workflows |
| Notifications | `/api/v1/notifications` | User notification records |
| Duplicates | `/api/v1/duplicates` | Duplicate detection workflows |
| SLA | `/api/v1/sla` | SLA policies and monitoring |
| AI | `/api/v1/ai` | Mock image classification |

Interactive API documentation is expected at `/docs` when the FastAPI application is running and the route modules are registered.

## Technology Stack

| Layer | Technology |
|---|---|
| API framework | FastAPI |
| Runtime | Python 3.10+ |
| ASGI server | Uvicorn |
| Database | PostgreSQL with PostGIS |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Authentication | JWT and password hashing utilities |
| Storage | Local or S3-compatible configuration |
| GIS | GeoAlchemy 2 and PostGIS geography fields |

## Getting Started

### Prerequisites

- Python 3.10 or newer
- PostgreSQL 14 or newer
- PostGIS
- PostgreSQL development libraries
- `pip` and a Python virtual environment

### 1. Clone the Repository

```bash
git clone https://github.com/harshitha8426-cpu/Civic-Connect.git
cd Civic-Connect
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install the Required Packages

The repository does not currently include a dependency manifest. Install the packages needed to run the backend, for example:

```bash
pip install fastapi uvicorn sqlalchemy psycopg2-binary asyncpg pydantic pydantic-settings python-dotenv python-jose passlib bcrypt python-multipart geoalchemy2
```

Pin versions and add a `requirements.txt`, `pyproject.toml`, or `uv.lock` before relying on this setup outside a local development environment.

### 4. Create the Database

Create a PostgreSQL database and enable PostGIS:

```sql
CREATE DATABASE civicconnect;
\c civicconnect
CREATE EXTENSION IF NOT EXISTS postgis;
```

### 5. Configure Environment Variables

Create a `.env` file in the repository root:

```dotenv
APP_NAME=CivicConnect
DEBUG=false
SECRET_KEY=replace-with-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30

DB_HOST=localhost
DB_PORT=5432
DB_NAME=civicconnect
DB_USER=postgres
DB_PASSWORD=your-database-password

POSTGIS_ENABLED=true
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

STORAGE_TYPE=local
OBJECT_STORAGE_BUCKET=
OBJECT_STORAGE_ENDPOINT=
OBJECT_STORAGE_ACCESS_KEY=
OBJECT_STORAGE_SECRET_KEY=

BACKEND_CORS_ORIGINS=http://localhost:3000
ENABLE_AI_CLASSIFICATION=true
ENABLE_DUPLICATE_DETECTION=true
ENABLE_SLA_MONITORING=true
LOG_LEVEL=INFO
```

Generate a strong JWT secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Never commit `.env` files or real credentials.

### 6. Start the Server

```bash
uvicorn civic_connect.app.main:app --reload
```

Open:

- API root: http://localhost:8000/
- Health check: http://localhost:8000/health
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Complaint Workflow

```text
Submitted
   |
   v
Under Review --> Rejected
   |
   v
Assigned
   |
   v
In Progress
   |
   v
Resolved
```

Status and priority values are defined centrally in the SQLAlchemy models:

- **Statuses:** `submitted`, `under_review`, `assigned`, `in_progress`, `resolved`, `rejected`
- **Priorities:** `low`, `medium`, `high`, `urgent`

## Development Roadmap

- Register and test all versioned API routers.
- Replace placeholder authentication dependencies with real access-control enforcement.
- Add a pinned dependency manifest and local configuration template.
- Add database migrations and database initialization tests.
- Implement local and S3-compatible image storage.
- Integrate an actual computer vision or machine-learning classification model.
- Implement duplicate detection using location, text, and image similarity.
- Add Redis-backed notifications and background SLA monitoring.
- Add role-based authorization and ownership checks.
- Add an interactive map and citizen-facing frontend.
- Add unit, integration, and API tests.
- Add CI, container configuration, and deployment documentation.

## Testing

A test suite is not included in the current repository. New work should include focused tests for authentication, complaint creation, status transitions, assignments, duplicate detection, SLA deadlines, and image validation.

## Security

- Use a strong, randomly generated `SECRET_KEY`.
- Keep database credentials and object-storage keys outside source control.
- Enforce authorization before exposing or modifying complaints and user records.
- Validate file type, size, and content before storing uploads.
- Configure CORS for explicit application origins.
- Add rate limiting and audit logging for public endpoints.

## Contributing

1. Fork the repository.
2. Create a feature branch:

   ```bash
   git checkout -b feature/your-feature-name
   ```

3. Make your changes and add tests.
4. Run formatting and the relevant test suite.
5. Open a pull request describing the problem, implementation, and validation.

## License

No license file is currently included. A license should be added before the project is distributed or reused. Until then, all rights remain with the repository owner.

## Acknowledgements

Civic Connect is intended to make civic issue reporting more accessible while helping municipal teams organize and resolve public concerns efficiently.
