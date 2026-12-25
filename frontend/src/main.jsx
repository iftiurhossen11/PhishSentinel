import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || "Request failed");
  }
  return response;
}

const scenarioMeta = {
  bank: { icon: "BANK", accent: "blue" },
  telecom: { icon: "TEL", accent: "violet" },
  support: { icon: "IT", accent: "cyan" },
  delivery: { icon: "PKG", accent: "amber" },
  government: { icon: "GOV", accent: "green" },
};

function Icon({ name }) {
  const paths = {
    grid: "M3 3h7v7H3V3zm11 0h7v7h-7V3zM3 14h7v7H3v-7zm11 0h7v7h-7v-7z",
    shield: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10zm-3-10l2 2 4-5",
    chart: "M4 20V10m6 10V4m6 16v-7m4 7H2",
    reset: "M20 11a8 8 0 10-2.3 6.7M20 4v7h-7",
    lock: "M7 11V7a5 5 0 0110 0v4m-9 0h8v9H8v-9z",
  };
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d={paths[name]} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function App() {
  const [activeView, setActiveView] = useState("dashboard");
  const [csrf, setCsrf] = useState("");
  const [scenarios, setScenarios] = useState([]);
  const [scenarioId, setScenarioId] = useState("");
  const [difficulty, setDifficulty] = useState("Basic");
  const [session, setSession] = useState(null);
  const [state, setState] = useState(null);
  const [messages, setMessages] = useState([]);
  const [response, setResponse] = useState("");
  const [evaluation, setEvaluation] = useState(null);
  const [checkpoint, setCheckpoint] = useState(null);
  const [score, setScore] = useState(null);
  const [guidance, setGuidance] = useState([]);
  const [report, setReport] = useState(null);
  const [progress, setProgress] = useState([]);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");
  const [isSending, setIsSending] = useState(false);
  const chatEndRef = useRef(null);

  useEffect(() => {
    api("/api/csrf").then((r) => r.json()).then((d) => setCsrf(d.csrf_token)).catch((e) => setError(e.message));
    api("/api/scenarios").then((r) => r.json()).then((d) => {
      setScenarios(d.scenarios);
      if (d.scenarios.length) setScenarioId(d.scenarios[0].id);
    }).catch((e) => setError(e.message));
    loadProgress();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function loadProgress() {
    try {
      const r = await api("/api/progress");
      const d = await r.json();
      setProgress(d.sessions);
      setSummary(d.summary);
    } catch (e) {
      setError(e.message);
    }
  }

  async function startSession(selectedId = scenarioId, selectedDifficulty = difficulty) {
    setError("");
    setReport(null);
    setEvaluation(null);
    setCheckpoint(null);
    setScore(null);
    setGuidance([]);
    setActiveView("training");
    try {
      const r = await api("/api/session/start", {
        method: "POST",
        headers: { "X-CSRF-Token": csrf },
        body: JSON.stringify({ scenario_id: selectedId, difficulty: selectedDifficulty }),
      });
      const d = await r.json();
      setSession(d.session_id);
      setState(d.state);
      setResponse("");
      setMessages([{ role: "caller", text: d.state.prompt, warning_signs: d.state.warning_signs }]);
    } catch (e) {
      setError(e.message);
    }
  }

  async function sendResponse(event) {
    event.preventDefault();
    if (!response.trim() || !session || isSending) return;
    setError("");
    setIsSending(true);
    try {
      const text = response.trim();
      const r = await api("/api/session/respond", {
        method: "POST",
        headers: { "X-CSRF-Token": csrf },
        body: JSON.stringify({ session_id: session, response: text }),
      });
      const d = await r.json();
      setEvaluation(d.evaluation);
      setCheckpoint(d.checkpoint);
      setScore(d.score);
      setGuidance(d.guidance);
      setState(d.state);
      setResponse("");
      setMessages((old) => [
        ...old,
        { role: "learner", text },
        d.terminal
          ? { role: "system", text: "Exercise complete. Your report is ready." }
          : { role: "caller", text: d.state.prompt, warning_signs: d.state.warning_signs },
      ]);
      if (d.terminal) {
        loadReport();
        loadProgress();
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setIsSending(false);
    }
  }

  async function loadReport() {
    if (!session) return;
    try {
      const r = await api(`/api/session/${session}/report`);
      setReport(await r.json());
    } catch (e) {
      setError(e.message);
    }
  }

  async function resetHistory() {
    if (!window.confirm("Reset all locally stored practice history?")) return;
    try {
      await api("/api/progress/reset", {
        method: "POST",
        headers: { "X-CSRF-Token": csrf },
        body: "{}",
      });
      setProgress([]);
      setSummary({ total_sessions: 0, scored_sessions: 0, incomplete_sessions: 0, average_score: null, best_score: null, by_scenario: {} });
      setReport(null);
      setSession(null);
      setState(null);
      setMessages([]);
      setResponse("");
      setActiveView("dashboard");
    } catch (e) {
      setError(e.message);
    }
  }

  async function download(format) {
    if (!session) return;
    try {
      if (format === "markdown") {
        window.open(`${API}/api/session/${session}/report?format=markdown`, "_blank", "noopener,noreferrer");
        return;
      }
      const r = await api(`/api/session/${session}/report?format=json`);
      const reportData = await r.json();
      const blob = new Blob([JSON.stringify(reportData, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `phishsentinel-${session}.json`;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e.message);
    }
  }

  const selectedScenario = scenarios.find((item) => item.id === scenarioId);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button className="brand" onClick={() => setActiveView("dashboard")} aria-label="PhishSentinel dashboard">
          <span className="brand-mark"><Icon name="shield" /></span>
          <span><strong>PhishSentinel</strong><small>Security training</small></span>
        </button>
        <nav aria-label="Main navigation">
          <button className={activeView === "dashboard" ? "nav-item active" : "nav-item"} onClick={() => setActiveView("dashboard")}>
            <Icon name="grid" /><span>Dashboard</span>
          </button>
          <button className={activeView === "training" ? "nav-item active" : "nav-item"} onClick={() => setActiveView("training")}>
            <Icon name="shield" /><span>Training</span>
          </button>
          <button className={activeView === "progress" ? "nav-item active" : "nav-item"} onClick={() => setActiveView("progress")}>
            <Icon name="chart" /><span>Progress</span>
          </button>
        </nav>
        <div className="privacy-card">
          <Icon name="lock" />
          <div><strong>Local and private</strong><p>No external AI or cloud API</p></div>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar">
          <div>
            <span className="eyebrow">LOCAL TRAINING ENVIRONMENT</span>
            <h1>{activeView === "dashboard" ? "Training overview" : activeView === "training" ? "Safety exercise" : "Practice progress"}</h1>
          </div>
          <button className="button ghost" onClick={resetHistory} disabled={!csrf}><Icon name="reset" /> Reset history</button>
        </header>

        <main>
          {error && <div className="error-banner" role="alert">{error}</div>}

          {activeView === "dashboard" && (
            <>
              <section className="privacy-banner">
                <div className="privacy-icon"><Icon name="lock" /></div>
                <div><strong>Privacy reminder</strong><p>Do not enter real personal or financial information.</p></div>
                <span className="status-pill">Core mode active</span>
              </section>

              <section className="metric-grid">
                <Metric label="All sessions" value={summary?.total_sessions ?? 0} />
                <Metric label="Scored sessions" value={summary?.scored_sessions ?? 0} />
                <Metric label="Average score" value={summary?.average_score ?? "—"} suffix={summary?.average_score != null ? "/100" : ""} />
                <Metric label="Best resistance" value={summary?.best_score ?? "—"} suffix={summary?.best_score != null ? "/100" : ""} />
              </section>

              <section className="section-heading">
                <div><span className="eyebrow">SIMULATED SCENARIOS</span><h2>Choose a training exercise</h2></div>
              </section>
              <section className="scenario-grid">
                {scenarios.map((scenario) => {
                  const meta = scenarioMeta[scenario.id] || { icon: "SCN", accent: "blue" };
                  return (
                    <article className={`scenario-card ${meta.accent}`} key={scenario.id}>
                      <div className="scenario-card-top">
                        <span className="scenario-icon">{meta.icon}</span>
                        <span className="scenario-count">5 steps</span>
                      </div>
                      <h3>{scenario.title}</h3>
                      <p>{scenario.learning_objective}</p>
                      <div className="tag-row">
                        {scenario.warning_sign_categories.slice(0, 3).map((tag) => <span key={tag}>{tag.replaceAll("_", " ")}</span>)}
                      </div>
                      <button disabled={!csrf} onClick={() => { setScenarioId(scenario.id); startSession(scenario.id, difficulty); }}>Start scenario <span>→</span></button>
                    </article>
                  );
                })}
              </section>
            </>
          )}

          {activeView === "training" && (
            <section className="training-layout">
              <div className="exercise-column">
                {!state ? (
                  <div className="setup-card">
                    <div className="setup-heading">
                      <span className="eyebrow">NEW EXERCISE</span>
                      <h2>Configure your scenario</h2>
                    </div>
                    <label>Scenario
                      <select value={scenarioId} onChange={(e) => setScenarioId(e.target.value)}>
                        {scenarios.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
                      </select>
                    </label>
                    <label>Difficulty
                      <div className="difficulty-options">
                        {["Basic", "Intermediate", "Advanced"].map((level) => (
                          <button type="button" key={level} className={difficulty === level ? "difficulty active" : "difficulty"} onClick={() => setDifficulty(level)}>
                            <strong>{level}</strong><span>{level === "Basic" ? "Clear pressure" : level === "Intermediate" ? "Mixed signals" : "Complex pressure"}</span>
                          </button>
                        ))}
                      </div>
                    </label>
                    {selectedScenario && <div className="objective"><strong>Learning objective</strong><p>{selectedScenario.learning_objective}</p></div>}
                    <button className="button primary" disabled={!scenarioId || !csrf} onClick={() => startSession()}>Begin exercise</button>
                  </div>
                ) : (
                  <div className="chat-card">
                    <div className="chat-header">
                      <div><span className="caller-avatar">PS</span><div><strong>Fictional caller</strong><small>Training simulation</small></div></div>
                      <span className="step-label">Step {state.step} of {state.total_steps}</span>
                    </div>
                    <div className="progress-track"><span style={{ width: `${(state.step / state.total_steps) * 100}%` }} /></div>
                    <div className="chat-stream" role="log" aria-live="polite" aria-relevant="additions text">
                      {messages.map((message, index) => (
                        <div key={index} className={`message-row ${message.role}`}>
                          {message.role === "caller" && <span className="message-avatar">PS</span>}
                          <div className="message-content">
                            {message.role !== "learner" && message.role !== "system" && <small>Fictional caller</small>}
                            <div className={`bubble ${message.role}`}>{message.text}</div>
                            {message.warning_signs?.length > 0 && (
                              <div className="warning-signs">Warning signals: {message.warning_signs.map((item) => item.replaceAll("_", " ")).join(" · ")}</div>
                            )}
                          </div>
                        </div>
                      ))}
                      <div ref={chatEndRef} />
                    </div>
                    {!state.terminal && (
                      <form className="response-form" onSubmit={sendResponse}>
                        <textarea value={response} onChange={(e) => setResponse(e.target.value)} maxLength={500} disabled={isSending} placeholder="Respond safely..." aria-label="Your response" />
                        <div className="response-footer">
                          <span>{response.length}/500</span>
                          <button className="button primary" type="submit" disabled={!response.trim() || isSending}>{isSending ? "Evaluating..." : "Send response"} <span>→</span></button>
                        </div>
                      </form>
                    )}
                  </div>
                )}
              </div>

              <aside className="insights-column">
                {score ? (
                  <div className="insight-card score-card">
                    <span className="eyebrow">RESISTANCE SCORE</span>
                    <div className="score-ring" style={{ "--score": `${score.final_score * 3.6}deg` }}>
                      <div><strong>{score.final_score}</strong><small>/100</small></div>
                    </div>
                    <h3>{score.band}</h3>
                    {score.critical_failure && <span className="critical-pill">Critical-failure cap applied</span>}
                    {score.penalties?.length > 0 && (
                      <div className="penalty-list">
                        {score.penalties.map((penalty) => (
                          <div key={`${penalty.event_id}-${penalty.reason}`}>
                            <span>{penalty.reason}</span><strong>-{penalty.deduction}</strong>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ) : state?.terminal && report ? (
                  <div className="insight-card">
                    <span className="eyebrow">INCOMPLETE SESSION</span>
                    <h3>Not scored</h3>
                    <p>{report.incomplete_reason || "This session did not receive a score."}</p>
                  </div>
                ) : (
                  <div className="insight-card">
                    <span className="eyebrow">LIVE ASSESSMENT</span>
                    <h3>Waiting for a response</h3>
                    <p>Your score remains private and is calculated after each protected transition.</p>
                  </div>
                )}

                {checkpoint && (
                  <div className={`insight-card checkpoint ${checkpoint.tone}`}>
                    <span className="eyebrow">CHECKPOINT FEEDBACK</span>
                    <h3>{checkpoint.title}</h3>
                    <p>{checkpoint.message}</p>
                  </div>
                )}

                {evaluation && (
                  <div className="insight-card">
                    <span className="eyebrow">CLASSIFICATION</span>
                    <span className="category-pill">{evaluation.category.replaceAll("_", " ")}</span>
                  </div>
                )}

                {guidance.length > 0 && (
                  <div className="insight-card">
                    <span className="eyebrow">SAFER ACTIONS</span>
                    <ul className="guidance-list">{guidance.map((item, index) => <li key={index}>{item}</li>)}</ul>
                  </div>
                )}

                {state?.terminal && report && (
                  <div className="insight-card export-card">
                    <span className="eyebrow">SESSION REPORT</span>
                    <button className="button primary" onClick={() => download("json")}>Download JSON</button>
                    <button className="button secondary" onClick={() => download("markdown")}>Download Markdown</button>
                    <button className="button secondary" onClick={() => { setSession(null); setState(null); setMessages([]); setReport(null); setScore(null); setCheckpoint(null); setGuidance([]); setActiveView("dashboard"); }}>Finish exercise</button>
                  </div>
                )}
              </aside>
            </section>
          )}

          {activeView === "progress" && (
            <section className="progress-page">
              <div className="metric-grid">
                <Metric label="All sessions" value={summary?.total_sessions ?? 0} />
                <Metric label="Scored" value={summary?.scored_sessions ?? 0} />
                <Metric label="Incomplete" value={summary?.incomplete_sessions ?? 0} />
                <Metric label="Average" value={summary?.average_score ?? "—"} suffix={summary?.average_score != null ? "/100" : ""} />
              </div>
              <div className="table-card">
                <div className="table-heading"><div><span className="eyebrow">HISTORY</span><h2>Recent sessions</h2></div></div>
                {progress.length === 0 ? (
                  <div className="empty-state"><Icon name="chart" /><h3>No practice history yet</h3><p>Complete an exercise to see your progress here.</p></div>
                ) : (
                  <div className="table-scroll">
                    <table>
                      <thead><tr><th>Scenario</th><th>Difficulty</th><th>Score</th><th>Status</th><th>Date</th></tr></thead>
                      <tbody>
                        {progress.map((item, index) => (
                          <tr key={`${item.timestamp}-${index}`}>
                            <td><strong>{scenarioTitle(item.scenario_id, scenarios)}</strong></td>
                            <td>{item.difficulty}</td>
                            <td>{item.score === null ? "—" : <span className="table-score">{item.score}</span>}</td>
                            <td><span className={item.score === null ? "status incomplete" : "status scored"}>{item.score === null ? "Incomplete" : "Scored"}</span></td>
                            <td>{new Date(item.timestamp).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
              {summary?.by_scenario && Object.keys(summary.by_scenario).length > 0 && (
                <div className="table-card scenario-summary-card">
                  <div className="table-heading"><div><span className="eyebrow">SCENARIO ANALYSIS</span><h2>Performance by scenario</h2></div></div>
                  <div className="table-scroll">
                    <table>
                      <thead><tr><th>Scenario</th><th>Sessions</th><th>Scored</th><th>Average</th><th>Best</th></tr></thead>
                      <tbody>
                        {Object.entries(summary.by_scenario).map(([id, item]) => (
                          <tr key={id}>
                            <td><strong>{scenarioTitle(id, scenarios)}</strong></td>
                            <td>{item.sessions}</td>
                            <td>{item.scored_sessions}</td>
                            <td>{item.average_score === null ? "—" : `${item.average_score}/100`}</td>
                            <td>{item.best_score === null ? "—" : `${item.best_score}/100`}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </section>
          )}
        </main>
      </div>
    </div>
  );
}

function Metric({ label, value, suffix = "" }) {
  return (
    <article className="metric-card">
      <span>{label}</span>
      <strong>{value}{suffix && <small>{suffix}</small>}</strong>
    </article>
  );
}

function scenarioTitle(id, scenarios) {
  return scenarios.find((item) => item.id === id)?.title || id;
}

createRoot(document.getElementById("root")).render(<App />);
