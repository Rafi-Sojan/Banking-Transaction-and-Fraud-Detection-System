# Deployment

The application is split across two hosts:

- **Render** runs the FastAPI backend and builds the C++ fraud rules engine into
  the same Docker image.
- **Vercel** builds and serves the React/Vite frontend as a static single-page
  app.
- **PostgreSQL** remains required for application data. Provision a PostgreSQL
  database separately and keep it in the same region as the Render service when
  using Render's internal database URL.

This is an academic simulation. Use synthetic data only. The deployment does
not process real banking transactions.

## 1. Configure the backend on Render

1. Push this repository to GitHub and create a Render Blueprint from it. Render
   reads the root `render.yaml` and builds the root `Dockerfile`.
2. Provision PostgreSQL. Set the Render service's `DATABASE_URL` to the
   database's internal connection URL when the database is hosted in the same
   Render region. Initialize the schema once from a machine that can reach the
   database:

   ```bash
   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/setup.sql
   ```

   `database/setup.sql` also inserts synthetic reference and demo records. It
   does not create application login credentials; bootstrap an administrator
   before signing in. From the repository root, run:

   ```powershell
   Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
   python scripts\bootstrap_admin.py
   ```

   The script uses the bundled `psql` client when available, prompts securely
   for the external database URL if `DATABASE_URL` is unset, and asks for a
   lowercase username and password. It hashes the password using the same
   standard-library scrypt format as the backend and refuses to create a
   second administrator. Use the new username (not an email address) on the
   sign-in page. Use the rotated database URL and keep both credentials private.
3. After creating the Vercel frontend, set Render's `CORS_ORIGINS` to its exact
   deployed origin, for example `https://your-project.vercel.app`. For multiple
   allowed origins, use a comma-separated list. Do not include a trailing path.
4. Keep the generated `JWT_SECRET` private. `APP_ENV=production`, authentication,
   and rate limiting are enabled by the Blueprint.
5. Confirm `https://<render-service>.onrender.com/health/live` returns
   `{"status":"ok"}`. `/health/ready` also reports PostgreSQL, MongoDB, and the
   C++ engine status; MongoDB is optional supporting storage, while PostgreSQL
   and the C++ engine are required for full application behavior.

The Render service is set to the free plan for a demo starting point. Free web
services can spin down when idle, so the first request can take longer. Render's
free PostgreSQL databases are temporary and expire after 30 days; use a
persistent database plan for a longer-lived demo.

## 2. Configure the frontend on Vercel

1. Import the same GitHub repository into Vercel.
2. Set **Root Directory** to `frontend`. Vercel reads `frontend/vercel.json`,
   runs `npm run build`, and serves `dist` with a fallback for client-side
   routes.
3. Set the frontend environment variable for Production:

   ```text
   VITE_API_BASE_URL=https://<render-service>.onrender.com/api/v1
   ```

   This URL is public client configuration, not a secret. Redeploy after
   changing it.
4. Copy the Vercel production origin into Render's `CORS_ORIGINS` and redeploy
   the backend if needed.

## ML and supporting services

ML remains disabled (`ML_ENABLED=false`). The trained model is intentionally
excluded from Git and Docker build context. To enable ML, provide the approved
model artifact to the deployment image through a separately managed artifact
workflow, set `ML_MODEL_PATH`, then set `ML_ENABLED=true`. Do not commit model
artifacts or raw PaySim data.

MongoDB is an optional event store. Leave `MONGO_URI` unset to use the current
default behavior, or configure it with a managed MongoDB connection string.
PostgreSQL remains the source of truth for balances and transaction state.

## Deployment files

- Root `Dockerfile`: builds the C++ engine and packages the FastAPI application.
- Root `render.yaml`: defines the Render web service and required environment
  variables without storing database credentials in Git.
- `frontend/vercel.json`: configures the Vite output and SPA route fallback.
