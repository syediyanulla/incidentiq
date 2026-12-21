import React, { useState, useEffect } from "react";
import {
  Activity,
  TriangleAlert,
  SlidersHorizontal,
  LayoutDashboard,
  Server,
  FlaskConical,
  X,
  ArrowUpRight,
} from "lucide-react";
import { badge, clock } from "./components/shared";
import useFleet from "./hooks/useFleet";
import { send, request } from "./services/api";
import EventList from "./components/EventList";
import IncidentList from "./components/IncidentList";
import Devices from "./components/Devices";
import Rules from "./components/Rules";
import Overview from "./components/Overview";
import RuleForm from "./components/RuleForm";
import Simulator from "./components/Simulator";
import IncidentDetail from "./components/IncidentDetail";
const pages = ["Overview", "Devices", "Event log", "Incidents", "Rules"],
  icons = [LayoutDashboard, Server, Activity, TriangleAlert, SlidersHorizontal];
export default function App() {
  const { data: d, live } = useFleet();
  const [p, go] = useState(0),
    [panel, show] = useState(null),
    [msg, say] = useState("");
  useEffect(() => {
    let t = setTimeout(() => say(""), 3500);
    return () => clearTimeout(t);
  }, [msg]);
  async function post(path, data) {
    try {
      await send(path, data);
      say(path.startsWith("demo") ? "Simulation queued" : "Changes saved");
      show(null);
    } catch (e) {
      say(e.message);
    }
  }
  async function inspect(i) {
    try {
      show(await request("incidents/" + i.id));
    } catch {
      say("Could not load incident");
    }
  }
  if (!d)
    return (
      <main>
        Connecting to IncidentIQ… Check that the API is running on port 8000.
      </main>
    );
  const online = (x) => d.now - x.seen < 12;
  const inc = panel?.incident;
  const heading = (title, index) => (
    <h3>
      {title}
      <button onClick={() => go(index)}>
        View all <ArrowUpRight size={15} />
      </button>
    </h3>
  );
  return (
    <>
      <header>
        <div className="brand">
          <Activity />
          IncidentIQ
        </div>
        <nav>
          {pages.map((name, j) => {
            let Icon = icons[j];
            return (
              <button
                key={name}
                className={j === p ? "selected" : ""}
                onClick={() => go(j)}
              >
                <Icon size={16} />
                {name}
              </button>
            );
          })}
        </nav>
        {badge(live ? "Live" : "Reconnecting")}
      </header>
      <main>
        <div className="top">
          <div>
            <label>OPERATIONS / BENGALURU</label>
            <h1>{p ? pages[p] : "Fleet overview"}</h1>
          </div>
          <button className="primary" onClick={() => show("demo")}>
            <FlaskConical size={17} />
            Simulator
          </button>
        </div>
        {(!live || !d.worker || d.failed > 0) && (
          <article className="warn">
            {!live
              ? "Connection lost · showing last snapshot"
              : !d.worker
                ? "Worker offline"
                : d.failed + " failed events"}
          </article>
        )}
        {p === 0 && <Overview {...{ d, go, online, inspect, heading }} />}
        {(p === 0 || p === 2) && (
          <section>
            {p === 0 ? (
              heading("Live events", 2)
            ) : (
              <h3>Recent events · expand for decision trace</h3>
            )}
            <EventList list={d.events.slice(0, p ? 80 : 6)} />
          </section>
        )}
        {p === 1 && <Devices devices={d.devices} online={online} />}
        {p === 3 && (
          <section>
            <h3>Incident history · active first</h3>
            <IncidentList list={d.incidents} inspect={inspect} />
          </section>
        )}
        {p === 4 && <Rules rules={d.rules} post={post} show={show} />}
        <footer>
          {d.database === "postgresql" ? "PostgreSQL" : "SQLite"} · Worker {d.worker ? "healthy" : "stalled"} · {d.pending} queued ·{" "}
          {d.duplicates} duplicates ignored · {d.sim.buffered} buffered ·{" "}
          {d.sim.replayed} replayed · Updated {clock(d.now)}
        </footer>
      </main>
      {panel && (
        <div className="overlay" onClick={() => show(null)}>
          <section onClick={(e) => e.stopPropagation()}>
            <h3>
              {inc
                ? "Incident #" + inc.id
                : panel === "rule"
                  ? "New rule"
                  : "Device simulator"}
              <button aria-label="Close" onClick={() => show(null)}>
                <X size={18} />
              </button>
            </h3>
            {panel === "demo" && <Simulator sim={d.sim} post={post} />}
            {panel === "rule" && <RuleForm post={post} />}
            {inc && <IncidentDetail panel={panel} post={post} />}
          </section>
        </div>
      )}
      {msg && <aside>{msg}</aside>}
    </>
  );
}
