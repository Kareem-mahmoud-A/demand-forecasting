import React, { useEffect, useState } from "react";

import Overview from "./pages/Overview.jsx";
import Forecast from "./pages/Forecast.jsx";
import Demand from "./pages/Demand.jsx";
import Decision from "./pages/Decision.jsx";
import DataLimits from "./pages/DataLimits.jsx";

const ICONS = {
  overview: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>,
  forecast: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>,
  demand: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>,
  decision: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>,
  data: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>,
};

const PAGES = [
  { id: "overview", label: "Overview", component: Overview },
  { id: "forecast", label: "Forecast accuracy", component: Forecast },
  { id: "demand", label: "Demand shape", component: Demand },
  { id: "decision", label: "Stock policy", component: Decision },
  { id: "data", label: "Data & limits", component: DataLimits },
];

const DATA_FILES = ["overview", "backtest", "decision", "data"];

export default function App() {
  const readHash = () => {
    const id = window.location.hash.replace(/^#\/?/, "");
    return PAGES.some((page) => page.id === id) ? id : PAGES[0].id;
  };
  const [pageId, setPageId] = useState(readHash);
  const [store, setStore] = useState(null);
  const [error, setError] = useState(null);
  const [theme, setTheme] = useState(() => localStorage.getItem("demand-theme") || "light");

  useEffect(() => {
    const onHash = () => setPageId(readHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    if (readHash() !== pageId) window.history.replaceState(null, "", `#/${pageId}`);
  }, [pageId]);

  useEffect(() => {
    document.documentElement.setAttribute("data-brand", "demand");
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("demand-theme", theme);
  }, [theme]);

  useEffect(() => {
    const base = import.meta.env.BASE_URL;
    Promise.all(DATA_FILES.map((name) =>
      fetch(`${base}data/${name}.json`).then((response) => {
        if (!response.ok) throw new Error(`${name}.json (${response.status})`);
        return response.json();
      })
    ))
      .then(([overview, backtest, decision, data]) => setStore({ overview, backtest, decision, data }))
      .catch((err) => setError(err.message));
  }, []);

  const page = PAGES.find((item) => item.id === pageId);
  const Component = page.component;

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <span style={{width:28,height:28,borderRadius:7,background:"linear-gradient(135deg,#0d9488,#0f766e)",display:"grid",placeItems:"center",color:"#fff",fontSize:12,fontWeight:800,flex:"none"}}>DF</span>
            <span>Demand &amp; Stock</span>
          </div>
          <div className="brand-sub">Inventory Intelligence</div>
        </div>
        <div className="nav-eyebrow">Workspace</div>
        <nav className="nav" aria-label="Sections">
          {PAGES.map((item) => (
            <button key={item.id} type="button" onClick={() => setPageId(item.id)}
                    aria-current={item.id === pageId ? "page" : undefined}>
              {ICONS[item.id]}
              <span>{item.label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-foot">
          <button type="button" className="ghost" onClick={() => setTheme(theme === "light" ? "dark" : "light")}>
            {theme === "light" ? "Switch to Dark" : "Switch to Light"}
          </button>
        </div>
        <div className="sidebar-note">
          UCI Online Retail II<br />
          Rolling-origin backtest<br />
          Python · scikit-learn · React
        </div>
      </aside>
      {error ? (
        <main className="main"><div className="empty">Could not load the data: {error}</div></main>
      ) : store ? (
        <Component {...store} />
      ) : (
        <main className="main"><div className="empty">Loading the exported results…</div></main>
      )}
    </div>
  );
}
