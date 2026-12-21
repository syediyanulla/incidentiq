import React from "react";
import { Plus } from "lucide-react";
import { badge, clock } from "./shared";
export default function Rules({ rules, show, post }) {
  return (
    <section>
      <h3>
        Detection rules
        <button className="primary" onClick={() => show("rule")}>
          <Plus size={16} />
          New rule
        </button>
      </h3>
      {rules.map((r) => (
        <div className="row" key={r.id}>
          <code>R{r.id}</code>
          <div>
            <b>{r.name}</b>
            <small>
              {r.kind === "type"
                ? "Event type = " + r.target
                : r.kind === "offline"
                  ? "Silent for " + r.value + " seconds"
                  : r.kind + " " + r.op + " " + r.value}
            </small>
          </div>
          {badge(r.enabled ? "Enabled" : "Disabled")}
          <button onClick={() => post("rules/" + r.id + "/toggle")}>
            {r.enabled ? "Disable" : "Enable"}
          </button>
        </div>
      ))}
    </section>
  );
}
