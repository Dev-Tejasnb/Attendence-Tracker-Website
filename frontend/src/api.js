const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");

async function request(path, options = {}, token = null) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const err = new Error(data.detail || `HTTP ${response.status}`);
    err.status = response.status;
    throw err;
  }
  return data;
}

export function checkHealth() {
  return request("/health");
}

export function registerUser(payload) {
  return request("/auth/register", { method: "POST", body: JSON.stringify(payload) });
}

export function loginUser(payload) {
  return request("/auth/login", { method: "POST", body: JSON.stringify(payload) });
}

export function getMe(token) {
  return request("/auth/me", {}, token);
}

export function listSubjects(token) {
  return request("/subjects", {}, token);
}

export function createSubject(token, payload) {
  return request("/subjects", { method: "POST", body: JSON.stringify(payload) }, token);
}

export function deleteSubject(token, subjectId) {
  return request(`/subjects/${subjectId}`, { method: "DELETE" }, token);
}

export function getOverallStats(token) {
  return request("/attendance/stats", {}, token);
}

export function listAttendanceLogs(token) {
  return request("/attendance", {}, token);
}

export function createAttendanceLog(token, payload) {
  return request("/attendance", { method: "POST", body: JSON.stringify(payload) }, token);
}

export function updateAttendanceLog(token, logId, payload) {
  return request(`/attendance/${logId}`, { method: "PATCH", body: JSON.stringify(payload) }, token);
}

export function deleteAttendanceLog(token, logId) {
  return request(`/attendance-logs/${logId}`, { method: "DELETE" }, token);
}

export function listGraceEntries(token) {
  return request("/grace", {}, token);
}

export function createGraceEntry(token, payload) {
  return request("/grace", { method: "POST", body: JSON.stringify(payload) }, token);
}

export function updateGraceEntry(token, graceId, payload) {
  return request(`/grace/${graceId}`, { method: "PATCH", body: JSON.stringify(payload) }, token);
}

export function deleteGraceEntry(token, graceId, confirm = false) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/grace/${graceId}${query}`, { method: "DELETE" }, token);
}

export { API_BASE_URL };
