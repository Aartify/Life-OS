# Deploying LifeOS to Render

This guide deploys **LifeOS** (`Aartify/Life-OS`, branch `main`) directly from GitHub to Render using cloud-managed services only—no Docker, WSL, or local PostgreSQL required.

## Architecture on Render

| Resource | Render Type | Root Directory | Purpose |
| --- | --- | --- | --- |
| `lifeos-db` | Managed PostgreSQL 16 | — | Persistent production database |
| `lifeos-api` | Python Web Service | `backend` | FastAPI API + Alembic migrations |
| `lifeos-web` | Static Site | `frontend` | React + Vite + Tailwind SPA |

---

## Option A: One-Click Blueprint Deploy (`render.yaml`) — Recommended

The repository includes [render.yaml](render.yaml) at the root.

1. Sign in to the [Render Dashboard](https://dashboard.render.com/) and connect your GitHub account (`Aartify/Life-OS`).
2. Click **New + → Blueprint**.
3. Select repository `Aartify/Life-OS` and branch `main`.
4. Render detects `render.yaml` and previews three resources:
   - `lifeos-db` (PostgreSQL 16)
   - `lifeos-api` (Python Web Service)
   - `lifeos-web` (Static Site)
5. Click **Apply** and wait for all three resources to finish provisioning.
6. **Verify the Static Site URL & CORS:**
   - Open `lifeos-web` in Render and copy its exact `https://...onrender.com` URL (Render may append a unique suffix like `https://lifeos-web-xxxx.onrender.com` if `lifeos-web` is already taken).
   - If the URL is anything other than `https://lifeos-web.onrender.com`, open `lifeos-api` → **Environment**, update `CORS_ORIGINS` to that exact `https://...` URL (no trailing slash), and click **Save, rebuild, and deploy**.

---

## Option B: Manual Render Dashboard Setup (Without Blueprint)

### 1. Create Managed PostgreSQL (`lifeos-db`)
1. **New + → PostgreSQL**
2. Name: `lifeos-db`, Database: `lifeos`, User: `lifeos`, PostgreSQL Version: `16`, Plan: Free (or Starter).
3. After creation, copy the **Internal Database URL** (used by `lifeos-api`).

### 2. Create Backend Python Web Service (`lifeos-api`)
1. **New + → Web Service** → Connect `Aartify/Life-OS` (`main`).
2. Configure settings:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/v1/health`
3. Add **Environment Variables** (all required in production):
   - `PYTHON_VERSION` = `3.12.8`
   - `APP_NAME` = `LifeOS`
   - `ENVIRONMENT` = `production`
   - `DEBUG` = `false`
   - `DATABASE_URL` = *(paste the Internal Database URL from `lifeos-db`; `postgresql://` is automatically normalized to `postgresql+psycopg://`)*
   - `JWT_SECRET_KEY` = *(generate a random 32+ char string, or use Render's **Generate** button)*
   - `JWT_ALGORITHM` = `HS256`
   - `ACCESS_TOKEN_EXPIRE_MINUTES` = `10080`
   - `AUTH_COOKIE_NAME` = `lifeos_session`
   - `COOKIE_SECURE` = `true`
   - `COOKIE_SAMESITE` = `none`
   - `CORS_ORIGINS` = `https://<your-frontend-static-site>.onrender.com` *(exact origin, no trailing slash)*
   - `API_V1_PREFIX` = `/api/v1`
   - `LLM_PROVIDER` = `none` *(optional: `gemini`, `openai`, or `anthropic`)*
   - `LLM_API_KEY` = *(optional: only if enabling AI Copilot)*
   - `LLM_MODEL` = *(optional)*

### 3. Create Frontend Static Site (`lifeos-web`)
1. **New + → Static Site** → Connect `Aartify/Life-OS` (`main`).
2. Configure settings:
   - **Root Directory:** `frontend`
   - **Build Command:** `npm ci --include=dev && npm run build`
   - **Publish Directory:** `dist`
3. Add **Environment Variable**:
   - `VITE_API_BASE_URL` = `https://<your-backend-service>.onrender.com/api/v1`
   *(Note: do not set `NODE_ENV=production` as a build env var, or `npm` will skip devDependencies needed by `vite` and `tsc`. `VITE_API_BASE_URL` is baked into the frontend bundle at build time, so redeploy the Static Site if you change it.)*
4. Add **Redirect/Rewrite Rule** (for React Router client-side paths like `/calendar`, `/tasks`, `/settings`):
   - **Source:** `/*`
   - **Destination:** `/index.html`
   - **Action:** `Rewrite`

---

## Post-Deploy Verification Checklist

1. Open `https://<your-backend-service>.onrender.com/api/v1/health`:
   - Confirm it returns `{"status":"ok","service":"LifeOS","environment":"production","database":"connected","schema_initialized":true}`.
2. Open `https://<your-backend-service>.onrender.com/docs` to confirm Swagger UI loads.
3. Open `https://<your-frontend-static-site>.onrender.com/register`:
   - Create an account, refresh `/calendar` and `/tasks` (verifying SPA rewrite + session persistence), and create a task/event.
4. **Browser note on cross-site cookies (`*.onrender.com`):**
   - Because `*.onrender.com` is on the Public Suffix List, `lifeos-web.onrender.com` and `lifeos-api.onrender.com` are cross-site. `COOKIE_SECURE=true` and `COOKIE_SAMESITE=none` handle this on standard desktop browsers, though strict privacy modes (e.g., Safari ITP / Incognito blocking third-party cookies) may block cross-site cookies.
   - **Optional upgrade for Safari/Incognito:** Add a static-site proxy rewrite (`source: /api/*`, `destination: https://<your-actual-backend>.onrender.com/api/*`, placed *above* `/* -> /index.html`) and leave `VITE_API_BASE_URL` blank so browser requests stay same-origin, or attach custom domains on the same root domain (e.g. `app.yourdomain.com` and `api.yourdomain.com` with `COOKIE_SAMESITE=lax`).
