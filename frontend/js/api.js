// 공통 fetch 래퍼
const API_BASE = "http://localhost:5000";

async function apiPost(path, body) {
  const res = await fetch(API_BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error || res.statusText);
  }
  return res.json();
}

async function apiFetch(path, opts = {}) {
  const method = opts.method || "GET";
  const res = await fetch(API_BASE + path, {
    method,
    headers: opts.body ? { "Content-Type": "application/json" } : {},
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error || res.statusText);
  }
  return res.json();
}

// 하위 호환
const apiGet = (path) => apiFetch(path);
const apiDelete = (path) => apiFetch(path, { method: "DELETE" });
