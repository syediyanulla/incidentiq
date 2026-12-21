# Architecture and deployment

## Data flow

```mermaid
flowchart TD
  S["Python simulator with per-device buffers"] -->|HTTP POST| A["FastAPI"]
  A -->|commit before reply| D[("PostgreSQL")]
  D -->|pending events| W["Rule worker and silence timer"]
  W -->|decisions and incidents| D
  D --> N["Delivery worker"]
  N -->|optional POST| H["Operator webhook"]
  D -->|snapshot| A
  A -->|SSE| U["React console"]
  U -->|rules and lifecycle commands| A
```

The simulator, evaluator and delivery worker run on separate threads inside one API process. The simulator uses the public HTTP contract even when embedded. SIMULATE=0 disables it. A single shared operator team owns the fleet. New incidents appear in the live console. A configured webhook also receives a JSON snapshot of each new incident.

## Protocol

POST /api/events with application/json. Example body (replace at with current Unix seconds for a live reading)

```json
{"id":"sample-100","device":"UNIT-09","at":1797590000,"kind":"reading","payload":{"site":"Hebbal","temperature":81.5,"battery":73}}
```

Devices register on first accepted event. Device IDs identify a single source and site. Event IDs must be globally unique and stable across retries. Success returns HTTP 200 with status accepted or duplicate. A conflicting ID returns 409. Invalid fields return 422. Use /docs for bounds and types. Retry transient failures with the same ID. HTTP simplifies debugging and replay. MQTT would be attractive for constrained devices with long-lived connections.

## Consistency and recovery

- Commit the event and last contact together before acknowledging. Last contact uses server receipt time for unique events. A duplicate cannot keep a silent device alive. The dashboard uses a fixed 12-second connectivity indicator independent of configurable alert timers.
- Process up to 100 pending rows per cycle in receipt order. A transaction saves device state, incident links and decisions together. Each event uses a savepoint. A failed event retries on subsequent cycles and is marked failed after three processing errors. A process loss leaves uncommitted work eligible for retry. Database outages block acceptance. PostgreSQL is both history and queue, avoiding a second durable service and dual writes.
- Keep older device timestamps for audit only. They cannot overwrite newer readings or create retrospective alerts. Equal timestamps are evaluated in processing order. FIFO replay evaluates buffered readings that advance the device clock. Rules apply at processing time. Device clocks must be reasonably synchronized. A future skew above five seconds is rejected.
- A unique nullable active key groups each device and rule. Repeated matches update the count and last reason. Row locks serialize lifecycle changes in PostgreSQL. Resolution clears the key so a later match can open a new incident. Silence checks use the last alert update to suppress repeats during one outage. Acknowledgement and resolution are manual. Disabling a rule stops future evaluation and preserves history.
- The delivery worker scans committed incidents separately. Failures back off for 2, 4, 8 and 16 seconds before the fifth failure marks delivery failed. A crash after external acceptance can repeat a POST. The receiver should deduplicate by Idempotency-Key. No per-user routing in the prototype.
- SSE delivers a fresh snapshot every second. Commands use ordinary HTTP. WebSockets would add bidirectional session handling without a current requirement. Reconnection resynchronizes the latest 80 events, all active incidents and 100 recent resolutions. Detail shows up to 50 linked events at opening time. Reopen to refresh. This is a bounded view, not a complete playback of missed events.
- Simulator buffers are in memory and lost if the simulator itself exits. Duplicate and replay counters are process-local. Sustained overload can exhaust disk or buffer memory. The single worker avoids conflicting device ordering. Do not scale this build by increasing Uvicorn workers.

## Operations and production changes

Check /health for database access and worker progress. Inspect footer backlog and failures, incident delivery status and event decision traces. Server logs identify incident, rule and device or failed event IDs. For failed processing, correct the cause and review failed rows before controlled requeue. There is no automatic redrive after exhaustion.

For a client deployment, disable simulation and remove demo routes. Require device credentials, tenant isolation, operator SSO and role checks. Terminate TLS at an ingress with SSE buffering disabled. Use managed PostgreSQL with private networking, rotating secrets, migrations, tested restores and point-in-time recovery. Replace local demo credentials. Build and scan immutable images in CI, run integration tests against PostgreSQL and roll out with readiness checks.

Measure ingest latency, oldest pending age, worker heartbeat, dead letters, webhook failures, SSE reconnects and storage growth. Page on stalled processing or sustained backlog. Partition historical data and enforce retention. Replace repeated full counts and JSON link scans with indexed aggregates and a join table. At larger scale split workers from API replicas, partition by device to preserve ordering, coordinate silence checks and fan out changes via a broker. Load test before selecting capacity or retry limits.

## Process and storage boundaries

The frontend runs independently on port 5173. Vite in development or Nginx in Compose forwards same-origin API requests and the unbuffered event stream to FastAPI on port 8000. Database credentials stay server-side. Devices, rules, events and incidents share a single SQLAlchemy database. Event links store incident IDs as JSON. Notification state lives on the incident.

PostgreSQL is the Compose default. The SQLite development profile enables WAL and begins write transactions with BEGIN IMMEDIATE so concurrent writers wait before reading state. A transient database operational error rolls back the batch for retry. Webhook calls run outside the write transaction. SQLite can still experience contention under prolonged external locks. Run a single app instance and keep its writable database on a local disk.

The run.py signal handler signals all threads and ends SSE generators before Uvicorn waits for connections. The React hook retains the last snapshot, closes failed streams and retries after 1, 2, 4 and then 5 seconds until fresh data arrives. A 10-second watchdog also restarts stalled connections. The Live badge requires a fresh snapshot.
