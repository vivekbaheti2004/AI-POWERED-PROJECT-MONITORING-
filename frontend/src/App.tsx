import { FormEvent, ReactNode, useCallback, useEffect, useState } from "react";
import axios from "axios";
import { Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Bot,
  BriefcaseBusiness,
  CircleGauge,
  ClipboardList,
  Download,
  FileBarChart,
  Landmark,
  LayoutDashboard,
  LogOut,
  Settings,
  SlidersHorizontal,
  Users,
  WalletCards,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, Project } from "./services/api";

const nav = [
  ["dashboard", "Dashboard", LayoutDashboard],
  ["projects", "Project Management", BriefcaseBusiness],
  ["financial", "Financial Analytics", WalletCards],
  ["risk", "Risk Intelligence", CircleGauge],
  ["cost", "Cost Prediction", Landmark],
  ["delay", "Delay Prediction", ClipboardList],
  ["alerts", "Early Warning Centre", AlertTriangle],
  ["simulator", "What-If Simulator", SlidersHorizontal],
  ["assistant", "AI Assistant", Bot],
  ["quality", "Data Quality", FileBarChart],
  ["reports", "Reports", Download],
  ["users", "User Management", Users],
  ["settings", "Settings", Settings],
] as const;

function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("admin@paimana.ai");
  const [password, setPassword] = useState("Admin@123");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const response = await api.post("/auth/login", { email, password });
      localStorage.setItem("paimana_token", response.data.access_token);
      localStorage.setItem("paimana_role", response.data.role);
      navigate("/dashboard");
    } catch (err: unknown) {
      if (axios.isAxiosError(err) && !err.response) {
        setError("Cannot reach the backend. Start the API at http://localhost:8000 and try again.");
      } else if (axios.isAxiosError(err) && err.response?.status === 401) {
        setError("Email or password is incorrect. Check the spelling and capitalization.");
      } else {
        setError("Sign-in failed. Please try again or check the API response.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="brand-mark">P</div>
        <p className="eyebrow">Infrastructure Intelligence</p>
        <h1>PAIMANA-AI</h1>
        <p className="muted">Sign in to the project monitoring workspace</p>
        <form onSubmit={submit}>
          <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
          {error && <p className="error">{error}</p>}
          <button className="primary" disabled={loading}>{loading ? "Signing in..." : "Sign in"}</button>
        </form>
        <p className="demo-note">Demo: admin@paimana.ai / Admin@123</p>
      </section>
    </main>
  );
}

function Shell({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  function logout() {
    localStorage.removeItem("paimana_token");
    localStorage.removeItem("paimana_role");
    navigate("/login");
  }
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand"><div className="brand-mark small">P</div><div><strong>PAIMANA-AI</strong><span>Decision Support</span></div></div>
        <nav>
          {nav.map(([path, label, Icon]) => (
            <NavLink key={path} to={`/${path}`} title={label} aria-label={label} className={({ isActive }) => isActive ? "active" : ""}>
              <Icon size={18} /><span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <button className="logout" onClick={logout}><LogOut size={18} />Logout</button>
      </aside>
      <section className="workspace">
        <header className="topbar">
          <div><p className="eyebrow">National Infrastructure Monitoring</p><h2>Executive Workspace</h2></div>
          <div className="profile"><div className="avatar">AD</div><div><strong>Demo Admin</strong><span>{localStorage.getItem("paimana_role") || "Administrator"}</span></div></div>
        </header>
        <main className="content">
          <section className="notice synthetic-data-notice" role="note">
            Synthetic demonstration data only. These records are not real government or infrastructure project data.
          </section>
          {children}
        </main>
      </section>
    </div>
  );
}

function usePolling<T>(url: string, initialData: T) {
  const [data, setData] = useState<T>(initialData);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);
  const refresh = useCallback(async () => {
    try {
      const response = await api.get(url);
      setData(response.data);
      setError("");
      setUpdatedAt(new Date());
    } catch {
      setError("Could not refresh data. Check your connection and sign-in.");
    } finally {
      setLoading(false);
    }
  }, [url]);
  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), 5000);
    return () => window.clearInterval(timer);
  }, [refresh]);
  return { data, loading, error, updatedAt, refresh };
}

function useProjects() {
  const result = usePolling<Project[]>("/projects", []);
  return { ...result, projects: result.data };
}

interface PortfolioSummary {
  total_projects: number;
  at_risk_projects: number;
  delayed_milestones: number;
  open_alerts: number;
  risk_distribution: Record<string, number>;
  financial_summary: {
    approved_budget: number;
    expenditure: number;
    committed: number;
    utilization_percent: number;
  };
  progress_trend: { date: string; planned: number; actual: number }[];
  financial_trend: { month: string; expenditure: number; committed: number }[];
}

function LiveStatus({ updatedAt }: { updatedAt: Date | null }) {
  return <span className="live-status"><span className="live-dot" />Auto-refresh every 5 sec{updatedAt ? ` · Updated ${updatedAt.toLocaleTimeString()}` : ""}</span>;
}

function Dashboard() {
  const { data: projects, loading: projectsLoading, error: projectsError } = usePolling<Project[]>("/projects", []);
  const { data: summary, updatedAt, error: summaryError } = usePolling<PortfolioSummary>("/analytics/summary", {
    total_projects: 0,
    at_risk_projects: 0,
    delayed_milestones: 0,
    open_alerts: 0,
    risk_distribution: { Low: 0, Moderate: 0, High: 0, Critical: 0 },
    financial_summary: { approved_budget: 0, expenditure: 0, committed: 0, utilization_percent: 0 },
    progress_trend: [],
    financial_trend: [],
  });
  const riskChart = Object.entries(summary.risk_distribution).map(([name, value]) => ({ name, value }));
  return (
    <div>
      <PageTitle title="Project Dashboard" subtitle="Portfolio data refreshes automatically while this page is open" />
      <LiveStatus updatedAt={updatedAt} />
      {(projectsError || summaryError) && <p className="error">{projectsError || summaryError}</p>}
      <div className="kpis">
        <Kpi label="Total Projects" value={projectsLoading ? "..." : String(summary.total_projects)} tone="blue" />
        <Kpi label="At Risk" value={String(summary.at_risk_projects)} tone="amber" />
        <Kpi label="Delayed Milestones" value={String(summary.delayed_milestones)} tone="orange" />
        <Kpi label="Open Alerts" value={String(summary.open_alerts)} tone="red" />
      </div>
      <div className="grid-two">
        <Panel title="Planned vs Actual Physical Progress">
          {summary.progress_trend.length ? <ResponsiveContainer width="100%" height={260}>
            <LineChart data={summary.progress_trend}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" /><YAxis domain={[0, 100]} /><Tooltip /><Legend /><Line type="monotone" dataKey="planned" name="Planned progress %" stroke="#2563eb" /><Line type="monotone" dataKey="actual" name="Actual progress %" stroke="#16a34a" /></LineChart>
          </ResponsiveContainer> : <p className="empty">Progress snapshots will appear here as they are entered.</p>}
        </Panel>
        <Panel title="Portfolio Risk Distribution">
          <ResponsiveContainer width="100%" height={260}>
            <PieChart><Pie data={riskChart} dataKey="value" nameKey="name" outerRadius={90} label>{riskChart.map((entry, i) => <Cell key={entry.name} fill={["#22c55e", "#eab308", "#f97316", "#dc2626"][i]} />)}</Pie><Tooltip /></PieChart>
          </ResponsiveContainer>
        </Panel>
      </div>
      <ProjectTable projects={projects} pageSize={10} />
    </div>
  );
}

function moneyCr(value: number) {
  return `₹${(value / 10000000).toFixed(1)} Cr`;
}

function PageTitle({ title, subtitle }: { title: string; subtitle: string }) {
  return <div className="page-title"><div><h1>{title}</h1><p>{subtitle}</p></div></div>;
}
function Kpi({ label, value, tone }: { label: string; value: string; tone: string }) {
  return <div className={`kpi ${tone}`}><span>{label}</span><strong>{value}</strong></div>;
}
function Panel({ title, children }: { title: string; children: ReactNode }) {
  return <section className="panel"><h3>{title}</h3>{children}</section>;
}
function ProjectPagination({
  page,
  pageSize,
  total,
  onPageChange,
}: {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
}) {
  const pageCount = Math.max(1, Math.ceil(total / pageSize));
  const firstItem = total === 0 ? 0 : page * pageSize + 1;
  const lastItem = Math.min((page + 1) * pageSize, total);

  return (
    <div className="table-pagination">
      <span>Showing {firstItem}-{lastItem} of {total} projects</span>
      <div className="pagination-controls">
        <button className="secondary" type="button" onClick={() => onPageChange(page - 1)} disabled={page === 0}>
          Previous
        </button>
        <span>Page {page + 1} of {pageCount}</span>
        <button className="secondary" type="button" onClick={() => onPageChange(page + 1)} disabled={page >= pageCount - 1}>
          Next
        </button>
      </div>
    </div>
  );
}

function ProjectTable({ projects, pageSize = 20 }: { projects: Project[]; pageSize?: number }) {
  const [page, setPage] = useState(0);
  const pageCount = Math.max(1, Math.ceil(projects.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const visibleProjects = projects.slice(currentPage * pageSize, (currentPage + 1) * pageSize);

  return (
    <section className="panel">
      <h3>Project Portfolio</h3>
      <div className="table-wrap"><table><thead><tr><th>Project</th><th>Sector</th><th>State</th><th>Cost</th><th>Status</th></tr></thead>
        <tbody>{visibleProjects.map((project) => <tr key={project.id}><td><strong>{project.name}</strong><span>{project.external_project_code}</span></td><td>{project.sector}</td><td>{project.state}</td><td>₹{((project.revised_cost || project.original_cost) / 10000000).toFixed(1)} Cr</td><td><span className={`status ${project.status.toLowerCase().replace(" ", "-")}`}>{project.status}</span></td></tr>)}</tbody>
      </table></div>
      <ProjectPagination page={currentPage} pageSize={pageSize} total={projects.length} onPageChange={setPage} />
    </section>
  );
}

function ProjectsPage() {
  const { data: projects, loading, error, updatedAt, refresh } = usePolling<Project[]>("/projects", []);
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [selectedProject, setSelectedProject] = useState("");
  const [planned, setPlanned] = useState(50);
  const [actual, setActual] = useState(45);
  const [issues, setIssues] = useState(0);
  const [message, setMessage] = useState("");
  const [formError, setFormError] = useState("");
  useEffect(() => {
    if (!selectedProject && projects[0]) setSelectedProject(projects[0].id);
  }, [projects, selectedProject]);
  async function create(event: FormEvent) {
    event.preventDefault();
    setFormError("");
    try {
      await api.post("/projects", { external_project_code: code, name, sector: "Roads", state: "Maharashtra", original_cost: 100000000, status: "On Track" });
      setName("");
      setCode("");
      setMessage("Project created. The list and dashboard refresh automatically.");
      await refresh();
    } catch {
      setFormError("Could not create the project. Check the code is unique and your role has permission.");
    }
  }
  async function submitProgress(event: FormEvent) {
    event.preventDefault();
    setFormError("");
    try {
      await api.post(`/projects/${selectedProject}/progress`, {
        snapshot_date: new Date().toISOString(),
        planned_progress: planned,
        actual_progress: actual,
        implementation_issues: issues,
      });
      setMessage("Progress saved. Dashboard and alerts update automatically within 5 seconds.");
      await refresh();
    } catch {
      setFormError("Could not save progress. Confirm the selected project and your role permissions.");
    }
  }
  return <div><PageTitle title="Project Management" subtitle="Create projects and record live progress updates" /><LiveStatus updatedAt={updatedAt} /><div className="toolbar"><button className="primary" onClick={() => setShowForm(!showForm)}>Add Project</button></div>
    {showForm && <Panel title="New Project"><form className="inline-form" onSubmit={create}><input placeholder="Project code" value={code} onChange={(e) => setCode(e.target.value)} required /><input placeholder="Project name" value={name} onChange={(e) => setName(e.target.value)} required /><button className="primary">Create</button></form></Panel>}
    <Panel title="Record Project Progress"><form className="progress-form" onSubmit={submitProgress}>
      <label>Project<select value={selectedProject} onChange={(e) => setSelectedProject(e.target.value)} required>{projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}</select></label>
      <label>Planned progress (%)<input type="number" min="0" max="100" value={planned} onChange={(e) => setPlanned(Number(e.target.value))} required /></label>
      <label>Actual progress (%)<input type="number" min="0" max="100" value={actual} onChange={(e) => setActual(Number(e.target.value))} required /></label>
      <label>Implementation issues<input type="number" min="0" value={issues} onChange={(e) => setIssues(Number(e.target.value))} required /></label>
      <button className="primary" disabled={!selectedProject}>Save Progress</button>
    </form></Panel>
    {formError && <p className="error">{formError}</p>}
    {message && <p className="success">{message}</p>}
    {error && <p className="error">{error}</p>}
    {loading ? <p>Loading projects...</p> : <ProjectTable projects={projects} />}
  </div>;
}

function FinancialPage() {
  const { data, updatedAt, error } = usePolling<PortfolioSummary>("/analytics/summary", {
    total_projects: 0,
    at_risk_projects: 0,
    delayed_milestones: 0,
    open_alerts: 0,
    risk_distribution: {},
    financial_summary: { approved_budget: 0, expenditure: 0, committed: 0, utilization_percent: 0 },
    progress_trend: [],
    financial_trend: [],
  });
  const financial = data.financial_summary;
  return <div><PageTitle title="Financial Analytics" subtitle="Financial snapshots from project records" /><LiveStatus updatedAt={updatedAt} />{error && <p className="error">{error}</p>}<div className="kpis"><Kpi label="Approved Budget" value={moneyCr(financial.approved_budget)} tone="blue" /><Kpi label="Expenditure" value={moneyCr(financial.expenditure)} tone="amber" /><Kpi label="Committed" value={moneyCr(financial.committed)} tone="orange" /><Kpi label="Utilisation" value={`${financial.utilization_percent}%`} tone="green" /></div><Panel title="Recorded Monthly Expenditure"><ResponsiveContainer width="100%" height={320}><BarChart data={data.financial_trend}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="month" /><YAxis /><Tooltip /><Legend /><Bar dataKey="expenditure" fill="#2563eb" /><Bar dataKey="committed" fill="#93c5fd" /></BarChart></ResponsiveContainer>{data.financial_trend.length === 0 && <p className="empty">Financial snapshots will appear when recorded.</p>}</Panel></div>;
}

function RiskPage() {
  const { projects, loading } = useProjects();
  const [page, setPage] = useState(0);
  const pageSize = 20;
  const pageCount = Math.max(1, Math.ceil(projects.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  async function assess(projectId: string) {
    const response = await api.post(`/intelligence/projects/${projectId}/risk`);
    alert(`Risk: ${response.data.risk_level} (${response.data.risk_score}/100)`);
  }
  const visibleProjects = projects.slice(currentPage * pageSize, (currentPage + 1) * pageSize);
  return <div><PageTitle title="Project Risk Intelligence" subtitle="Transparent risk index and explainable factors" /><section className="panel"><h3>Risk Assessment</h3>{loading ? <p>Loading...</p> : <><div className="table-wrap"><table><thead><tr><th>Project</th><th>Synthetic</th><th>Status</th><th>Action</th></tr></thead><tbody>{visibleProjects.map((project) => <tr key={project.id}><td><strong>{project.name}</strong></td><td>{project.is_synthetic ? "Yes" : "No"}</td><td><span className="status at-risk">{project.status}</span></td><td><button className="secondary" onClick={() => assess(project.id)}>Assess Risk</button></td></tr>)}</tbody></table></div><ProjectPagination page={currentPage} pageSize={pageSize} total={projects.length} onPageChange={setPage} /></>}</section></div>;
}

function PredictionPage({ mode }: { mode: "cost" | "delay" }) {
  const cost = mode === "cost";
  const data = cost
    ? [{ name: "Linear", mae: 1.71 }, { name: "Random Forest", mae: 1.25 }, { name: "Gradient Boosting", mae: 1.41 }, { name: "XGBoost", mae: 1.44 }]
    : [{ name: "Linear", mae: 116.7 }, { name: "Random Forest", mae: 115.4 }, { name: "Gradient Boosting", mae: 117.7 }, { name: "XGBoost", mae: 124.1 }];
  return <div><PageTitle title={cost ? "Cost Prediction" : "Delay Prediction"} subtitle={`Synthetic model evaluation - ${cost ? "cost-overrun percentage" : "time-overrun days"}`} /><Panel title="Model Comparison (held-out synthetic test split)"><ResponsiveContainer width="100%" height={300}><BarChart data={data}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis /><Tooltip /><Bar dataKey="mae" fill="#2563eb" /></BarChart></ResponsiveContainer></Panel></div>;
}

function AlertsPage() {
  const { data: alerts, error, updatedAt, refresh } = usePolling<{ id: string; category: string; severity: string; explanation: string; recommended_action: string; status: string }[]>("/intelligence/alerts", []);
  async function acknowledge(id: string) {
    await api.post(`/intelligence/alerts/${id}/acknowledge`);
    await refresh();
  }
  return <div><PageTitle title="Early Warning Centre" subtitle="Alerts refresh automatically every 5 seconds" /><LiveStatus updatedAt={updatedAt} />{error && <p className="error">{error}</p>}<section className="panel"><h3>Alert Queue</h3>{alerts.length === 0 ? <p className="empty">No alerts are available. A project update with at least 15 percentage points of progress lag creates an alert.</p> : alerts.map((alert) => <article className="alert-row" key={alert.id}><div className={`severity ${alert.severity.toLowerCase()}`}>{alert.severity}</div><div><strong>{alert.category}</strong><p>{alert.explanation}</p><span>{alert.recommended_action}</span></div><button className="secondary" onClick={() => acknowledge(alert.id)} disabled={alert.status !== "Open"}>{alert.status}</button></article>)}</section></div>;
}

function SimulatorPage() {
  const { projects } = useProjects();
  const [projectId, setProjectId] = useState("");
  const [budget, setBudget] = useState(0);
  const [timeline, setTimeline] = useState(0);
  const [resources, setResources] = useState(0);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  useEffect(() => { if (projects[0]) setProjectId(projects[0].id); }, [projects]);
  async function run(event: FormEvent) {
    event.preventDefault();
    const response = await api.post("/intelligence/simulation", { project_id: projectId, budget_change_percent: budget, timeline_change_days: timeline, resource_change_percent: resources });
    setResult(response.data);
  }
  return <div><PageTitle title="What-If Simulator" subtitle="Hypothetical scenarios clearly separated from forecasts" /><div className="grid-two"><Panel title="Scenario Inputs"><form className="stack-form" onSubmit={run}><label>Project<select value={projectId} onChange={(e) => setProjectId(e.target.value)}>{projects.map((p) => <option value={p.id} key={p.id}>{p.name}</option>)}</select></label><label>Budget change (%)<input type="number" value={budget} onChange={(e) => setBudget(Number(e.target.value))} /></label><label>Timeline change (days)<input type="number" value={timeline} onChange={(e) => setTimeline(Number(e.target.value))} /></label><label>Resource change (%)<input type="number" value={resources} onChange={(e) => setResources(Number(e.target.value))} /></label><button className="primary">Run Simulation</button></form></Panel><Panel title="Simulated Outcome">{result ? <div className="simulation-result"><h2>{String(result.simulated_risk_score)} / 100</h2><p>Simulated risk score</p><dl><dt>Estimated progress</dt><dd>{String(result.estimated_progress_percent)}%</dd><dt>Completion shift</dt><dd>{String(result.estimated_completion_shift_days)} days</dd><dt>Financial change</dt><dd>₹{Number(result.estimated_financial_change).toLocaleString("en-IN")}</dd></dl><p className="muted">{String(result.disclaimer)}</p></div> : <p className="empty">Run a scenario to see an estimate.</p>}</Panel></div></div>;
}

function AssistantPage() {
  const { projects } = useProjects();
  const [question, setQuestion] = useState("");
  const [projectId, setProjectId] = useState("");
  const [messages, setMessages] = useState<{
    question: string;
    response?: {
      answer: string;
      intent: string;
      source: string;
      as_of: string;
      references: Record<string, unknown>[];
    };
    error?: string;
  }[]>([]);
  const [loading, setLoading] = useState(false);

  async function ask(prompt: string) {
    const trimmed = prompt.trim();
    if (!trimmed || loading) return;
    setQuestion("");
    setLoading(true);
    setMessages((items) => [...items, { question: trimmed }]);
    try {
      const response = await api.post("/intelligence/assistant", {
        question: trimmed,
        project_id: projectId || null,
      });
      setMessages((items) => items.map((item, index) =>
        index === items.length - 1 ? { ...item, response: response.data } : item,
      ));
    } catch {
      setMessages((items) => items.map((item, index) =>
        index === items.length - 1 ? { ...item, error: "Could not retrieve an answer. Check your connection and permissions." } : item,
      ));
    } finally {
      setLoading(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
  }

  const suggestions = [
    "Which projects are currently high risk?",
    "Show projects with the largest progress delays",
    "Summarize portfolio financial performance",
    "List delayed milestones",
    "Recommend actions for SYN-DEMO-001",
    "Show project SYN-DEMO-001 details",
  ];

  return <div>
    <PageTitle title="AI Project Intelligence Assistant" subtitle="Ask questions grounded in your project records" />
    <section className="notice assistant-disclaimer">Answers are generated from application database records, not an external LLM. They include references and may use synthetic demo data.</section>
    <Panel title="Choose project context (optional)">
      <select className="assistant-project-select" value={projectId} onChange={(e) => setProjectId(e.target.value)}>
        <option value="">All projects</option>
        {projects.map((project) => <option key={project.id} value={project.id}>{project.name} · {project.external_project_code}</option>)}
      </select>
    </Panel>
    <Panel title="Suggested questions">
      <div className="suggestion-list">{suggestions.map((suggestion) =>
        <button className="suggestion" key={suggestion} onClick={() => void ask(suggestion)} disabled={loading}>{suggestion}</button>,
      )}</div>
    </Panel>
    <Panel title="Ask about project data">
      <form className="assistant-form" onSubmit={(event) => { void submit(event); void ask(question); }}>
        <input aria-label="Ask about project data" placeholder="Ask about risk, cost, progress, milestones, or actions…" value={question} onChange={(e) => setQuestion(e.target.value)} />
        <button className="primary" disabled={loading || !question.trim()}>{loading ? "Looking up records…" : "Ask"}</button>
      </form>
    </Panel>
    {messages.map((message, index) => <Panel title={`Question ${index + 1}`} key={`${index}-${message.question}`}>
      <p className="assistant-question">{message.question}</p>
      {message.error && <p className="error">{message.error}</p>}
      {message.response && <>
        <p>{message.response.answer}</p>
        <p className="assistant-source">Intent: {message.response.intent} · Source: {message.response.source} · Retrieved {new Date(message.response.as_of).toLocaleString()}</p>
        <div className="assistant-references">
          {message.response.references.length === 0 ? <p className="empty">No matching records were found.</p> : message.response.references.map((reference, refIndex) => {
            const title = String(reference.project_name || reference.project_code || `Record ${refIndex + 1}`);
            const details = Object.entries(reference).filter(([key, value]) =>
              !["project_id", "project_code", "project_name", "risk_components", "recommended_actions"].includes(key)
              && value !== null && value !== undefined,
            );
            return <article className="assistant-reference" key={`${String(reference.project_id || title)}-${refIndex}`}>
              <strong>{title}</strong>
              {reference.project_code != null && <span className="reference-code">{String(reference.project_code)}</span>}
              {reference.risk_components != null && typeof reference.risk_components === "object" && <div className="risk-factors">
                <strong>Risk score components</strong>
                {Object.entries(reference.risk_components as Record<string, unknown>).map(([key, value]) =>
                  <span key={key}>{key.replaceAll("_", " ")}: {String(value)} points</span>,
                )}
              </div>}
              <dl>{details.map(([key, value]) => <div key={key}><dt>{key.replaceAll("_", " ")}</dt><dd>{typeof value === "object" ? JSON.stringify(value) : String(value)}</dd></div>)}</dl>
              {Array.isArray(reference.recommended_actions) && <ul>{reference.recommended_actions.map((action) => <li key={String(action)}>{String(action)}</li>)}</ul>}
            </article>;
          })}
        </div>
      </>}
    </Panel>)}
  </div>;
}

function QualityPage() {
  const data = [{ name: "Missing Values", value: 3 }, { name: "Duplicate Records", value: 5 }, { name: "Invalid Dates", value: 2 }, { name: "Outlier Candidates", value: 4 }];
  return <div><PageTitle title="Data Quality and Anomaly Detection" subtitle="Synthetic data profile and review candidates" /><Panel title="Review Categories"><ResponsiveContainer width="100%" height={300}><BarChart data={data}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis /><Tooltip /><Bar dataKey="value" fill="#f59e0b" /></BarChart></ResponsiveContainer></Panel><section className="notice">Anomalies are review candidates, not fraud determinations.</section></div>;
}

function ReportsPage() {
  const { projects } = useProjects();
  const [projectId, setProjectId] = useState("");
  useEffect(() => { if (projects[0]) setProjectId(projects[0].id); }, [projects]);
  function download(format: "csv" | "xlsx" | "pdf") {
    if (!projectId) return;
    window.open(`${api.defaults.baseURL}/reports/projects/${projectId}/${format}`, "_blank");
  }
  return <div><PageTitle title="Reports" subtitle="Download project reports" /><Panel title="Generate Report"><label className="stack-form">Project<select value={projectId} onChange={(e) => setProjectId(e.target.value)}>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label><div className="button-row"><button className="secondary" onClick={() => download("csv")}>CSV</button><button className="secondary" onClick={() => download("xlsx")}>Excel</button><button className="secondary" onClick={() => download("pdf")}>PDF</button></div></Panel></div>;
}

function UsersPage() {
  const [users, setUsers] = useState<{ id: string; full_name: string; email: string; role: string; is_active: boolean }[]>([]);
  useEffect(() => { api.get("/users").then((r) => setUsers(r.data)).catch(() => setUsers([])); }, []);
  return <div><PageTitle title="User Management" subtitle="Role-based account administration" /><section className="panel"><h3>Users</h3><div className="table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th></tr></thead><tbody>{users.map((user) => <tr key={user.id}><td>{user.full_name}</td><td>{user.email}</td><td>{user.role}</td><td>{user.is_active ? "Active" : "Inactive"}</td></tr>)}</tbody></table></div>{users.length === 0 && <p className="empty">Only Administrators can view user records.</p>}</section></div>;
}

function SettingsPage() {
  const [low, setLow] = useState(34);
  const [moderate, setModerate] = useState(54);
  const [high, setHigh] = useState(74);
  const [saved, setSaved] = useState(false);
  return <div><PageTitle title="Settings" subtitle="System and risk configuration" /><Panel title="Risk Index Thresholds"><form className="stack-form" onSubmit={(e) => { e.preventDefault(); setSaved(true); }}><label>Low risk maximum<input type="number" value={low} onChange={(e) => setLow(Number(e.target.value))} /></label><label>Moderate risk maximum<input type="number" value={moderate} onChange={(e) => setModerate(Number(e.target.value))} /></label><label>High risk maximum<input type="number" value={high} onChange={(e) => setHigh(Number(e.target.value))} /></label><button className="primary">Save Settings</button>{saved && <p className="success">Settings saved for this session.</p>}</form></Panel></div>;
}

function Protected({ children }: { children: ReactNode }) {
  return localStorage.getItem("paimana_token") ? <Shell>{children}</Shell> : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
      <Route path="/projects" element={<Protected><ProjectsPage /></Protected>} />
      <Route path="/projects/:projectId" element={<Protected><RiskPage /></Protected>} />
      <Route path="/financial" element={<Protected><FinancialPage /></Protected>} />
      <Route path="/risk" element={<Protected><RiskPage /></Protected>} />
      <Route path="/cost" element={<Protected><PredictionPage mode="cost" /></Protected>} />
      <Route path="/delay" element={<Protected><PredictionPage mode="delay" /></Protected>} />
      <Route path="/alerts" element={<Protected><AlertsPage /></Protected>} />
      <Route path="/simulator" element={<Protected><SimulatorPage /></Protected>} />
      <Route path="/assistant" element={<Protected><AssistantPage /></Protected>} />
      <Route path="/quality" element={<Protected><QualityPage /></Protected>} />
      <Route path="/reports" element={<Protected><ReportsPage /></Protected>} />
      <Route path="/users" element={<Protected><UsersPage /></Protected>} />
      <Route path="/settings" element={<Protected><SettingsPage /></Protected>} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
