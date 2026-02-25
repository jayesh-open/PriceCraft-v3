/**
 * PriceCraft v3 — Unified Full-Stack App
 * Merges v2 rich UI (Gantt, TaskBoard, QuoteForm, PricingConfig) with v3 backend APIs
 * + New: Leads, Dashboard, RBAC, Pending Actions, Themes, Enhanced Audit
 */
import { useState, useEffect, useCallback, useMemo, createContext, useContext } from "react";
import {
  Calculator, Shield, Users, Settings, FileText, Check, X, Eye,
  ChevronDown, ChevronRight, Search, Bell, LogOut, Edit3, Trash2,
  Plus, Save, Clock, Filter, Download, AlertTriangle, CheckCircle,
  XCircle, BarChart3, Building2, Lock, Unlock, ArrowRight, Copy,
  RefreshCw, History, ChevronUp, Layers, Target,
  Calendar, Flag, User, UserCheck, Briefcase, DollarSign, Layout,
  ListChecks, Circle, ArrowUpRight, Zap, Sun, Moon, Palette, ExternalLink
} from "lucide-react";
import * as api from "./utils/api";
import { setToken, setStoredUser, getToken, getStoredUser } from "./utils/api";

// ══════════════════ THEMES ══════════════════
const THEMES = {
  dark: { name: "Dark", bg: "#0f1117", sidebar: "#13151d", card: "#1a1d27", cardHover: "#1e2130", border: "#252836", accent: "#00d4aa", accentDim: "rgba(0,212,170,0.12)", accentWarm: "#f59e0b", text: "#e4e5ea", textDim: "#8b8d9a", textMuted: "#555770", surface: "#161822" },
  light: { name: "Light", bg: "#f5f7fa", sidebar: "#ffffff", card: "#ffffff", cardHover: "#f0f2f5", border: "#e2e6ec", accent: "#0d9373", accentDim: "rgba(13,147,115,0.08)", accentWarm: "#d97706", text: "#1a1d27", textDim: "#555770", textMuted: "#8b8d9a", surface: "#f0f2f5" },
  midnight: { name: "Midnight", bg: "#0a0e1a", sidebar: "#0e1225", card: "#131830", cardHover: "#1a2040", border: "#1e2545", accent: "#6366f1", accentDim: "rgba(99,102,241,0.12)", accentWarm: "#f59e0b", text: "#e2e8f0", textDim: "#94a3b8", textMuted: "#475569", surface: "#111633" },
  warm: { name: "Warm", bg: "#1a1412", sidebar: "#1e1815", card: "#252019", cardHover: "#2e2820", border: "#3a3228", accent: "#e8a838", accentDim: "rgba(232,168,56,0.12)", accentWarm: "#ef4444", text: "#f0e6d6", textDim: "#a8957e", textMuted: "#6b5c4a", surface: "#201b16" },
};
const ThemeContext = createContext(null);
export const useTheme = () => useContext(ThemeContext);
function ThemeProvider({ children }) {
  const [themeName, setThemeName] = useState(localStorage.getItem("pc_theme") || "dark");
  const [customBg, setCustomBg] = useState(localStorage.getItem("pc_custom_bg") || "");
  const DS = useMemo(() => {
    const base = THEMES[themeName] || THEMES.dark;
    return customBg ? { ...base, bg: customBg } : base;
  }, [themeName, customBg]);
  const setTheme = (name) => { setThemeName(name); localStorage.setItem("pc_theme", name); setCustomBg(""); localStorage.removeItem("pc_custom_bg"); };
  const setBg = (color) => { setCustomBg(color); localStorage.setItem("pc_custom_bg", color); };
  return <ThemeContext.Provider value={{ DS, themeName, setTheme, customBg, setBg, allThemes: THEMES }}>{children}</ThemeContext.Provider>;
}

// ══════════════════ CONSTANTS ══════════════════
const PRODUCTS = ["Accounts Payable Platform", "Connected Banking Platform", "Connected Banking API", "Payment Gateway", "Treasury Management"];
const ERPS = ["Tally", "Zoho", "ERP Next", "Microsoft Dynamics", "Oracle Netsuite", "SAP", "NA"];
const ERP_TYPES = ["Standard", "Custom", "NA"];
const SETUP_OPTS = ["Yes", "No", "Waived"];
const RL = { admin: "Admin", sales_lead: "Sales Lead", sales_rep: "Sales Rep", engineering: "Engineering", finance: "Finance", viewer: "Viewer", implementation_manager: "Impl Manager" };
const RC = { admin: "#a78bfa", sales_lead: "#00d4aa", sales_rep: "#3b82f6", engineering: "#f59e0b", finance: "#ec4899", viewer: "#6b7280", implementation_manager: "#06b6d4" };
const SL = { draft: "Draft", pending_approval: "Pending Approval", approved: "Approved", rejected: "Rejected", revision_requested: "Revision Requested" };
const SC = { draft: { bg: "rgba(107,114,128,0.15)", text: "#9ca3af", dot: "#6b7280" }, pending_approval: { bg: "rgba(245,158,11,0.15)", text: "#fbbf24", dot: "#f59e0b" }, approved: { bg: "rgba(0,212,170,0.15)", text: "#00d4aa", dot: "#00d4aa" }, rejected: { bg: "rgba(239,68,68,0.15)", text: "#f87171", dot: "#ef4444" }, revision_requested: { bg: "rgba(59,130,246,0.15)", text: "#60a5fa", dot: "#3b82f6" } };
const TSL = { todo: "To Do", in_progress: "In Progress", in_review: "In Review", done: "Done" };
const TSC = { todo: "#6b7280", in_progress: "#3b82f6", in_review: "#f59e0b", done: "#00d4aa" };
const PC = { low: "#6b7280", medium: "#3b82f6", high: "#f59e0b", critical: "#ef4444" };
const LSC = { new: "#4ade80", contacted: "#3b82f6", qualified: "#a78bfa", quote_created: "#00d4aa", won: "#22c55e", lost: "#ef4444" };
const fmt = n => n == null ? "₹0" : "₹" + Number(n).toLocaleString("en-IN");
const fD = iso => { if (!iso) return "—"; try { return new Date(iso).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" }); } catch { return "—"; } };
const fDT = iso => { if (!iso) return "—"; try { return new Date(iso).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }); } catch { return "—"; } };
const daysBtw = (a, b) => Math.max(0, Math.ceil((new Date(b) - new Date(a)) / 864e5));
const today = () => new Date().toISOString().slice(0, 10);

// ══════════════════ AUTH CONTEXT ══════════════════
const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);
function AuthProvider({ children }) {
  const [user, setUser] = useState(getStoredUser());
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    if (getToken()) { api.users.me().then(u => { setUser(u); setStoredUser(u); }).catch(() => { setToken(null); setUser(null); }).finally(() => setLoading(false)); }
    else setLoading(false);
  }, []);
  const login = async (email, password) => { const res = await api.auth.login(email, password); setToken(res.access_token); setStoredUser(res.user); setUser(res.user); return res.user; };
  const register = async (name, email, password, role) => { const res = await api.auth.register(name, email, password, role); setToken(res.access_token); setStoredUser(res.user); setUser(res.user); return res.user; };
  const logout = () => { setToken(null); setStoredUser(null); setUser(null); };
  return <AuthContext.Provider value={{ user, login, register, logout, loading }}>{children}</AuthContext.Provider>;
}

// ══════════════════ DATA CONTEXT ══════════════════
const DataContext = createContext(null);
export const useData = () => useContext(DataContext);
function DataProvider({ children }) {
  const [quotes, setQuotes] = useState([]);
  const [projects, setProjects] = useState([]);
  const [leads, setLeads] = useState([]);
  const [allRoles, setAllRoles] = useState([]);
  const [pricingConfigs, setPricingConfigs] = useState({});
  const [approvalRules, setApprovalRules] = useState({});
  const [allUsers, setAllUsers] = useState([]);
  const [wflows, setWflows] = useState([]);
  const [dash, setDash] = useState(null);
  const [badges, setBadges] = useState({});
  const [pending, setPending] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshAll = useCallback(async () => {
    setLoading(true);
    try {
      const [q, p, l, r, pc, ar, u, w, d, b, pa] = await Promise.allSettled([
        api.quotes.list(), api.projects.list(), api.leads.list(), api.roles.list(),
        api.config.listPricing(), api.config.listRules(), api.users.list(),
        api.workflows.list(), api.dashboard.getData(), api.dashboard.getBadgeCounts(),
        api.dashboard.getPendingActions(),
      ]);
      if (q.status === "fulfilled") setQuotes(q.value);
      if (p.status === "fulfilled") setProjects(p.value);
      if (l.status === "fulfilled") setLeads(l.value);
      if (r.status === "fulfilled") setAllRoles(r.value);
      if (u.status === "fulfilled") setAllUsers(u.value);
      if (w.status === "fulfilled") setWflows(w.value);
      if (d.status === "fulfilled") setDash(d.value);
      if (b.status === "fulfilled") setBadges(b.value);
      if (pa.status === "fulfilled") setPending(pa.value);
      if (pc.status === "fulfilled") { const m = {}; (pc.value || []).forEach(c => m[c.product] = c); setPricingConfigs(m); }
      if (ar.status === "fulfilled") { const m = {}; (ar.value || []).forEach(c => m[c.product] = c); setApprovalRules(m); }
    } catch (e) { console.error(e); }
    setLoading(false);
  }, []);
  useEffect(() => { refreshAll(); }, [refreshAll]);
  const mut = (fn) => async (...args) => { const r = await fn(...args); await refreshAll(); return r; };
  return (
    <DataContext.Provider value={{
      quotes, projects, leads, allRoles, pricingConfigs, approvalRules, allUsers, wflows, dash, badges, pending, loading, refreshAll,
      createQuote: mut(api.quotes.create), updateQuote: mut((id, d) => api.quotes.update(id, d)),
      submitQuote: mut(api.quotes.submit), approveQuote: mut((id, n, c) => api.quotes.approve(id, n, c)),
      rejectQuote: mut((id, r) => api.quotes.reject(id, r)), revisionQuote: mut((id, n) => api.quotes.revision(id, n)),
      updatePricing: mut((p, d) => api.config.updatePricing(p, d)), updateRules: mut((p, d) => api.config.updateRules(p, d)),
      createLead: mut(api.leads.create), updateLead: mut((id, d) => api.leads.update(id, d)), convertLead: mut(api.leads.convert),
      createRole: mut(api.roles.create), updateRole: mut((id, d) => api.roles.update(id, d)), deleteRole: mut(api.roles.delete),
      createProject: mut(api.projects.create),
      updateMilestone: mut((p, m, d) => api.projects.updateMilestone(p, m, d)),
      addTask: mut((p, d) => api.projects.addTask(p, d)),
      updateTask: mut((p, t, d) => api.projects.updateTask(p, t, d)),
      updateUserRole: mut((id, r) => api.users.updateRole(id, r)),
      createWorkflow: mut(api.workflows.create), updateWorkflow: mut((id, d) => api.workflows.update(id, d)),
      getAuditLog: api.auditLog.list,
    }}>{children}</DataContext.Provider>
  );
}

// ══════════════════ UI PRIMITIVES ══════════════════
const StatusBadge = ({ status }) => { const c = SC[status] || SC.draft; return <span style={{ background: c.bg, color: c.text, display: "inline-flex", alignItems: "center", gap: 6, padding: "3px 10px", borderRadius: 99, fontSize: 11, fontWeight: 600 }}><span style={{ width: 6, height: 6, borderRadius: 99, background: c.dot }}></span>{SL[status] || status}</span>; };
const TaskBadge = ({ status }) => <span style={{ background: (TSC[status] || "#666") + "22", color: TSC[status] || "#666", padding: "2px 8px", borderRadius: 99, fontSize: 10, fontWeight: 600 }}>{TSL[status] || status}</span>;
const PrDot = ({ p }) => <span style={{ width: 8, height: 8, borderRadius: 99, background: PC[p] || "#666", display: "inline-block" }}></span>;
const Av = ({ initials, size = 28, color }) => <div style={{ width: size, height: size, borderRadius: 99, background: color || "#334155", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: size * 0.38, fontWeight: 700, flexShrink: 0 }}>{initials}</div>;
function Card({ children, style, ...p }) { const { DS } = useTheme(); return <div style={{ background: DS.card, border: `1px solid ${DS.border}`, borderRadius: 12, ...style }} {...p}>{children}</div>; }
function Inp({ label, ...p }) { const { DS } = useTheme(); return <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>{label && <label style={{ fontSize: 11, fontWeight: 600, color: DS.textDim, letterSpacing: 0.3 }}>{label}</label>}<input style={{ background: DS.surface, border: `1px solid ${DS.border}`, borderRadius: 8, padding: "8px 12px", color: DS.text, fontSize: 13, outline: "none" }} {...p} /></div>; }
function Sel({ label, options, value, onChange, ...p }) { const { DS } = useTheme(); return <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>{label && <label style={{ fontSize: 11, fontWeight: 600, color: DS.textDim, letterSpacing: 0.3 }}>{label}</label>}<select style={{ background: DS.surface, border: `1px solid ${DS.border}`, borderRadius: 8, padding: "8px 12px", color: DS.text, fontSize: 13, outline: "none" }} value={value} onChange={onChange} {...p}>{(options || []).map(o => typeof o === "string" ? <option key={o} value={o}>{o}</option> : <option key={o.value} value={o.value}>{o.label}</option>)}</select></div>; }
function Btn({ children, variant = "primary", small, style: sx, ...p }) {
  const { DS } = useTheme();
  const base = { display: "inline-flex", alignItems: "center", gap: 6, borderRadius: 8, fontWeight: 600, cursor: "pointer", border: "none", transition: "all 0.15s", fontSize: small ? 11 : 13, padding: small ? "5px 12px" : "9px 18px" };
  const vs = { primary: { background: DS.accent, color: "#0f1117" }, secondary: { background: DS.surface, color: DS.text, border: `1px solid ${DS.border}` }, danger: { background: "rgba(239,68,68,0.15)", color: "#f87171" }, success: { background: "rgba(0,212,170,0.15)", color: DS.accent }, ghost: { background: "transparent", color: DS.textDim } };
  return <button style={{ ...base, ...vs[variant], ...sx }} {...p}>{children}</button>;
}
const Badge = ({ count, color }) => count > 0 ? <span style={{ background: color || "#ef4444", color: "#fff", fontSize: 9, fontWeight: 800, borderRadius: 99, padding: "1px 5px", marginLeft: 4, minWidth: 16, textAlign: "center", display: "inline-block" }}>{count}</span> : null;
const msCol = { done: "#00d4aa", in_progress: "#3b82f6", todo: "#555770" };

// ══════════════════ SIDEBAR ══════════════════
function Sidebar({ section, setSection }) {
  const { DS } = useTheme();
  const { user, logout } = useAuth();
  const { badges: b } = useData();
  const r = user?.role;
  const isAdmin = r === "admin";
  const isSalesLead = r === "sales_lead";
  const canApprove = isAdmin || isSalesLead;
  const items = useMemo(() => {
    const g = [];
    g.push({ title: "", items: [
      { id: "dashboard", label: "My Dashboard", icon: BarChart3 },
      { id: "pending", label: "Pending Actions", icon: Zap, badge: b?.pendingActions },
    ]});
    const sales = [];
    if (["sales_rep", "sales_lead", "admin"].includes(r)) { sales.push({ id: "quotes", label: "My Quotes", icon: FileText, badge: b?.quotes }); sales.push({ id: "calculator", label: "New Quote", icon: Calculator }); }
    if (canApprove) sales.push({ id: "approvals", label: "Approvals", icon: Check, badge: b?.approvals });
    sales.push({ id: "leads", label: "Leads", icon: UserCheck, badge: b?.leads });
    if (sales.length) g.push({ title: "Sales", items: sales });
    g.push({ title: "Projects", items: [{ id: "projects", label: "Projects", icon: Layout, badge: b?.projects }, { id: "board", label: "Task Board", icon: ListChecks }] });
    if (isAdmin || r === "finance") g.push({ title: "Finance", items: [{ id: "finance", label: "Overview", icon: DollarSign }] });
    if (isAdmin) g.push({ title: "Admin", items: [
      { id: "config", label: "Configuration", icon: Settings },
      { id: "access-control", label: "Access Control", icon: Lock },
      { id: "audit-log", label: "Audit Log", icon: History },
      { id: "theme", label: "Theme", icon: Palette },
    ]});
    return g;
  }, [r, b]);

  return (
    <div style={{ width: 220, background: DS.sidebar, borderRight: `1px solid ${DS.border}`, display: "flex", flexDirection: "column", height: "100vh", flexShrink: 0 }}>
      <div style={{ padding: "16px 14px", borderBottom: `1px solid ${DS.border}` }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <div style={{ width: 30, height: 30, borderRadius: 8, background: `linear-gradient(135deg,${DS.accent},#3b82f6)`, display: "flex", alignItems: "center", justifyContent: "center" }}><Calculator size={15} color="#fff" /></div>
          <div><div style={{ color: DS.text, fontWeight: 800, fontSize: 12, letterSpacing: 1.5 }}>PRICECRAFT</div><div style={{ fontSize: 8, color: DS.textMuted, letterSpacing: 1 }}>ENTERPRISE v3</div></div>
        </div>
      </div>
      <nav style={{ flex: 1, padding: "6px 6px", overflowY: "auto" }}>
        {items.map((g, gi) => <div key={gi} style={{ marginBottom: 8 }}>
          {g.title && <div style={{ fontSize: 9, color: DS.textMuted, letterSpacing: 1.5, textTransform: "uppercase", fontWeight: 700, padding: "4px 8px", marginBottom: 2 }}>{g.title}</div>}
          {g.items.map(item => (
            <button key={item.id} onClick={() => setSection(item.id)} style={{ width: "100%", display: "flex", alignItems: "center", gap: 8, padding: "7px 8px", borderRadius: 6, border: "none", cursor: "pointer", fontSize: 12, fontWeight: section === item.id ? 600 : 400, background: section === item.id ? DS.accentDim : "transparent", color: section === item.id ? DS.accent : DS.textDim, transition: "all 0.12s", textAlign: "left" }}>
              <item.icon size={14} /><span style={{ flex: 1 }}>{item.label}</span>
              <Badge count={item.badge} color={DS.accent} />
            </button>
          ))}
        </div>)}
      </nav>
      <div style={{ padding: "10px 10px", borderTop: `1px solid ${DS.border}` }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
          <Av initials={user?.avatar || "?"} size={28} color={RC[user?.role]} />
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ fontSize: 11, color: DS.text, fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{user?.name}</div>
            <div style={{ fontSize: 9, color: DS.textMuted }}>{RL[user?.role] || user?.role}</div>
          </div>
        </div>
        <button onClick={logout} style={{ width: "100%", padding: "5px 0", borderRadius: 6, border: `1px solid ${DS.border}`, background: "transparent", color: DS.textDim, cursor: "pointer", fontSize: 10, display: "flex", alignItems: "center", justifyContent: "center", gap: 4 }}><LogOut size={11} /> Logout</button>
      </div>
    </div>
  );
}

// ══════════════════ DASHBOARD PAGE ══════════════════
function DashboardPage() {
  const { DS } = useTheme();
  const { user } = useAuth();
  const { dash, pending, quotes, projects, leads } = useData();
  if (!dash) return <div style={{ color: DS.textDim, padding: 40, textAlign: "center" }}>Loading dashboard...</div>;
  const d = dash;
  const metricCards = [
    ["Total Quotes", d.totalQuotes, DS.accent], ["Approved", d.quoteStats?.approved || 0, "#4ade80"],
    ["Pending", d.quoteStats?.pending_approval || 0, "#f59e0b"], ["Revenue", fmt(d.revenueApproved), DS.accent],
    ["Pipeline", fmt(d.revenuePipeline), "#a78bfa"], ["Projects", d.activeProjects, "#3b82f6"],
    ["Total Leads", d.totalLeads, "#22c55e"], ["New Leads", d.leadStats?.new || 0, "#06b6d4"],
    ["My Tasks", d.myTaskCount, "#ec4899"], ["Overdue", d.overdueCount, "#ef4444"],
    ["Pending Approvals", d.pendingApprovalCount, "#f59e0b"], ["Pending Actions", pending?.total || 0, "#ef4444"],
  ];
  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>Welcome, {user?.name}</h2>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10, marginBottom: 20 }}>
        {metricCards.map(([label, value, color], i) => (
          <Card key={i} style={{ padding: "12px 14px" }}><div style={{ fontSize: 20, fontWeight: 800, color }}>{value}</div><div style={{ fontSize: 10, color: DS.textMuted }}>{label}</div></Card>
        ))}
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        {d.myTasks?.length > 0 && <Card style={{ padding: 16 }}>
          <div style={{ fontSize: 13, fontWeight: 700, color: DS.text, marginBottom: 10 }}>My Tasks</div>
          {d.myTasks.slice(0, 6).map((t, i) => (
            <div key={i} style={{ display: "flex", justifyContent: "space-between", padding: "5px 0", borderBottom: `1px solid ${DS.border}22`, fontSize: 12 }}>
              <span style={{ color: DS.text }}>{t.title}</span>
              <span style={{ color: t.dueDate < today() ? "#ef4444" : DS.textDim, fontSize: 10 }}>{fD(t.dueDate)}</span>
            </div>
          ))}
        </Card>}
        {d.projectSummaries?.length > 0 && <Card style={{ padding: 16 }}>
          <div style={{ fontSize: 13, fontWeight: 700, color: DS.text, marginBottom: 10 }}>Project Progress</div>
          {d.projectSummaries.map((p, i) => (
            <div key={i} style={{ marginBottom: 8 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, marginBottom: 3 }}><span style={{ color: DS.text }}>{p.name}</span><span style={{ color: DS.textDim }}>{p.pct}%</span></div>
              <div style={{ height: 4, background: DS.border, borderRadius: 2 }}><div style={{ height: "100%", width: `${p.pct}%`, background: DS.accent, borderRadius: 2 }} /></div>
            </div>
          ))}
        </Card>}
      </div>
    </div>
  );
}

// ══════════════════ PENDING ACTIONS PAGE ══════════════════
function PendingActionsPage() {
  const { DS } = useTheme();
  const { pending } = useData();
  if (!pending) return <div style={{ color: DS.textDim, padding: 40, textAlign: "center" }}>Loading...</div>;
  const sections = [
    { key: "approvals", label: "Pending Approvals", color: "#f59e0b", icon: Check },
    { key: "tasks", label: "My Tasks", color: "#3b82f6", icon: ListChecks },
    { key: "leads", label: "New Leads", color: "#4ade80", icon: UserCheck },
    { key: "revisions", label: "Revisions", color: "#ec4899", icon: RefreshCw },
  ];
  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>Pending Actions <span style={{ color: DS.accent }}>({pending.total})</span></h2>
      {sections.map(s => {
        const items = pending[s.key] || [];
        if (!items.length) return null;
        return <Card key={s.key} style={{ padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6, color: s.color, fontSize: 13, fontWeight: 700, marginBottom: 8 }}><s.icon size={14} /> {s.label} ({items.length})</div>
          {items.map((item, i) => <div key={i} style={{ padding: "6px 0", borderBottom: `1px solid ${DS.border}22`, fontSize: 12, color: DS.text }}>{item.title} {item.dueDate && <span style={{ color: DS.textDim, fontSize: 10, marginLeft: 8 }}>Due: {fD(item.dueDate)}</span>}</div>)}
        </Card>;
      })}
      {pending.total === 0 && <div style={{ textAlign: "center", padding: 60, color: DS.textMuted }}>No pending actions</div>}
    </div>
  );
}

// ══════════════════ LEADS PAGE ══════════════════
function LeadsPage() {
  const { DS } = useTheme();
  const { leads, convertLead, createLead, updateLead, allUsers } = useData();
  const [showAdd, setShowAdd] = useState(false);
  const [newLead, setNewLead] = useState({ companyName: "", contactName: "", email: "", phone: "", productInterest: PRODUCTS[0], notes: "" });
  const doAdd = async () => { if (!newLead.companyName.trim()) return; await createLead(newLead); setShowAdd(false); setNewLead({ companyName: "", contactName: "", email: "", phone: "", productInterest: PRODUCTS[0], notes: "" }); };
  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text }}>Leads ({leads.length})</h2>
        <Btn onClick={() => setShowAdd(!showAdd)}><Plus size={14} /> Add Lead</Btn>
      </div>
      {showAdd && <Card style={{ padding: 16, marginBottom: 16 }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12 }}>
          <Inp label="Company *" value={newLead.companyName} onChange={e => setNewLead(p => ({ ...p, companyName: e.target.value }))} />
          <Inp label="Contact Name" value={newLead.contactName} onChange={e => setNewLead(p => ({ ...p, contactName: e.target.value }))} />
          <Inp label="Email" value={newLead.email} onChange={e => setNewLead(p => ({ ...p, email: e.target.value }))} />
          <Inp label="Phone" value={newLead.phone} onChange={e => setNewLead(p => ({ ...p, phone: e.target.value }))} />
          <Sel label="Product Interest" options={PRODUCTS} value={newLead.productInterest} onChange={e => setNewLead(p => ({ ...p, productInterest: e.target.value }))} />
          <Inp label="Notes" value={newLead.notes} onChange={e => setNewLead(p => ({ ...p, notes: e.target.value }))} />
        </div>
        <div style={{ display: "flex", gap: 8, marginTop: 12 }}><Btn onClick={doAdd}>Create Lead</Btn><Btn variant="ghost" onClick={() => setShowAdd(false)}>Cancel</Btn></div>
      </Card>}
      {/* Status pipeline */}
      <div style={{ display: "flex", gap: 6, marginBottom: 16, flexWrap: "wrap" }}>
        {["new", "contacted", "qualified", "quote_created", "won", "lost"].map(s => {
          const count = leads.filter(l => l.status === s).length;
          return <span key={s} style={{ padding: "4px 12px", borderRadius: 8, fontSize: 11, fontWeight: 600, background: (LSC[s] || "#666") + "15", color: LSC[s] || "#666", border: `1px solid ${(LSC[s] || "#666")}33` }}>{s.replace(/_/g, " ")} ({count})</span>;
        })}
      </div>
      <Card style={{ overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
          <thead><tr style={{ background: DS.surface, borderBottom: `1px solid ${DS.border}` }}>
            {["Company", "Contact", "Product", "Source", "Status", "Created", ""].map(h => <th key={h} style={{ padding: "8px 10px", textAlign: "left", fontSize: 10, color: DS.textMuted }}>{h}</th>)}
          </tr></thead>
          <tbody>
            {leads.map(l => (
              <tr key={l.id} style={{ borderBottom: `1px solid ${DS.border}22` }}>
                <td style={{ padding: "8px 10px", fontWeight: 600, color: DS.text }}>{l.companyName}</td>
                <td style={{ color: DS.textDim }}>{l.contactName}</td>
                <td style={{ color: DS.textDim }}>{l.productInterest}</td>
                <td style={{ color: DS.textDim }}>{l.source}</td>
                <td><span style={{ color: LSC[l.status], fontWeight: 600 }}>{l.status?.replace(/_/g, " ")}</span></td>
                <td style={{ color: DS.textDim, fontSize: 10 }}>{fD(l.created_at)}</td>
                <td>{!l.quoteId && l.status !== "lost" && <Btn small variant="success" onClick={() => convertLead(l.id)}>→ Quote</Btn>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}

// ══════════════════ QUOTE FORM (from v2) ══════════════════
function QuoteForm({ onSave }) {
  const { DS } = useTheme();
  const { pricingConfigs, approvalRules, allUsers } = useData();
  const [inp, setInp] = useState({ clientName: "", product: PRODUCTS[0], numBanks: 1, erp: "NA", erpIntegrationType: "NA", erpCustomDays: 0, initialSetup: "No", setupDays: 0, monthlyInvoices: 0, numUsers: 0, monthlyTransactions: 0, paymentFrequency: "monthly", assignedEngineering: "" });
  const set = (k, v) => setInp(p => ({ ...p, [k]: v }));
  const save = async (draft) => {
    if (!inp.clientName.trim()) return alert("Client name required");
    await onSave({ ...inp, status: draft ? "draft" : "pending_approval" }, draft);
  };
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text }}>New Quote</h2>
      <Card style={{ padding: 20 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}><Building2 size={15} color={DS.accent} /><span style={{ fontSize: 13, fontWeight: 700, color: DS.text }}>Client Information</span></div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 14 }}>
          <Inp label="Client Name *" value={inp.clientName} onChange={e => set("clientName", e.target.value)} />
          <Sel label="Product" options={PRODUCTS} value={inp.product} onChange={e => set("product", e.target.value)} />
          <Sel label="Payment Frequency" options={["monthly", "quarterly", "annual"]} value={inp.paymentFrequency} onChange={e => set("paymentFrequency", e.target.value)} />
          <Sel label="Assigned Engineering" options={[{ value: "", label: "Select..." }, ...allUsers.filter(u => u.role === "engineering").map(u => ({ value: u.id, label: u.name }))]} value={inp.assignedEngineering} onChange={e => set("assignedEngineering", e.target.value)} />
        </div>
      </Card>
      <Card style={{ padding: 20 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}><Settings size={15} color={DS.accent} /><span style={{ fontSize: 13, fontWeight: 700, color: DS.text }}>Implementation Details</span></div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 14 }}>
          <Inp label="# Banks" type="number" value={inp.numBanks} onChange={e => set("numBanks", +e.target.value)} min={0} />
          <Sel label="ERP System" options={ERPS} value={inp.erp} onChange={e => set("erp", e.target.value)} />
          <Sel label="ERP Type" options={ERP_TYPES} value={inp.erpIntegrationType} onChange={e => set("erpIntegrationType", e.target.value)} />
          {inp.erpIntegrationType === "Custom" && <Inp label="ERP Custom Days" type="number" value={inp.erpCustomDays} onChange={e => set("erpCustomDays", +e.target.value)} />}
          <Sel label="Initial Setup" options={SETUP_OPTS} value={inp.initialSetup} onChange={e => set("initialSetup", e.target.value)} />
          {inp.initialSetup === "Yes" && <Inp label="Setup Days" type="number" value={inp.setupDays} onChange={e => set("setupDays", +e.target.value)} />}
        </div>
      </Card>
      <Card style={{ padding: 20 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}><RefreshCw size={15} color={DS.accent} /><span style={{ fontSize: 13, fontWeight: 700, color: DS.text }}>Recurring Parameters</span></div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 14 }}>
          <Inp label="Monthly Invoices" type="number" value={inp.monthlyInvoices} onChange={e => set("monthlyInvoices", +e.target.value)} />
          <Inp label="# Users" type="number" value={inp.numUsers} onChange={e => set("numUsers", +e.target.value)} />
          <Inp label="Monthly Transactions" type="number" value={inp.monthlyTransactions} onChange={e => set("monthlyTransactions", +e.target.value)} />
        </div>
      </Card>
      <div style={{ display: "flex", gap: 12 }}><Btn variant="secondary" onClick={() => save(true)}><Save size={14} /> Save Draft</Btn><Btn onClick={() => save(false)}><ArrowRight size={14} /> Submit Quote</Btn></div>
    </div>
  );
}

// ══════════════════ QUOTES LIST ══════════════════
function QuotesList({ title, quotesFilter, showCreator }) {
  const { DS } = useTheme();
  const { quotes, submitQuote, approveQuote, rejectQuote } = useData();
  const [srch, setSrch] = useState("");
  const [sf, setSf] = useState("all");
  const filtered = quotesFilter ? quotesFilter(quotes) : quotes;
  const vis = useMemo(() => filtered.filter(q => {
    const ms = q.clientName?.toLowerCase().includes(srch.toLowerCase()) || q.product?.toLowerCase().includes(srch.toLowerCase());
    const mf = sf === "all" || q.status === sf;
    return ms && mf;
  }), [filtered, srch, sf]);
  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text }}>{title} ({vis.length})</h2>
        <div style={{ display: "flex", gap: 8 }}>
          <div style={{ position: "relative" }}><Search size={14} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: DS.textMuted }} /><input value={srch} onChange={e => setSrch(e.target.value)} placeholder="Search..." style={{ paddingLeft: 30, padding: "6px 10px 6px 30px", background: DS.card, border: `1px solid ${DS.border}`, borderRadius: 6, color: DS.text, fontSize: 12, width: 180 }} /></div>
          <select value={sf} onChange={e => setSf(e.target.value)} style={{ background: DS.card, border: `1px solid ${DS.border}`, borderRadius: 6, padding: "6px 10px", color: DS.text, fontSize: 11 }}><option value="all">All</option>{Object.entries(SL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        </div>
      </div>
      {vis.map(q => (
        <Card key={q.id} style={{ padding: 14, marginBottom: 8 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <div style={{ width: 36, height: 36, borderRadius: 8, background: DS.surface, display: "flex", alignItems: "center", justifyContent: "center" }}><Building2 size={16} color={DS.textMuted} /></div>
              <div><div style={{ fontSize: 13, fontWeight: 700, color: DS.text }}>{q.clientName}</div><div style={{ fontSize: 10, color: DS.textDim }}>{q.product} {q.paymentFrequency && q.paymentFrequency !== "monthly" ? `• ${q.paymentFrequency}` : ""} {q.firstYearACV ? `• ACV: ${fmt(q.firstYearACV?.floor)}` : ""}</div></div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <StatusBadge status={q.status} />
              {q.status === "draft" && <Btn small variant="secondary" onClick={() => submitQuote(q.id)}>Submit</Btn>}
              {q.status === "pending_approval" && <><Btn small variant="success" onClick={() => approveQuote(q.id)}>Approve</Btn><Btn small variant="danger" onClick={() => rejectQuote(q.id, "Needs revision")}>Reject</Btn></>}
            </div>
          </div>
        </Card>
      ))}
      {vis.length === 0 && <div style={{ textAlign: "center", padding: 60, color: DS.textMuted }}>No quotes found</div>}
    </div>
  );
}

// ══════════════════ GANTT CHART (from v2) ══════════════════
function GanttChart({ project }) {
  const { DS } = useTheme();
  const sD = new Date(project.startDate), eD = new Date(project.endDate);
  const total = daysBtw(project.startDate, project.endDate);
  if (total <= 0) return null;
  const months = []; let cur = new Date(sD.getFullYear(), sD.getMonth(), 1); while (cur <= eD) { months.push(new Date(cur)); cur.setMonth(cur.getMonth() + 1); }
  const getPos = (ds) => { const off = daysBtw(project.startDate, ds); return Math.max(0, Math.min(100, (off / total) * 100)); };
  const todayPos = getPos(today());
  const { allUsers } = useData();
  return (
    <Card style={{ padding: 20, overflow: "hidden" }}><div style={{ fontSize: 13, fontWeight: 700, color: DS.text, marginBottom: 16 }}>Gantt Chart</div>
      <div style={{ position: "relative", minHeight: 40 + ((project.milestones || []).length * 44) }}>
        <div style={{ display: "flex", borderBottom: `1px solid ${DS.border}`, marginBottom: 8, height: 24 }}>
          {months.map((m, i) => { const ms = Math.max(m.getTime(), sD.getTime()); const me = new Date(m.getFullYear(), m.getMonth() + 1, 0); const mec = Math.min(me.getTime(), eD.getTime()); const left = getPos(new Date(ms).toISOString().slice(0, 10)); const w = ((mec - ms) / 864e5 / total) * 100; return <div key={i} style={{ position: "absolute", left: `${left}%`, width: `${Math.max(w, 0)}%`, fontSize: 9, color: DS.textMuted, fontWeight: 600, padding: "4px 4px", borderLeft: `1px solid ${DS.border}22` }}>{m.toLocaleDateString("en-US", { month: "short", year: "numeric" })}</div>; })}
        </div>
        <div style={{ position: "absolute", left: `${todayPos}%`, top: 28, bottom: 0, width: 2, background: DS.accentWarm, zIndex: 5, opacity: 0.7 }}><div style={{ position: "absolute", top: -2, left: -10, fontSize: 7, color: DS.accentWarm, fontWeight: 700 }}>TODAY</div></div>
        <div style={{ marginTop: 32 }}>
          {(project.milestones || []).map(m => { const left = getPos(m.startDate); const right = getPos(m.endDate); const w = right - left; const a = allUsers.find(u => u.id === m.assignee); return (
            <div key={m.id} style={{ display: "flex", alignItems: "center", marginBottom: 8, height: 28 }}>
              <div style={{ width: 150, flexShrink: 0, fontSize: 10, color: DS.textDim, fontWeight: 600, paddingRight: 8, display: "flex", alignItems: "center", gap: 4, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}><span style={{ width: 7, height: 7, borderRadius: 2, background: msCol[m.status], flexShrink: 0 }}></span>{m.name}</div>
              <div style={{ flex: 1, position: "relative", height: 22 }}>
                <div style={{ position: "absolute", top: 0, left: `${left}%`, width: `${Math.max(w, 1)}%`, height: 22, borderRadius: 5, background: msCol[m.status] + "33", border: `1px solid ${msCol[m.status]}55`, display: "flex", alignItems: "center", paddingLeft: 4 }}><span style={{ fontSize: 8, color: msCol[m.status], fontWeight: 600, whiteSpace: "nowrap" }}>{fD(m.startDate)} → {fD(m.endDate)}</span></div>
                {a && <div style={{ position: "absolute", top: 1, left: `calc(${left + w}% + 4px)` }}><Av initials={a.avatar || "?"} size={18} color={RC[a.role]} /></div>}
              </div>
            </div>
          ); })}
        </div>
      </div>
    </Card>
  );
}

// ══════════════════ PROJECT DETAIL ══════════════════
function ProjectDetail({ project, onBack }) {
  const { DS } = useTheme();
  const { user } = useAuth();
  const { updateMilestone, addTask, updateTask, allUsers } = useData();
  const [tab, setTab] = useState("gantt");
  const [showAdd, setShowAdd] = useState(false);
  const [nt, setNt] = useState({ title: "", milestoneId: project.milestones?.[0]?.id || "", assignee: "", priority: "medium", dueDate: today() });
  const doAdd = async () => { if (!nt.title.trim()) return; await addTask(project.id, nt); setNt({ title: "", milestoneId: project.milestones?.[0]?.id || "", assignee: "", priority: "medium", dueDate: today() }); setShowAdd(false); };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10 }}><button onClick={onBack} style={{ background: "none", border: "none", color: DS.textDim, cursor: "pointer", fontSize: 13 }}>← Back</button><span style={{ fontSize: 18, fontWeight: 800, color: DS.text }}>{project.name}</span><span style={{ fontSize: 11, color: DS.textMuted }}>({project.clientName})</span></div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 10 }}>{[["Timeline", `${fD(project.startDate)} → ${fD(project.endDate)}`], ["Milestones", `${(project.milestones || []).filter(m => m.status === "done").length}/${(project.milestones || []).length}`], ["Tasks", `${(project.tasks || []).filter(t => t.status === "done").length}/${(project.tasks || []).length} done`], ["Status", project.status]].map(([l, v], i) => <Card key={i} style={{ padding: 12 }}><div style={{ fontSize: 9, color: DS.textMuted }}>{l}</div><div style={{ fontSize: 12, fontWeight: 700, color: DS.text, marginTop: 2 }}>{v}</div></Card>)}</div>
      <div style={{ display: "flex", gap: 2, background: DS.surface, borderRadius: 8, padding: 2 }}>{[{ id: "gantt", label: "Gantt Chart" }, { id: "milestones", label: "Milestones" }, { id: "tasks", label: "Tasks" }, { id: "board", label: "Board" }].map(t => <button key={t.id} onClick={() => setTab(t.id)} style={{ padding: "6px 14px", borderRadius: 6, fontSize: 11, fontWeight: 600, border: "none", cursor: "pointer", background: tab === t.id ? DS.card : "transparent", color: tab === t.id ? DS.text : DS.textDim }}>{t.label}</button>)}</div>

      {tab === "gantt" && <GanttChart project={project} />}

      {tab === "milestones" && <Card style={{ padding: 16 }}>{(project.milestones || []).map(m => {
        const a = allUsers.find(u => u.id === m.assignee); const tks = (project.tasks || []).filter(t => t.milestoneId === m.id); const dn = tks.filter(t => t.status === "done").length;
        return <div key={m.id} style={{ padding: 12, background: DS.surface, borderRadius: 8, border: `1px solid ${DS.border}`, marginBottom: 8 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}><div style={{ display: "flex", alignItems: "center", gap: 8 }}><span style={{ width: 8, height: 8, borderRadius: 2, background: msCol[m.status] }}></span><div><div style={{ fontSize: 13, fontWeight: 700, color: DS.text }}>{m.name}</div><div style={{ fontSize: 10, color: DS.textDim }}>{fD(m.startDate)} → {fD(m.endDate)}{a ? ` • ${a.name}` : ""}</div></div></div>
            <select value={m.status} onChange={e => updateMilestone(project.id, m.id, { status: e.target.value })} style={{ background: DS.card, border: `1px solid ${DS.border}`, borderRadius: 6, padding: "4px 8px", color: DS.text, fontSize: 10 }}>{["todo", "in_progress", "done"].map(s => <option key={s} value={s}>{s.replace(/_/g, " ")}</option>)}</select></div>
          <div style={{ marginTop: 6, height: 3, borderRadius: 99, background: DS.border }}><div style={{ height: "100%", borderRadius: 99, background: msCol[m.status], width: `${tks.length ? (dn / tks.length * 100) : 0}%` }}></div></div>
        </div>;
      })}</Card>}

      {tab === "tasks" && <Card style={{ padding: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}><span style={{ fontSize: 13, fontWeight: 700, color: DS.text }}>Tasks</span><Btn small onClick={() => setShowAdd(!showAdd)}><Plus size={12} /> Add</Btn></div>
        {showAdd && <div style={{ padding: 12, background: DS.surface, borderRadius: 8, border: `1px solid ${DS.border}`, marginBottom: 12 }}>
          <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr 1fr", gap: 8, alignItems: "end" }}>
            <Inp label="Title" value={nt.title} onChange={e => setNt(p => ({ ...p, title: e.target.value }))} />
            <Sel label="Milestone" options={(project.milestones || []).map(m => ({ value: m.id, label: m.name }))} value={nt.milestoneId} onChange={e => setNt(p => ({ ...p, milestoneId: e.target.value }))} />
            <Sel label="Assignee" options={[{ value: "", label: "Select..." }, ...allUsers.map(u => ({ value: u.id, label: u.name }))]} value={nt.assignee} onChange={e => setNt(p => ({ ...p, assignee: e.target.value }))} />
            <Sel label="Priority" options={["low", "medium", "high", "critical"]} value={nt.priority} onChange={e => setNt(p => ({ ...p, priority: e.target.value }))} />
          </div>
          <div style={{ display: "flex", gap: 8, marginTop: 8 }}><Btn small onClick={doAdd}>Add</Btn><Btn small variant="ghost" onClick={() => setShowAdd(false)}>Cancel</Btn></div>
        </div>}
        {(project.tasks || []).map(t => {
          const a = allUsers.find(u => u.id === t.assignee); const m = (project.milestones || []).find(x => x.id === t.milestoneId);
          return <div key={t.id} style={{ display: "flex", alignItems: "center", gap: 10, padding: "8px 10px", background: DS.surface, borderRadius: 6, border: `1px solid ${DS.border}`, marginBottom: 4, borderLeft: `3px solid ${PC[t.priority]}` }}>
            <div style={{ flex: 1 }}><div style={{ fontSize: 12, fontWeight: 600, color: DS.text }}>{t.title}</div><div style={{ fontSize: 10, color: DS.textMuted }}>{m?.name} • Due: {fD(t.dueDate)}{a ? ` • ${a.name}` : ""}</div></div>
            <select value={t.status} onChange={e => updateTask(project.id, t.id, { status: e.target.value })} style={{ background: DS.card, border: `1px solid ${DS.border}`, borderRadius: 4, padding: "3px 6px", color: DS.text, fontSize: 10 }}>{Object.entries(TSL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select><TaskBadge status={t.status} />
          </div>;
        })}
      </Card>}

      {tab === "board" && <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 10 }}>
        {Object.entries(TSL).map(([st, label]) => { const tasks = (project.tasks || []).filter(t => t.status === st); return (
          <div key={st} style={{ background: DS.surface, borderRadius: 10, border: `1px solid ${DS.border}`, overflow: "hidden" }}>
            <div style={{ padding: "10px 12px", borderBottom: `2px solid ${TSC[st]}`, display: "flex", alignItems: "center", gap: 6 }}><span style={{ fontSize: 12, fontWeight: 700, color: DS.text }}>{label}</span><span style={{ fontSize: 10, background: TSC[st] + "22", color: TSC[st], padding: "1px 6px", borderRadius: 99, fontWeight: 700 }}>{tasks.length}</span></div>
            <div style={{ padding: 6, display: "flex", flexDirection: "column", gap: 4, minHeight: 100 }}>
              {tasks.map(t => { const a = allUsers.find(u => u.id === t.assignee); return (
                <div key={t.id} style={{ padding: 8, background: DS.card, borderRadius: 6, border: `1px solid ${DS.border}`, borderLeft: `3px solid ${PC[t.priority]}` }}>
                  <div style={{ fontSize: 11, fontWeight: 600, color: DS.text, marginBottom: 3 }}>{t.title}</div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}><span style={{ fontSize: 9, color: DS.textMuted }}>Due: {fD(t.dueDate)}</span>{a && <Av initials={a.avatar || "?"} size={18} color={RC[a.role]} />}</div>
                  <select value={t.status} onChange={e => updateTask(project.id, t.id, { status: e.target.value })} style={{ width: "100%", marginTop: 4, background: DS.surface, border: `1px solid ${DS.border}`, borderRadius: 3, padding: "2px 4px", color: DS.text, fontSize: 9 }}>{Object.entries(TSL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
                </div>); })}
            </div>
          </div>); })}
      </div>}
    </div>
  );
}

// ══════════════════ PROJECTS LIST ══════════════════
function ProjectsPage() {
  const { DS } = useTheme();
  const { user } = useAuth();
  const { projects, allUsers } = useData();
  const [sel, setSel] = useState(null);
  if (sel) { const p = projects.find(x => x.id === sel); if (p) return <ProjectDetail project={p} onBack={() => setSel(null)} />; }
  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>Projects ({projects.length})</h2>
      {projects.map(p => { const dM = (p.milestones || []).filter(m => m.status === "done").length; const pct = (p.milestones || []).length ? (dM / p.milestones.length * 100) : 0; return (
        <Card key={p.id} style={{ padding: 14, cursor: "pointer", marginBottom: 8 }} onClick={() => setSel(p.id)}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}><div><div style={{ fontSize: 13, fontWeight: 700, color: DS.text }}>{p.name}</div><div style={{ fontSize: 10, color: DS.textMuted }}>{p.clientName} • {fD(p.startDate)} → {fD(p.endDate)}</div></div><ChevronRight size={14} color={DS.textMuted} /></div>
          <div style={{ marginTop: 8, display: "flex", alignItems: "center", gap: 10 }}><div style={{ flex: 1, height: 3, borderRadius: 99, background: DS.border }}><div style={{ height: "100%", borderRadius: 99, background: DS.accent, width: `${pct}%` }}></div></div><span style={{ fontSize: 9, color: DS.textMuted }}>{dM}/{(p.milestones || []).length} milestones</span></div>
        </Card>); })}
    </div>
  );
}

// ══════════════════ GLOBAL TASK BOARD ══════════════════
function GlobalBoard() {
  const { DS } = useTheme();
  const { user } = useAuth();
  const { projects, updateTask, allUsers } = useData();
  const all = projects.flatMap(p => (p.tasks || []).map(t => ({ ...t, pid: p.id, pname: p.name })));
  const my = user?.role === "admin" ? all : all.filter(t => t.assignee === user?.id);
  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>My Task Board</h2>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 10 }}>
        {Object.entries(TSL).map(([st, label]) => { const tasks = my.filter(t => t.status === st); return (
          <div key={st} style={{ background: DS.surface, borderRadius: 10, border: `1px solid ${DS.border}`, overflow: "hidden" }}>
            <div style={{ padding: "10px 12px", borderBottom: `2px solid ${TSC[st]}`, display: "flex", alignItems: "center", gap: 6 }}><span style={{ fontSize: 12, fontWeight: 700, color: DS.text }}>{label}</span><span style={{ fontSize: 10, background: TSC[st] + "22", color: TSC[st], padding: "1px 6px", borderRadius: 99, fontWeight: 700 }}>{tasks.length}</span></div>
            <div style={{ padding: 6, display: "flex", flexDirection: "column", gap: 4, minHeight: 100 }}>
              {tasks.map(t => <div key={t.id + t.pid} style={{ padding: 8, background: DS.card, borderRadius: 6, border: `1px solid ${DS.border}`, borderLeft: `3px solid ${PC[t.priority]}` }}>
                <div style={{ fontSize: 11, fontWeight: 600, color: DS.text, marginBottom: 3 }}>{t.title}</div>
                <div style={{ fontSize: 9, color: DS.textMuted, marginBottom: 4 }}>{t.pname} • Due: {fD(t.dueDate)}</div>
                <select value={t.status} onChange={e => updateTask(t.pid, t.id, { status: e.target.value })} style={{ width: "100%", background: DS.surface, border: `1px solid ${DS.border}`, borderRadius: 3, padding: "2px 4px", color: DS.text, fontSize: 9 }}>{Object.entries(TSL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
              </div>)}
            </div>
          </div>); })}
      </div>
    </div>
  );
}

// ══════════════════ FINANCE VIEW ══════════════════
function FinanceView() {
  const { DS } = useTheme();
  const { quotes } = useData();
  const approved = quotes.filter(q => q.status === "approved");
  const pending = quotes.filter(q => q.status === "pending_approval");
  const totalACV = approved.reduce((s, q) => s + (q.firstYearACV?.floor || 0), 0);
  const pipelineACV = pending.reduce((s, q) => s + (q.firstYearACV?.floor || 0), 0);
  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>Finance Overview</h2>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 10, marginBottom: 16 }}>
        {[["Approved ACV", fmt(totalACV), DS.accent], ["Pipeline ACV", fmt(pipelineACV), "#3b82f6"], ["Contracts", approved.length, DS.accent], ["Pending", pending.length, "#f59e0b"]].map(([l, v, c], i) => <Card key={i} style={{ padding: 16 }}><div style={{ fontSize: 10, color: DS.textMuted }}>{l}</div><div style={{ fontSize: 20, fontWeight: 800, color: c, marginTop: 4 }}>{v}</div></Card>)}
      </div>
      <Card style={{ padding: 16 }}>
        <table style={{ width: "100%", fontSize: 12, borderCollapse: "collapse" }}><thead><tr style={{ borderBottom: `1px solid ${DS.border}` }}>{["Client", "Product", "First Year ACV", "Recurring ACV", "Status"].map(h => <th key={h} style={{ textAlign: "left", padding: 8, fontSize: 10, color: DS.textMuted }}>{h}</th>)}</tr></thead>
          <tbody>{quotes.filter(q => ["approved", "pending_approval"].includes(q.status)).map(q => <tr key={q.id} style={{ borderBottom: `1px solid ${DS.border}22` }}><td style={{ padding: 8, fontWeight: 600, color: DS.text }}>{q.clientName}</td><td style={{ color: DS.textDim }}>{q.product}</td><td style={{ fontWeight: 700, color: DS.accent }}>{fmt(q.firstYearACV?.floor)}</td><td style={{ color: "#3b82f6" }}>{fmt(q.recurringACV?.floor)}</td><td><StatusBadge status={q.status} /></td></tr>)}</tbody>
        </table>
      </Card>
    </div>
  );
}

// ══════════════════ CONFIG PAGE (Pricing + Rules + Workflows tabs) ══════════════════
function ConfigPage() {
  const { DS } = useTheme();
  const [tab, setTab] = useState("pricing");
  const { pricingConfigs, approvalRules, updatePricing, updateRules, wflows } = useData();
  const [sp, setSp] = useState(PRODUCTS[0]);
  const [saved, setSaved] = useState(false);

  const pc = pricingConfigs[sp] || {};
  const ar = approvalRules[sp] || {};

  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>Configuration</h2>
      <div style={{ display: "flex", gap: 2, background: DS.surface, borderRadius: 8, padding: 2, marginBottom: 16 }}>{[{ id: "pricing", label: "Pricing Config" }, { id: "rules", label: "Approval Rules" }, { id: "workflows", label: "Workflows" }].map(t => <button key={t.id} onClick={() => setTab(t.id)} style={{ padding: "7px 16px", borderRadius: 6, fontSize: 12, fontWeight: 600, border: "none", cursor: "pointer", background: tab === t.id ? DS.card : "transparent", color: tab === t.id ? DS.text : DS.textDim }}>{t.label}</button>)}</div>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 16 }}>{PRODUCTS.map(p => <button key={p} onClick={() => setSp(p)} style={{ padding: "6px 14px", borderRadius: 6, fontSize: 11, fontWeight: 600, border: `1px solid ${sp === p ? DS.accent : DS.border}`, background: sp === p ? DS.accentDim : DS.card, color: sp === p ? DS.accent : DS.textDim, cursor: "pointer" }}>{p}</button>)}</div>

      {tab === "pricing" && <Card style={{ padding: 20 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: DS.text, marginBottom: 12 }}>Line Items — {sp}</div>
        <table style={{ width: "100%", fontSize: 11, borderCollapse: "collapse" }}>
          <thead><tr style={{ borderBottom: `1px solid ${DS.border}` }}>{["Item", "Category", "Unit", "Floor", "Cap", "Included", "Approver"].map(h => <th key={h} style={{ textAlign: "left", padding: 6, color: DS.textMuted, fontSize: 10 }}>{h}</th>)}</tr></thead>
          <tbody>{(pc.lineItems || []).map(li => <tr key={li.id} style={{ borderBottom: `1px solid ${DS.border}22` }}>
            <td style={{ padding: 6, fontWeight: 600, color: DS.text }}>{li.label}</td>
            <td><span style={{ fontSize: 10, padding: "2px 6px", borderRadius: 4, background: li.category === "one_time" ? "#3b82f622" : "#00d4aa22", color: li.category === "one_time" ? "#3b82f6" : "#00d4aa" }}>{li.category}</span></td>
            <td style={{ color: DS.textDim }}>{li.unitLabel || li.unit}</td>
            <td style={{ color: DS.accent, fontWeight: 600 }}>{fmt(li.floor)}</td>
            <td style={{ color: "#3b82f6", fontWeight: 600 }}>{fmt(li.cap)}</td>
            <td style={{ color: DS.textDim }}>{li.includedInBase || "—"}</td>
            <td style={{ color: DS.textDim }}>{RL[li.approvalRole] || li.approvalRole}</td>
          </tr>)}</tbody>
        </table>
        <div style={{ marginTop: 12, fontSize: 11, color: DS.textMuted }}>Tiers: {(pc.tiers || []).map(t => `${t.label || ""} (≥${t.minInvoices})`).join(", ")}</div>
        <div style={{ fontSize: 11, color: DS.textMuted }}>Payment options: {(pc.paymentOptions || []).join(", ")} | Annual discount: {pc.annualDiscountPct || 0}%</div>
      </Card>}

      {tab === "rules" && <Card style={{ padding: 20 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: DS.text, marginBottom: 12 }}>Approval Rules — {sp}</div>
        <div style={{ fontSize: 12, color: DS.textDim, lineHeight: 2 }}>
          {ar.autoApproveAboveFloor && <div>✓ Auto-approve if ≥ floor ACV</div>}
          {ar.requireApprovalBelowFloor && <div>⚠ Approval required if below floor</div>}
          {ar.maxDiscountPct > 0 && <div>↳ Up to {ar.maxDiscountPct}% below floor auto-approved</div>}
          {ar.checkFirstYearACV && <div>✓ Checks First Year ACV</div>}
          {ar.checkRecurringACV && <div>✓ Checks Recurring ACV</div>}
          <div style={{ marginTop: 8, fontWeight: 700, color: DS.text }}>Component Approvals:</div>
          {Object.entries(ar.componentApprovals || {}).map(([k, v]) => <div key={k} style={{ fontSize: 11 }}>• {k}: approved by <span style={{ color: DS.accent }}>{RL[v.approverRole] || v.approverRole}</span> {v.required ? "(required)" : "(optional)"}</div>)}
          <div style={{ marginTop: 8, fontWeight: 700, color: DS.text }}>Approval Chain:</div>
          <div style={{ display: "flex", gap: 6, marginTop: 4 }}>{(ar.approvalChain || []).map((role, i) => <span key={i} style={{ padding: "4px 10px", borderRadius: 6, background: DS.surface, color: DS.text, fontSize: 11, border: `1px solid ${DS.border}` }}>{RL[role] || role}</span>)}</div>
        </div>
      </Card>}

      {tab === "workflows" && <Card style={{ padding: 20 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: DS.text, marginBottom: 12 }}>Workflow Templates</div>
        {(wflows || []).map(w => <div key={w.id} style={{ padding: 12, background: DS.surface, borderRadius: 8, border: `1px solid ${DS.border}`, marginBottom: 8 }}>
          <div style={{ fontWeight: 700, color: DS.text, marginBottom: 4 }}>{w.name}</div>
          <div style={{ fontSize: 10, color: DS.textDim, marginBottom: 6 }}>Trigger: {w.trigger} {w.isDefault && <span style={{ color: DS.accent }}>• Default</span>}</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 3 }}>{(w.steps || []).map((s, i) => <span key={i} style={{ padding: "2px 8px", borderRadius: 4, fontSize: 9, background: s.action === "create_project" ? DS.accentDim : DS.surface, color: s.action === "create_project" ? DS.accent : DS.textDim, border: `1px solid ${DS.border}` }}>{s.order}. {s.name}</span>)}</div>
        </div>)}
      </Card>}
    </div>
  );
}

// ══════════════════ ACCESS CONTROL PAGE ══════════════════
function AccessControlPage() {
  const { DS } = useTheme();
  const { allRoles, createRole, deleteRole, allUsers, updateUserRole } = useData();
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ name: "", label: "", description: "" });
  const resources = ["quotes", "projects", "pricing_config", "users", "leads", "audit_log", "workflows", "roles"];
  const actions = ["view", "create", "edit", "delete", "approve"];
  const [tab, setTab] = useState("roles");
  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>Access Control</h2>
      <div style={{ display: "flex", gap: 2, background: DS.surface, borderRadius: 8, padding: 2, marginBottom: 16 }}>{[{ id: "roles", label: "Roles & Permissions" }, { id: "users", label: "Users" }].map(t => <button key={t.id} onClick={() => setTab(t.id)} style={{ padding: "7px 16px", borderRadius: 6, fontSize: 12, fontWeight: 600, border: "none", cursor: "pointer", background: tab === t.id ? DS.card : "transparent", color: tab === t.id ? DS.text : DS.textDim }}>{t.label}</button>)}</div>

      {tab === "roles" && <>
        <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 12 }}><Btn small onClick={() => setShowAdd(!showAdd)}><Plus size={12} /> New Role</Btn></div>
        {showAdd && <Card style={{ padding: 16, marginBottom: 12 }}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 2fr", gap: 10 }}>
            <Inp label="Name (snake_case)" value={form.name} onChange={e => setForm(p => ({ ...p, name: e.target.value }))} />
            <Inp label="Label" value={form.label} onChange={e => setForm(p => ({ ...p, label: e.target.value }))} />
            <Inp label="Description" value={form.description} onChange={e => setForm(p => ({ ...p, description: e.target.value }))} />
          </div>
          <div style={{ display: "flex", gap: 8, marginTop: 10 }}><Btn small onClick={() => { createRole(form); setShowAdd(false); setForm({ name: "", label: "", description: "" }); }}>Create</Btn><Btn small variant="ghost" onClick={() => setShowAdd(false)}>Cancel</Btn></div>
        </Card>}
        {allRoles.map(r => (
          <Card key={r.id} style={{ padding: 14, marginBottom: 8 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
              <div><span style={{ fontWeight: 700, color: DS.accent }}>{r.label}</span> <span style={{ color: DS.textDim, fontSize: 10 }}>({r.name})</span>{r.is_system && <span style={{ color: "#f59e0b", fontSize: 9, marginLeft: 6 }}>SYSTEM</span>}</div>
              {!r.is_system && <Btn small variant="danger" onClick={() => deleteRole(r.id)}>Delete</Btn>}
            </div>
            <div style={{ display: "grid", gridTemplateColumns: `80px repeat(${actions.length}, 1fr)`, gap: 1, fontSize: 9, background: DS.surface, borderRadius: 6, padding: 4, marginTop: 4 }}>
              <div style={{ fontWeight: 700, color: DS.textMuted }}>Resource</div>{actions.map(a => <div key={a} style={{ fontWeight: 700, color: DS.textMuted, textAlign: "center" }}>{a}</div>)}
              {resources.map(res => <>{[res, ...actions.map(act => { const val = r.permissions?.[res]?.[act]; const isOn = val === true || val === "all" || val === "own" || val === "assigned"; return isOn; })].map((v, i) => i === 0 ? <div key={res + i} style={{ color: DS.text }}>{v}</div> : <div key={res + i} style={{ textAlign: "center", color: v ? "#4ade80" : DS.muted }}>{v ? "✓" : "—"}</div>)}</>)}
            </div>
          </Card>
        ))}
      </>}

      {tab === "users" && <Card style={{ padding: 16 }}>{allUsers.map(u => (
        <div key={u.id} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "8px 12px", background: DS.surface, borderRadius: 6, border: `1px solid ${DS.border}`, marginBottom: 6 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}><Av initials={u.avatar || "?"} color={RC[u.role]} /><div><div style={{ fontSize: 12, fontWeight: 600, color: DS.text }}>{u.name}</div><div style={{ fontSize: 10, color: DS.textMuted }}>{u.email}</div></div></div>
          <span style={{ fontSize: 10, fontWeight: 700, padding: "3px 10px", borderRadius: 99, background: (RC[u.role] || "#666") + "22", color: RC[u.role] || "#666" }}>{RL[u.role] || u.role}</span>
        </div>
      ))}</Card>}
    </div>
  );
}

// ══════════════════ AUDIT LOG ══════════════════
function AuditLogPage() {
  const { DS } = useTheme();
  const [logs, setLogs] = useState([]);
  const [search, setSearch] = useState("");
  const [expanded, setExpanded] = useState(null);
  useEffect(() => { api.auditLog.list({ limit: 100, search }).then(r => setLogs(r.logs || r || [])).catch(console.error); }, [search]);
  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>Audit Log</h2>
      <div style={{ position: "relative", marginBottom: 16 }}><Search size={14} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: DS.textMuted }} /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search logs..." style={{ paddingLeft: 30, padding: "8px 10px 8px 30px", background: DS.card, border: `1px solid ${DS.border}`, borderRadius: 6, color: DS.text, fontSize: 12, width: 300 }} /></div>
      <Card style={{ overflow: "hidden" }}>
        {logs.map((l, i) => (
          <div key={l.id || i} style={{ borderBottom: `1px solid ${DS.border}22`, padding: "10px 14px", cursor: "pointer" }} onClick={() => setExpanded(expanded === i ? null : i)}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}><div><span style={{ color: DS.accent, fontWeight: 600 }}>{l.action}</span> <span style={{ color: DS.textDim }}>by {l.user_name || l.user_id}</span> <span style={{ fontSize: 9, color: DS.textMuted, background: DS.surface, padding: "1px 6px", borderRadius: 4 }}>{l.entity_type}</span></div><span style={{ color: DS.textDim, fontSize: 9 }}>{fDT(l.timestamp)}</span></div>
            <div style={{ fontSize: 11, color: DS.textDim }}>{l.details}</div>
            {expanded === i && l.changes?.length > 0 && <div style={{ marginTop: 6, padding: 8, background: DS.surface, borderRadius: 6 }}>
              {l.changes.map((c, j) => <div key={j} style={{ fontSize: 11, marginBottom: 3 }}><span style={{ color: DS.text, fontWeight: 600 }}>{c.fieldLabel}:</span> <span style={{ color: "#ef4444" }}>{c.formattedOld || String(c.oldValue ?? "—")}</span> → <span style={{ color: "#4ade80" }}>{c.formattedNew || String(c.newValue ?? "—")}</span></div>)}
            </div>}
          </div>
        ))}
        {logs.length === 0 && <div style={{ padding: 40, textAlign: "center", color: DS.textMuted }}>No entries</div>}
      </Card>
    </div>
  );
}

// ══════════════════ THEME PAGE ══════════════════
function ThemePage() {
  const { DS, themeName, setTheme, customBg, setBg, allThemes } = useTheme();
  const bgPresets = ["#0f1117", "#0a0e1a", "#1a1412", "#0d1b2a", "#1a0a2e", "#0a1a0a", "#1a0a0a", "#f5f7fa", "#faf5f0", "#f0f5fa"];
  return (
    <div>
      <h2 style={{ fontSize: 18, fontWeight: 800, color: DS.text, marginBottom: 16 }}>Theme Settings</h2>
      <Card style={{ padding: 20, marginBottom: 16 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: DS.text, marginBottom: 12 }}>Select Theme</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 10 }}>
          {Object.entries(allThemes).map(([key, t]) => (
            <button key={key} onClick={() => setTheme(key)} style={{ padding: 14, borderRadius: 10, border: `2px solid ${themeName === key ? DS.accent : DS.border}`, background: t.bg, cursor: "pointer", textAlign: "left" }}>
              <div style={{ fontSize: 12, fontWeight: 700, color: t.text, marginBottom: 6 }}>{t.name}</div>
              <div style={{ display: "flex", gap: 3 }}>{[t.accent, t.accentWarm, t.textDim].map((c, i) => <div key={i} style={{ width: 14, height: 14, borderRadius: 3, background: c }} />)}</div>
            </button>
          ))}
        </div>
      </Card>
      <Card style={{ padding: 20 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: DS.text, marginBottom: 12 }}>Custom Background Color</div>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {bgPresets.map(c => <button key={c} onClick={() => setBg(c)} style={{ width: 36, height: 36, borderRadius: 8, background: c, border: `2px solid ${customBg === c ? DS.accent : DS.border}`, cursor: "pointer" }} />)}
          <input type="color" value={customBg || DS.bg} onChange={e => setBg(e.target.value)} style={{ width: 36, height: 36, borderRadius: 8, border: `1px solid ${DS.border}`, cursor: "pointer" }} />
        </div>
      </Card>
    </div>
  );
}

// ══════════════════ LOGIN PAGE ══════════════════
function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [pass, setPass] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const DS = THEMES.dark;
  const demoUsers = [
    { email: "rajesh@company.com", role: "Admin" }, { email: "priya@company.com", role: "Sales Lead" },
    { email: "amit@company.com", role: "Sales Rep" }, { email: "vikram@company.com", role: "Engineering" },
    { email: "arjun@company.com", role: "Finance" }, { email: "deepak@company.com", role: "Impl Manager" },
  ];
  const doLogin = async () => { setError(""); setLoading(true); try { await login(email, pass); } catch (e) { setError(e.message); } finally { setLoading(false); } };
  return (
    <div style={{ minHeight: "100vh", background: DS.bg, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "'DM Sans',system-ui,sans-serif" }}>
      <div style={{ width: "100%", maxWidth: 400 }}>
        <div style={{ textAlign: "center", marginBottom: 24 }}>
          <div style={{ width: 50, height: 50, borderRadius: 14, background: `linear-gradient(135deg,${DS.accent},#3b82f6)`, display: "inline-flex", alignItems: "center", justifyContent: "center", marginBottom: 10 }}><span style={{ fontSize: 22 }}>⬡</span></div>
          <h1 style={{ fontSize: 22, fontWeight: 800, color: "#fff", letterSpacing: 2, margin: "0 0 4px" }}>PRICECRAFT</h1>
          <p style={{ color: DS.textMuted, fontSize: 11 }}>Enterprise Pricing & Workflow v3</p>
        </div>
        <div style={{ background: DS.sidebar, borderRadius: 14, border: `1px solid ${DS.border}`, padding: 24 }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <input placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} style={{ background: DS.surface, border: `1px solid ${DS.border}`, borderRadius: 8, padding: "10px 14px", color: DS.text, fontSize: 13, outline: "none" }} />
            <input placeholder="Password" type="password" value={pass} onChange={e => setPass(e.target.value)} onKeyDown={e => e.key === "Enter" && doLogin()} style={{ background: DS.surface, border: `1px solid ${DS.border}`, borderRadius: 8, padding: "10px 14px", color: DS.text, fontSize: 13, outline: "none" }} />
            {error && <div style={{ color: "#f87171", fontSize: 12 }}>{error}</div>}
            <button onClick={doLogin} disabled={loading} style={{ padding: "11px 0", borderRadius: 8, border: "none", background: DS.accent, color: "#0f1117", fontWeight: 700, fontSize: 14, cursor: "pointer" }}>{loading ? "..." : "Sign In"}</button>
          </div>
          <div style={{ marginTop: 16 }}>
            <div style={{ fontSize: 9, color: DS.textMuted, textAlign: "center", marginBottom: 8, letterSpacing: 1 }}>DEMO ACCOUNTS (password: demo123)</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
              {demoUsers.map(d => <button key={d.email} onClick={() => { setEmail(d.email); setPass("demo123"); }} style={{ padding: "5px 8px", borderRadius: 6, border: `1px solid ${email === d.email ? DS.accent : DS.border}`, background: email === d.email ? "rgba(0,212,170,0.1)" : "transparent", cursor: "pointer", textAlign: "left" }}><div style={{ fontSize: 10, fontWeight: 600, color: email === d.email ? DS.accent : DS.text }}>{d.role}</div><div style={{ fontSize: 8, color: DS.textMuted }}>{d.email}</div></button>)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ══════════════════ MAIN APP SHELL ══════════════════
function AppShell() {
  const { DS } = useTheme();
  const { user } = useAuth();
  const { createQuote, submitQuote, loading } = useData();
  const [section, setSection] = useState("dashboard");

  const saveDraftOrSubmit = async (data, draft) => {
    const q = await createQuote(data);
    if (!draft && q?.id) await submitQuote(q.id);
    setSection("quotes");
  };

  if (loading) return <div style={{ minHeight: "100vh", background: DS.bg, display: "flex", alignItems: "center", justifyContent: "center", color: DS.textDim }}>Loading PriceCraft...</div>;

  const render = () => {
    switch (section) {
      case "dashboard": return <DashboardPage />;
      case "pending": return <PendingActionsPage />;
      case "quotes": return <QuotesList title="My Quotes" quotesFilter={qs => qs.filter(q => q.created_by === user?.id)} />;
      case "calculator": return <QuoteForm onSave={saveDraftOrSubmit} />;
      case "approvals": return <QuotesList title="Pending Approvals" quotesFilter={qs => qs.filter(q => q.status === "pending_approval")} showCreator />;
      case "leads": return <LeadsPage />;
      case "projects": return <ProjectsPage />;
      case "board": return <GlobalBoard />;
      case "finance": return <FinanceView />;
      case "config": return <ConfigPage />;
      case "access-control": return <AccessControlPage />;
      case "audit-log": return <AuditLogPage />;
      case "theme": return <ThemePage />;
      default: return <DashboardPage />;
    }
  };

  return (
    <div style={{ display: "flex", height: "100vh", background: DS.bg, fontFamily: "'DM Sans','Segoe UI',system-ui,sans-serif", color: DS.text }}>
      <Sidebar section={section} setSection={setSection} />
      <main style={{ flex: 1, overflowY: "auto", padding: 24 }}><div style={{ maxWidth: 1100, margin: "0 auto" }}>{render()}</div></main>
    </div>
  );
}

// ══════════════════ ROOT ══════════════════
export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </ThemeProvider>
  );
}

function AppContent() {
  const { user, loading } = useAuth();
  const { DS } = useTheme();
  if (loading) return <div style={{ minHeight: "100vh", background: DS.bg, display: "flex", alignItems: "center", justifyContent: "center", color: DS.textMuted }}>Loading...</div>;
  if (!user) return <LoginPage />;
  return <DataProvider><AppShell /></DataProvider>;
}
