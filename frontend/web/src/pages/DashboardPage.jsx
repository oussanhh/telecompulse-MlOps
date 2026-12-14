import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  listDatasets,
  listModels,
  getExperiments,
  getMetrics,
} from '../services/api';

export default function DashboardPage({ health }) {
  const [datasets, setDatasets] = useState([]);
  const [models, setModels] = useState([]);
  const [experiments, setExperiments] = useState(null);
  const [metricsCount, setMetricsCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [dsRes, modRes, expRes, metRes] = await Promise.all([
          listDatasets(),
          listModels(),
          getExperiments(),
          getMetrics(),
        ]);
        if (!active) return;
        setDatasets(dsRes.datasets || []);
        setModels(modRes.models || []);
        setExperiments(expRes);
        setMetricsCount(metRes.count || (metRes.metrics || []).length);
      } catch (err) {
        if (active) setError(err.message || 'Erreur lors du chargement du tableau de bord');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div>
      <div className="page-header">
        <h1>Tableau de bord TelecomPulse Morocco</h1>
        <p>
          Surveillance du marché des télécommunications au Maroc (ANRT) et suivi du
          Model Registry MLflow.
        </p>
      </div>

      {error && (
        <div className="banner banner-error" role="alert">
          <strong>Erreur API :</strong> {error}
        </div>
      )}

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">API &amp; MLflow</div>
          <div className="kpi-value">
            {health?.status === 'ok' ? 'Opérationnelle' : 'Indisponible'}
          </div>
          <div className="kpi-sub">
            Registry : {health?.mlflow_registry || 'inconnu'}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Datasets ANRT</div>
          <div className="kpi-value">{datasets.length}</div>
          <div className="kpi-sub">Source officielle data.gov.ma</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Modèles enregistrés</div>
          <div className="kpi-value">{models.length}</div>
          <div className="kpi-sub">MLflow Model Registry</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Runs MLflow</div>
          <div className="kpi-value">{experiments?.count ?? '—'}</div>
          <div className="kpi-sub">{metricsCount} comparaisons évaluées</div>
        </div>
      </div>

      <div className="card">
        <div className="chart-header">
          <h2 className="card-title">Accès rapides</h2>
        </div>
        <div className="chip-group">
          <Link className="btn btn-primary" to="/forecast">
            Lancer une prévision &amp; voir SHAP/LIME
          </Link>
          <Link className="btn btn-secondary" to="/indicators">
            Explorer les séries ANRT
          </Link>
          <Link className="btn btn-secondary" to="/qos">
            Consulter la QoS (2017–2025)
          </Link>
          <Link className="btn btn-secondary" to="/models">
            Inspecter le Registry MLflow
          </Link>
        </div>
      </div>

      <div className="card">
        <h2 className="card-title">Inventaire des datasets ANRT</h2>
        {loading ? (
          <div className="empty-state">Chargement des datasets...</div>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Clé</th>
                  <th>Description</th>
                  <th>Fichier</th>
                  <th>Dimensions</th>
                  <th>Producteur</th>
                  <th>Statut</th>
                </tr>
              </thead>
              <tbody>
                {datasets.map((ds) => (
                  <tr key={ds.key}>
                    <td>
                      <strong>{ds.key}</strong>
                    </td>
                    <td>{ds.description || '—'}</td>
                    <td>{ds.file}</td>
                    <td>
                      {ds.rows ?? '—'} × {ds.columns ?? '—'}
                    </td>
                    <td>
                      <a href={ds.source_url} target="_blank" rel="noreferrer">
                        {ds.producer}
                      </a>
                    </td>
                    <td>
                      <span className="badge badge-ok">{ds.status}</span>
                    </td>
                  </tr>
                ))}
                {datasets.length === 0 && (
                  <tr>
                    <td colSpan={6} className="empty-state">
                      Aucun dataset trouvé.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
