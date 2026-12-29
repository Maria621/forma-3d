export async function request(path, method = "GET", body) {
  const response = await fetch("/api/" + path, {
    method,
    cache: "no-store",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (response.status === 204) return;
  if (response.status >= 500) throw Error("Servidor indisponível. Tente novamente.");
  const data = await response.json();
  if (!response.ok) {
    throw Error(typeof data.detail === "string" ? data.detail : "Confira os campos preenchidos.");
  }
  return data;
}
