# Personal Attendance Tracker

A multi-user personal attendance management system built with **FastAPI** + **MongoDB** (backend) and **Vite** (frontend), styled with a dark neon UI and structured for deployment on **Render**, **Vercel**, and **MongoDB Atlas**.

## Features

- **Multi-User Isolation:** JWT bearer authentication (`POST /auth/login`, `GET /auth/me`) with strict `user_id` scoping on every database query.
- **Admin-Gated Registration:** `POST /auth/register` requires `ADMIN_REGISTER_PASSWORD` so only authorized users can create accounts.
- **Subjects & Calendar View:** Create and delete subjects (with confirmation and cascading cleanup of logs and grace entries). Click any subject to open a monthly attendance calendar and edit or delete individual date logs.
- **Attendance Tracking & Stats:** Track `present`, `absent`, `excused`, and `cancelled` sessions with `excused_policy: "excluded_from_total"`, automatic bunk buffer, and recovery class calculations.
- **Grace Attendance (Duty Leave / HOD Approval):** Submit `pending` grace entries, approve or reject them, view both `official_percentage` (approved grace) and `projected_percentage` (approved + pending) without double-counting, delete `pending`/`rejected` entries directly, and confirm before deleting `approved` entries (`?confirm=true`).

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── models/         # Pydantic schemas (user, subject, attendance, grace, stats)
│   │   ├── routes/         # HTTP routes (health, auth, subjects, attendance, grace)
│   │   ├── services/       # Business logic & user-scoped MongoDB queries
│   │   ├── config.py       # Environment configuration (pydantic-settings)
│   │   ├── database.py     # Async Motor client & startup index creation
│   │   └── main.py         # FastAPI app, CORS middleware, lifespan handlers
│   ├── .env.example
│   ├── render.yaml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api.js          # Backend API client (VITE_API_URL)
│   │   ├── main.js         # Neon UI, calendar, grace & confirmation modals
│   │   └── style.css       # Dark neon responsive styles
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vercel.json
├── .gitignore
├── GEMINI.md
└── README.md
```

## Environment Variables

### Backend (`backend/.env`)

- `MONGODB_URI`: MongoDB Atlas or local MongoDB connection string.
- `MONGODB_DB_NAME`: Database name (default `attendance_tracker`).
- `JWT_SECRET`: Long random secret for signing JWT tokens.
- `JWT_ALGORITHM`: Signing algorithm (default `HS256`).
- `JWT_EXPIRE_MINUTES`: Token lifetime in minutes (default `1440`).
- `ADMIN_REGISTER_PASSWORD`: Secret password required to register new user accounts.
- `CORS_ORIGINS`: Comma-separated allowed frontend origins (e.g. `http://localhost:5173,https://your-app.vercel.app`).

### Frontend (`frontend/.env`)

- `VITE_API_URL`: Backend base URL (e.g. `http://localhost:8000` locally or your Render URL in production).

## Local Development

### 1. Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your MongoDB URI, JWT_SECRET, and ADMIN_REGISTER_PASSWORD
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (Vite)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

## Production Deployment

1. **MongoDB Atlas:** Create a free-tier cluster, create a database user, and allow network access (`0.0.0.0/0` or Render outbound IPs). Copy the connection string into `MONGODB_URI`.
2. **Backend (Render):**
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health Check Path: `/health`
   - Set `MONGODB_URI`, `MONGODB_DB_NAME`, `JWT_SECRET`, `ADMIN_REGISTER_PASSWORD`, and `CORS_ORIGINS` (your Vercel URL).
3. **Frontend (Vercel):**
   - Root Directory: `frontend`
   - Build Command: `npm run build`
   - Output Directory: `dist`
   - Set `VITE_API_URL` to your Render backend URL.
