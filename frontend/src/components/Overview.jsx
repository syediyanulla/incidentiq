import React from "react";
import {
  Radio,
  Activity,
  TriangleAlert,
  SlidersHorizontal,
} from "lucide-react";
import IncidentList from "./IncidentList";
export default function Overview({ d, go, online, inspect, heading }) {
  const up = d.devices.filter(online).length,
    open = d.incidents.filter((i) => i.state !== "Resolved");
  return (
    <>
      <div className="stats">
        {[
          ["Online devices", up + " / " + d.devices.length, Radio],
          ["Events received", d.total.toLocaleString(), Activity],
          ["Active incidents", open.length, TriangleAlert],
          [
            "Rules enabled",
            d.rules.filter((x) => x.enabled).length,
            SlidersHorizontal,
          ],
        ].map(([name, num, I], i) => (
          <button className="stat" key={name} onClick={() => go(i + 1)}>
            <span>
              <I size={17} />
              {name}
            </span>
            <strong>{num}</strong>
          </button>
        ))}
      </div>
      <div className="grid">
        <section>
          {heading("Device temperatures", 1)}
          <div className="chart">
            {d.devices.slice(0, 8).map((x) => {
              let v = x.latest?.temperature;
              return (
                <div key={x.id}>
                  <b>{v ?? "—"}°</b>
                  <div
                    style={{
                      height: Math.min(125, Math.max(2, v || 0) * 1.35),
                      background: !online(x)
                        ? "#bfcac8"
                        : v > 75
                          ? "#e88854"
                          : "#219883",
                    }}
                  />
                  <small>{x.id.replace("UNIT-", "U")}</small>
                </div>
              );
            })}
          </div>
        </section>
        <section>
          {heading("Active incidents", 3)}
          <IncidentList list={open.slice(0, 4)} inspect={inspect} />
        </section>
      </div>
    </>
  );
}
