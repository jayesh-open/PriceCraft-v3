/**
 * api.js — PriceCraft v3 API Client.
 * Namespaced structure: api.auth, api.quotes, api.leads, api.dashboard etc.
 */
const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

let token = localStorage.getItem("pc_token") || null;

export function setToken(t) { token = t; if (t) localStorage.setItem("pc_token", t); else localStorage.removeItem("pc_token"); }
export function getToken() { return token; }
export function getStoredUser() { try { const u = localStorage.getItem("pc_user"); return u ? JSON.parse(u) : null; } catch { return null; } }
export function setStoredUser(u) { if (u) localStorage.setItem("pc_user", JSON.stringify(u)); else localStorage.removeItem("pc_user"); }

async function request(method, path, body = null) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const opts = { method, headers };
  if (body) opts.body = JSON.stringify(body);
  const res = await fetch(`${API_BASE}${path}`, opts);
  if (res.status === 401) { setToken(null); setStoredUser(null); window.location.reload(); throw new Error("Session expired"); }
  if (!res.ok) { const err = await res.json().catch(() => ({ detail: "Request failed" })); throw new Error(err.detail || `HTTP ${res.status}`); }
  return res.json();
}

// ── Auth ──
export const auth = {
  login: (email, password) => request("POST", "/api/auth/login", { email, password }),
  register: (name, email, password, role) => request("POST", "/api/auth/register", { name, email, password, role }),
};

// ── Users ──
export const users = {
  me: () => request("GET", "/api/users/me"),
  list: () => request("GET", "/api/users/"),
  updateRole: (userId, role) => request("PUT", `/api/users/${userId}/role`, { role }),
};

// ── Roles (NEW) ──
export const roles = {
  list: () => request("GET", "/api/roles/"),
  get: (id) => request("GET", `/api/roles/${id}`),
  create: (data) => request("POST", "/api/roles/", data),
  update: (id, data) => request("PUT", `/api/roles/${id}`, data),
  delete: (id) => request("DELETE", `/api/roles/${id}`),
};

// ── Quotes ──
export const quotes = {
  list: () => request("GET", "/api/quotes/"),
  get: (id) => request("GET", `/api/quotes/${id}`),
  create: (data) => request("POST", "/api/quotes/", data),
  update: (id, data) => request("PUT", `/api/quotes/${id}`, data),
  submit: (id) => request("POST", `/api/quotes/${id}/submit`),
  approve: (id, notes = "", component = null) => request("POST", `/api/quotes/${id}/approve`, { notes, component }),
  reject: (id, reason) => request("POST", `/api/quotes/${id}/reject`, { reason }),
  revision: (id, notes = "") => request("POST", `/api/quotes/${id}/revision`, { notes }),
};

// ── Config ──
export const config = {
  getPricing: (product) => request("GET", `/api/config/pricing/${encodeURIComponent(product)}`),
  listPricing: () => request("GET", "/api/config/pricing"),
  updatePricing: (product, data) => request("PUT", `/api/config/pricing/${encodeURIComponent(product)}`, data),
  addLineItem: (product, data) => request("POST", `/api/config/pricing/${encodeURIComponent(product)}/line-items`, data),
  removeLineItem: (product, itemId) => request("DELETE", `/api/config/pricing/${encodeURIComponent(product)}/line-items/${itemId}`),
  getRules: (product) => request("GET", `/api/config/rules/${encodeURIComponent(product)}`),
  listRules: () => request("GET", "/api/config/rules"),
  updateRules: (product, data) => request("PUT", `/api/config/rules/${encodeURIComponent(product)}`, data),
};

// ── Projects ──
export const projects = {
  list: () => request("GET", "/api/projects/"),
  get: (id) => request("GET", `/api/projects/${id}`),
  create: (data) => request("POST", "/api/projects/", data),
  updateMilestone: (pid, mid, data) => request("PUT", `/api/projects/${pid}/milestones/${mid}`, data),
  addTask: (pid, data) => request("POST", `/api/projects/${pid}/tasks`, data),
  updateTask: (pid, tid, data) => request("PUT", `/api/projects/${pid}/tasks/${tid}`, data),
};

// ── Leads (NEW) ──
export const leads = {
  list: () => request("GET", "/api/leads/"),
  get: (id) => request("GET", `/api/leads/${id}`),
  create: (data) => request("POST", "/api/leads/", data),
  update: (id, data) => request("PUT", `/api/leads/${id}`, data),
  convert: (id) => request("POST", `/api/leads/${id}/convert`),
  listIntegrations: () => request("GET", "/api/leads/integrations"),
  updateIntegration: (type, data) => request("PUT", `/api/leads/integrations/${type}`, data),
};

// ── Workflows (NEW) ──
export const workflows = {
  list: () => request("GET", "/api/workflows/"),
  get: (id) => request("GET", `/api/workflows/${id}`),
  create: (data) => request("POST", "/api/workflows/", data),
  update: (id, data) => request("PUT", `/api/workflows/${id}`, data),
  delete: (id) => request("DELETE", `/api/workflows/${id}`),
  trigger: (wfId, quoteId) => request("POST", `/api/workflows/${wfId}/trigger/${quoteId}`),
};

// ── Dashboard (NEW) ──
export const dashboard = {
  getData: () => request("GET", "/api/dashboard/"),
  getBadgeCounts: () => request("GET", "/api/dashboard/badge-counts"),
  getPendingActions: () => request("GET", "/api/dashboard/pending-actions"),
  getConfig: () => request("GET", "/api/dashboard/config"),
  updateConfig: (data) => request("PUT", "/api/dashboard/config", data),
};

// ── Audit ──
export const auditLog = {
  list: (params = {}) => { const qs = new URLSearchParams(params).toString(); return request("GET", `/api/audit-log/${qs ? `?${qs}` : ""}`); },
  actions: () => request("GET", "/api/audit-log/actions"),
  entityTypes: () => request("GET", "/api/audit-log/entity-types"),
};

export const health = () => request("GET", "/api/health");
