# Project Rules & Stack
- **Backend:** Python (FastAPI) + MongoDB (Motor/PyMongo)
- **Frontend:** Responsive dark neon web UI (Vite + HTML/CSS/JS)
- **Hosting:** Render (backend) + Vercel (frontend) + MongoDB Atlas
- **Core Rule:** Multi-user isolation is mandatory. Every database query must filter by the authenticated `user_id`. Never trust `user_id` from request payloads.
- **Security:** Never hardcode secrets; load `MONGODB_URI`, `JWT_SECRET`, `ADMIN_REGISTER_PASSWORD`, and `CORS_ORIGINS` from `.env`.

## Architecture
- `backend/app/main.py`: FastAPI application factory, CORS middleware, lifespan handlers for MongoDB connection startup/shutdown, and router registration (`health`, `auth`, `subjects`, `attendance`, `grace`).
- `backend/app/config.py`: `pydantic-settings` configuration reading `MONGODB_URI`, `MONGODB_DB_NAME`, `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRE_MINUTES`, `ADMIN_REGISTER_PASSWORD`, and `CORS_ORIGINS`.
- `backend/app/database.py`: Async Motor client management (`connect_to_mongo`, `ensure_indexes`, `close_mongo_connection`, `get_database`, `ping_database`).
- `backend/app/routes/`: HTTP route modules (`health.py`, `auth.py`, `subjects.py`, `attendance.py` including `/attendance-logs/{log_id}` delete alias, `grace.py`).
- `backend/app/models/`: Pydantic schemas (`user.py`, `subject.py`, `attendance.py`, `grace.py`, `stats.py`).
- `backend/app/services/`: Business logic and data access layer (`auth_service.py`, `subject_service.py`, `attendance_service.py`, `grace_service.py`, `stats_service.py`).
- `frontend/`: Static Vite app calling the backend via `VITE_API_URL`, featuring sign-in, admin-gated registration modal, subject cards with delete confirmation, monthly subject attendance calendar with day editor/delete, and grace attendance management.

## Domain Rules
- **Admin-Gated Registration:** `POST /auth/register` requires `admin_register_password` matching `ADMIN_REGISTER_PASSWORD` (`403` if invalid/unconfigured).
- **Attendance Policy:** `cancelled` and `excused` sessions are excluded from `counted_sessions` (`counted_sessions = present + absent`), reported as `excused_policy: "excluded_from_total"`.
- **Grace Attendance:** Supports `pending`, `approved`, and `rejected` entries. `official_percentage` reflects `approved` grace without double-counting if the underlying log is later changed from `absent`; `projected_percentage` reflects both `approved` and `pending` grace. Deleting `approved` grace requires `?confirm=true` (`409` otherwise).
- **Cascading Cleanup:** Deleting a subject (`DELETE /subjects/{subject_id}`) removes its `attendance_logs` and `grace_attendance` records for that `user_id`.

## Run Commands
- **Backend dev server:** `cd backend && uvicorn app.main:app --reload --port 8000`
- **Backend production (Render):** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Frontend dev server:** `cd frontend && npm run dev`
- **Frontend build (Vercel):** `cd frontend && npm run build`

## Multi-User Isolation Rules
1. Derive `user_id` exclusively from the verified JWT bearer dependency on the server.
2. Never accept or trust `user_id` (or `owner_id`) from request bodies, query params, or path params.
3. Every MongoDB `find`, `find_one`, `update_one`, `delete_one`, `delete_many`, and `aggregate` on user-owned collections (`subjects`, `attendance_logs`, `grace_attendance`) must include `{"user_id": current_user.id}` in the filter and return `404` when not owned by the caller.
4. Maintain unique index on `users.email` and compound indexes starting with `user_id` on `subjects`, `attendance_logs`, and `grace_attendance`.
