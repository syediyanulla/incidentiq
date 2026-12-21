import React from "react";

export default function Simulator({ sim, post }) {
  return (
    <article>
      UNIT-01 · {sim.paused ? "Disconnected" : "Sending every 2s"}
      <p>
        Disconnect for 20 seconds to trigger the default 12-second silence rule.
        Watch the footer for buffered and replayed events.
      </p>
      {[
        ["heat", "Send 94°C reading"],
        ["disconnect", "Disconnect & replay"],
        ["duplicate", "Send duplicate"],
      ].map(([a, b]) => (
        <button key={a} className="primary" onClick={() => post("demo/" + a)}>
          {b}
        </button>
      ))}
    </article>
  );
}
