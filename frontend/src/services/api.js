export async function request(path, options) {
  const response = await fetch("/api/" + path, options);
  if (!response.ok) {
    const detail = (await response.json()).detail;
    throw Error(detail?.[0]?.msg || detail || response.statusText);
  }
  return response.json();
}
export function send(path, data) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}
