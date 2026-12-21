import React from "react";
import { ChevronRight } from "lucide-react";
import { badge, clock } from "./shared";
export default function EventList({ list }) {
  return list.map((e) => (
    <details key={e.id}>
      <summary>
        <code>{clock(e.at)}</code>
        <b>{e.device}</b>
        <span>{e.kind}</span>
        <strong>{e.payload.temperature ?? "—"} °C</strong>
        {e.links.length ? badge("Alert") : <ChevronRight size={15} />}
      </summary>
      <article>
        {e.decision || "Queued"}
        <pre>{JSON.stringify(e, null, 2)}</pre>
      </article>
    </details>
  ));
}
