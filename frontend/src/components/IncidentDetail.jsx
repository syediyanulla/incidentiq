import React from "react";
import { badge, clock } from "./shared";
import EventList from "./EventList";
export default function IncidentDetail({ panel, post }) {
  const inc = panel.incident;
  return (
    <>
      <article>
        {badge(inc.state)}
        <h2>{inc.name}</h2>
        {inc.device} · {inc.reason}
        <p>
          Opened {new Date(inc.opened * 1000).toLocaleString()}
          <br />
          Acknowledged {clock(inc.acknowledged)} · Resolved{" "}
          {clock(inc.resolved)}
          <br />
          Notification {inc.delivery} · {inc.retries} retries
        </p>
        {inc.active && (
          <button
            className="primary"
            onClick={() =>
              post(
                "incidents/" +
                  inc.id +
                  "/" +
                  (inc.state === "Open" ? "ack" : "resolve"),
              )
            }
          >
            {inc.state === "Open" ? "Acknowledge" : "Resolve"}
          </button>
        )}
      </article>
      <h3>Matching events</h3>
      {panel.events.length ? (
        <EventList list={panel.events} />
      ) : (
        <article>Silence detected by timer. No incoming event.</article>
      )}
    </>
  );
}
