import React from 'react';
import { NavLink } from 'react-router-dom';

const NAV_ITEMS = [
  { to: '/', label: 'Tableau de bord', end: true },
  { to: '/indicators', label: 'Indicateurs ANRT' },
  { to: '/qos', label: 'Qualité de service (QoS)' },
  { to: '/forecast', label: 'Prévisions & SHAP/LIME' },
  { to: '/models', label: 'Modèles & MLOps' },
];

export default function Layout({ health, onRefresh, children }) {
  const apiOk = health?.status === 'ok';
  const registryOk = health?.mlflow_registry === 'reachable';

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-badge">TP</div>
          <div>
            <div className="brand-title">TelecomPulse</div>
            <div className="brand-sub">Maroc • ANRT MLOps</div>
          </div>
        </div>

        <nav className="nav-list" aria-label="Navigation principale">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="status-pill">
            <span className={`dot ${apiOk ? 'ok' : 'err'}`} />
            <span>API : {apiOk ? 'En ligne' : 'Hors ligne'}</span>
          </div>
          <div className="status-pill">
            <span className={`dot ${registryOk ? 'ok' : 'warn'}`} />
            <span>Registry : {registryOk ? 'Connecté' : health?.mlflow_registry || 'Inconnu'}</span>
          </div>
          {onRefresh && (
            <button type="button" className="btn btn-secondary btn-sm" onClick={onRefresh}>
              Actualiser l’état
            </button>
          )}
          <div className="diag-links">
            <a href="/health" target="_blank" rel="noreferrer">
              /health
            </a>
            <span>•</span>
            <a href="/docs" target="_blank" rel="noreferrer">
              Swagger /docs
            </a>
          </div>
        </div>
      </aside>

      <main className="main-content">{children}</main>
    </div>
  );
}
