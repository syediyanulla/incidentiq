import React from "react";

export default function RuleForm({ post }) {
  const [kind, choose] = React.useState("temperature");
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        let v = Object.fromEntries(new FormData(e.target));
        post("rules", { ...v, value: Number(v.value || 0) });
      }}
    >
      Rule name
      <input name="name" required maxLength="64" />
      Condition
      <select name="kind" value={kind} onChange={(e) => choose(e.target.value)}>
        {["temperature", "battery", "offline", "type"].map((k) => (
          <option key={k}>{k}</option>
        ))}
      </select>
      {kind === "type" ? (
        <>
          Event type
          <input name="target" required />
        </>
      ) : (
        <>
          {kind !== "offline" && (
            <select name="op">
              <option>&gt;</option>
              <option>&lt;</option>
            </select>
          )}
          {kind === "offline" ? "Seconds" : "Threshold"}
          <input name="value" type="number" step="any" required />
        </>
      )}
      <button className="primary">Create rule</button>
    </form>
  );
}
