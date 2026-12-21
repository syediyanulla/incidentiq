# IncidentIQ

Real-time operations dashboard for a simulated Bengaluru fleet. Eight Python devices generate telemetry. FastAPI stores each accepted event, evaluates operator rules, and streams results to React. A reviewer can trigger a sensor spike, send duplicates or replay an outage without hardware or API keys.

[Architecture diagram and trade-offs](ARCHITECTURE.md) · [GitHub submission](GITHUB.md)

## Start with Docker Compose and PostgreSQL

Extract the project into a fresh folder. Open the directory containing compose.yaml in VS Code. Stop any previous server using port 8000. With Docker Desktop running, use the integrated terminal.

    docker compose up --build

Open the [dashboard](http://127.0.0.1:5173), [API explorer](http://127.0.0.1:8000/docs) and [health check](http://127.0.0.1:8000/health). The dashboard footer and health response identify the active database. PostgreSQL stores all four tables in the fleet volume. Stop with Ctrl+C then run docker compose down. The volume persists unless explicitly removed.

Inspect the actual rows from a second terminal.

    docker compose exec db psql -U postgres -d fleet -c "SELECT device, count(*) FROM events GROUP BY device;"
    docker compose exec db psql -U postgres -d fleet -c "SELECT id, name, state, hits FROM incidents;"

## Run from VS Code without Docker

Use Python 3.12 and Node.js 22. Open two PowerShell terminals in the repository root. Choose one database for this run.

- For SQLite, leave backend/.env absent. The app creates backend/fleet.db. Keep the folder outside OneDrive or other sync services. Stop any old server before opening this copy.
- For an existing PostgreSQL installation, first create an empty database named incidentiq in pgAdmin. Copy backend/.env.example to backend/.env, set the correct credentials and URL-encode special characters in the password. Check that an existing DATABASE_URL environment variable isn't overriding the file. The tables are created automatically. This is a separate database from the Docker volume.

**Terminal 1 — FastAPI**

    cd backend
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe run.py

**Terminal 2 — React**

    cd frontend
    npm.cmd ci
    npm.cmd run dev

Open http://127.0.0.1:5173. Vite proxies /api and /health to port 8000. Keep both terminals running. Stop each with Ctrl+C. Use run.py so the simulator stops and open streams close on shutdown. The simulator starts automatically.

Inspect SQLite from a third terminal at the project root after starting the API.

    python -c "import sqlite3; db=sqlite3.connect('file:backend/fleet.db?mode=ro',uri=True); print(db.execute('SELECT device,count(*) FROM events GROUP BY device').fetchall())"

This release starts with fresh data. It does not import the old fleet.db. Keep the old folder as a backup. To reuse an existing SQLite database from the earlier IncidentIQ prototype, stop both servers, back up the original and use SQLite's backup API to copy it to an absent backend/fleet.db before first launch. Switching engines does not copy records.

## Repository guide

| Location | Responsibility |
| --- | --- |
| frontend/src/components | Overview, device list, event trace, incident list and detail, detection rules, simulator |
| frontend/src/hooks/useFleet.js | SSE subscription and connection status |
| frontend/src/services/api.js | HTTP requests and API error handling |
| backend/main.py | API routes, worker lifecycle and snapshots |
| backend/schemas.py | Pydantic request validation |
| backend/database.py and models.py | Connection, transactions and SQLAlchemy tables |
| backend/engine.py | Event ingestion, rule evaluation, deduplication and silence checks |
| backend/notifications.py and simulator.py | Webhook retries and simulated devices |
| backend/tests | Automated regression tests |
| .github/workflows | Build, test and Compose smoke checks |

## Three-minute evaluation

1. Open Overview. Check the activity timestamps and seeded temperature and fault alerts. Expand an event to see its ID, payload, receive time and decision.
2. In Rules create a temperature rule above 90. Click Simulator and send a 94°C reading twice a few seconds apart. Open Incidents. Each matching rule has its own incident. Check the occurrence count and expand a linked event. Acknowledge, reopen the detail and resolve.
3. Choose Send duplicate. After the next simulator cycle the duplicate counter in the footer increases once.
4. Choose Disconnect & replay. Watch UNIT-01 in Devices. After 12 seconds of silence an incident opens. After about 20 seconds the buffered events replay and connectivity returns. The incident stays open until reviewed.
5. Restart the application with the tab open. The last view stays visible while reconnecting. The next snapshot restores current state. Rules and incidents survive.
6. Optional webhook failure demo. Set WEBHOOK_URL to http://127.0.0.1:9999/unavailable before launch. Trigger a fresh incident and reopen its detail to see retry progress. Clear the variable afterward.

## Tests

    cd backend
    .\.venv\Scripts\python.exe -m pytest -q

Or from the repository root with the Compose stack running

    docker compose exec app python -m pytest -q

Tests use isolated temporary SQLite files. They cover validation, replay conflicts, late arrivals, reconnecting to the database with pending work, repeated matches, lifecycle transitions, timeouts, webhook failure, processing rollback and a 105-event backlog and concurrent writers. They do not benchmark PostgreSQL concurrency.

See [Architecture and deployment](ARCHITECTURE.md) for guarantees and limitations. This local demo has no authentication. Keep it on localhost.
