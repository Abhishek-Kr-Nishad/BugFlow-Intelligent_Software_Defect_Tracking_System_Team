# BugFlow – Intelligent Software Defect Tracking System

BugFlow is a full-stack web application designed to help software development teams report, prioritize, assign, collaborate on, and resolve software defects efficiently.

## Technology Stack

- **Backend:** Python 3.11, FastAPI, Uvicorn, SQLAlchemy 2.x, Alembic, Pydantic Settings, `psycopg[binary]`, `python-jose[cryptography]`, `bcrypt`
- **Database:** PostgreSQL
- **Frontend:** React 19, Vite, React Router DOM
- **Testing & Analytics:** Pytest, HTTPX / FastAPI TestClient

---

## Project Structure

```text
BugFlow/
├── analytics/                # Defect metrics & reporting helpers
├── backend/
│   ├── alembic/              # Database migration environment & revisions
│   ├── app/
│   │   ├── api/              # Auth dependencies and v1 REST endpoints
│   │   ├── core/             # Environment configuration & JWT/bcrypt security
│   │   ├── db/               # SQLAlchemy Base, engine, and session management
│   │   ├── models/           # SQLAlchemy ORM models matching schema.sql
│   │   ├── schemas/          # Pydantic request & response schemas
│   │   └── main.py           # FastAPI entry point
│   ├── tests/                # Backend API integration tests
│   ├── .env.example          # Environment variable template
│   ├── alembic.ini           # Alembic configuration
│   └── requirements.txt
├── frontend/                 # React + Vite frontend application
├── testing/                  # API, analytics, and functional test suites
├── er.png                    # Entity-Relationship diagram
├── schema.sql                # PostgreSQL schema DDL
└── seed.sql                  # Sample seed SQL script
```

---

## Backend Setup & Installation

### 1. Create and activate the Python virtual environment

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the template and set your local PostgreSQL credentials and JWT secret (never commit `.env`):

```powershell
Copy-Item .env.example .env
```

Edit `backend/.env`:

```env
ENVIRONMENT=development
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=bugflow
DB_USER=postgres
DB_PASSWORD=your_postgres_password
SECRET_KEY=replace_with_a_strong_random_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

---

## Database Setup (PostgreSQL + Alembic)

1. Ensure PostgreSQL is running and create the database:
   ```sql
   CREATE DATABASE bugflow;
   ```
2. Apply tables using **Alembic** (from `backend/`):
   ```powershell
   alembic upgrade head
   ```
   *(Alternatively, execute [schema.sql](schema.sql) and optionally [seed.sql](seed.sql) via `psql` or pgAdmin 4).*

---

## Running the Application

### Backend (FastAPI)

```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Available URLs:
- API Root: `http://127.0.0.1:8000/`
- Health Check: `http://127.0.0.1:8000/health`
- Database Health Check: `http://127.0.0.1:8000/health/db`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`

### Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`.

---

## Running Tests

From the repository root:

```powershell
.\backend\venv\Scripts\python.exe -m pytest -v
```

*(Backend API tests use an isolated in-memory SQLite test database via FastAPI dependency overrides, while production/local execution targets PostgreSQL).*
