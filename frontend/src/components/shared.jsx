import React from "react";
export const clock = (t) =>
  t ? new Date(t * 1000).toLocaleTimeString("en-GB") : "—";
export const badge = (t) => <span className={"badge " + t}>{t}</span>;
