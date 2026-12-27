# Authentication and Vercel deployment

## Existing authentication

The app already has email/password registration and login endpoints at
`/api/v1/auth/register` and `/api/v1/auth/login`. Passwords are hashed with
Argon2id; the API issues a signed, expiring JWT in an HttpOnly cookie. Protected
API routes resolve the cookie or an Authorization bearer token and require an
active user. Registration creates the user's preferences and default life
areas. No default/public account is created.

The deployment issue was that the browser always called a relative
`/api/v1` URL, while the frontend and backend are separate Vercel projects.
Additionally, the default CORS origins and cookie settings were development
settings. The frontend now reads `VITE_API_BASE_URL`, and production backend
settings reject insecure or ephemeral database/auth configuration.

## Environment variables

Configure these separately in the Vercel backend project, for Production (and
Preview if needed):

| Variable | Required production value |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `DEBUG` | `false` |
| `DATABASE_URL` | Persistent hosted PostgreSQL URL; `postgres://` and `postgresql://` are normalized to the installed psycopg driver |
| `JWT_SECRET_KEY` | Unique random value, at least 32 characters; generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `CORS_ORIGINS` | Exact HTTPS frontend origin(s), comma-separated, e.g. `https://lifeos.example.com` |
| `COOKIE_SECURE` | `true` |
| `COOKIE_SAMESITE` | `none` for separately hosted frontend/API sites; `lax` is suitable when both hosts share the same site |

Optional backend variables include `ACCESS_TOKEN_EXPIRE_MINUTES` (default:
10080), `AUTH_COOKIE_NAME` (default: `lifeos_session`), and `API_V1_PREFIX`
(default: `/api/v1`). Do not put database credentials or JWT secrets in any
`VITE_*` variable.

Configure this variable in the Vercel frontend project:

| Variable | Value |
| --- | --- |
| `VITE_API_BASE_URL` | Deployed backend origin plus `/api/v1`, e.g. `https://lifeos-api.example.com/api/v1` |

This is a public API URL, not a secret. The frontend defaults to `/api/v1` when
the variable is blank, which keeps the existing Vite development proxy
working.

For reliable cookie sessions, use HTTPS and preferably custom domains on the
same site (for example `lifeos.example.com` and `lifeos-api.example.com`).
Cross-site cookies can be blocked by browser third-party-cookie restrictions
even when `SameSite=None; Secure` is set. Keep `CORS_ORIGINS` restricted to
the exact frontend origins that should be able to make credentialed requests.

## Database setup and migrations

Use a managed PostgreSQL database with persistence enabled. Do not use SQLite
or Vercel's temporary filesystem for production user data. Keep the database
URL only in backend environment variables or a secure local shell.

From the repository root in PowerShell, install the backend requirements if
needed, set `DATABASE_URL` in the current shell, and apply the existing
migrations:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require"
alembic current
alembic upgrade head
```

`alembic upgrade head` preserves existing rows and only applies unapplied
migrations. Run it against the production database before switching live
traffic. The app does not create schema or accounts on startup.

## Deploy to Vercel

1. Create a Vercel project for the backend from this repository and set its
   **Root Directory** to `backend`. The Vercel Python entrypoint and rewrite
   are included there (`api/index.py` and `vercel.json`).
2. Add all required backend variables above to that project's Production
   environment. Set `CORS_ORIGINS` to the exact deployed frontend origin.
3. Deploy the backend and open `https://<backend-domain>/api/v1/health`. It
   should report `"status": "ok"` and `"database": "connected"`.
4. Create a second Vercel project for the frontend with **Root Directory**
   `frontend` and the Vite framework preset. Set
   `VITE_API_BASE_URL=https://<backend-domain>/api/v1` in the Production
   environment. Add the frontend's production origin to the backend's
   `CORS_ORIGINS`, then redeploy the backend if you changed it.
5. Deploy the frontend. Vite embeds `VITE_API_BASE_URL` at build time, so
   changing it requires a new frontend deployment.
6. Visit `/register`, create an account with your full name, email, and a
   password of at least eight characters, and confirm the app opens your
   authenticated dashboard. Sign out and verify login with the same email and
   password. The first account is created through public registration; there
   are no preset credentials.

Vercel Preview deployments need their exact origins added to backend
`CORS_ORIGINS` if they must communicate with the API. Avoid `*` when using
credentialed cookies.

## Auth/API smoke checks

- Register: `POST /api/v1/auth/register` with JSON `full_name`, `email`, and
  `password` (optionally `timezone`). Expect `201`, a user response without a
  password hash, and an HttpOnly session cookie.
- Valid login: `POST /api/v1/auth/login` with `email` and `password`; expect
  `200` and a session cookie.
- Invalid login: same endpoint with a wrong password; expect `401`.
- Duplicate registration: submit the same normalized email again; expect
  `409`.
- Protected route: `GET /api/v1/users/me` without a session returns `401`;
  after registration/login it returns the current user.
- Logout: `POST /api/v1/auth/logout`; expect `204`, then a protected request
  returns `401`.

Run the automated backend checks with `python -m pytest` from `backend`, and
the frontend checks with `npm.cmd test` and `npm.cmd run build` from
`frontend`.
