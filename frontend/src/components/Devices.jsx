import React from "react";
import { Server } from "lucide-react";
import { badge, clock } from "./shared";
export default function Devices({ devices, online }) {
  return (
    <section>
      <h3>Registered devices</h3>
      {devices.map((x) => (
        <div key={x.id} className="row">
          <Server size={18} />
          <div>
            <b>{x.id}</b>
            <small>{x.site}</small>
          </div>
          <span>{x.latest?.temperature ?? "—"} °C</span>
          <span>{x.latest?.battery ?? "—"} %</span>
          <code>{clock(x.seen)}</code>
          {badge(online(x) ? "Online" : "Offline")}
        </div>
      ))}
    </section>
  );
}
