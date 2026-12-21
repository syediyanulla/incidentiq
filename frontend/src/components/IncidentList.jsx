import React from "react";
import { ChevronRight, TriangleAlert } from "lucide-react";
import { badge, clock } from "./shared";
export default function IncidentList({ list, inspect }) {
  return list.length ? (
    list.map((i) => (
      <button key={i.id} className="row" onClick={() => inspect(i)}>
        <TriangleAlert
          color={i.state === "Resolved" ? "#458873" : "#d06139"}
          size={18}
        />
        <div>
          <b>{i.name}</b>
          <small>
            {i.device} · {i.hits} match{i.hits !== 1 ? "es" : ""} ·{" "}
            {clock(i.updated)}
          </small>
        </div>
        {badge(i.state)}
        <ChevronRight size={16} />
      </button>
    ))
  ) : (
    <article>No active incidents</article>
  );
}
