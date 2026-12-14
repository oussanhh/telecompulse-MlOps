import React, { useEffect, useState } from 'react';
import {
  getExperiments,
  getMetrics,
  getModelVersion,
  listModels,
} from '../services/api';

export default function ModelsPage() {
  const [models, setModels] = useState([]);
  const [metrics, setMetrics] = useState([]);
  const [experiments, setExperiments] = useState(null);
  const [selectedDetail, setSelectedDetail] = useState(null);
  const [targetFilter, setTargetFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [modRes, metRes, expRes] = await Promise.all([
          listModels(),
          getMetrics(),
          getExperiments(),
        ]);
        if (!active) return;
        setModels(modRes.models || []);
        setMetrics(metRes.metrics || []);
        setExperiments(expRes);
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  async function inspectModel(name, version) {
    if (!version) return;
    try {
      const detail = await getModelVersion(name, version);
      setSelectedDetail(detail);
    } catch (err) {
      setError(err.message);
    }
  }

  const filteredMetrics =
    targetFilter === 'all'
      ? metrics
      : metrics.filter((m) => m.target === targetFilter);

  return (
    <div>
      <div className="page-header">
        <h1>Modèles, Métriques &amp; MLflow Registry</h1>
        <p>
          Modèles enregistrés dans MLflow, métriques comparatives de validation/test et
          historique des expériences.
        </p>
      </div>

      {error && (
        <div className="banner banner-error" role="alert">
          <strong>Erreur API :</strong> {error}
        </div>
      )}

      <div className="card">
        <h2 className="card-title">MLflow Model Registry ({models.length} modèles)</h2>
        {loading ? (
          <div className="empty-state">Chargement du registre...</div>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Nom du modèle</th>
                  <th>Version</th>
                  <th>Algorithme sélectionné</th>
                  <th>Stage</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {models.map((m) => (
                  <tr key={m.name}>
                    <td>
                      <strong>{m.name}</strong>
                    </td>
                    <td>v{m.version}</td>
                    <td>
                      <span className="badge badge-ok">{m.selected_model || '—'}</span>
                    </td>
                    <td>{m.stage || 'None'}</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => inspectModel(m.name, m.version)}
                      >
                        Détails
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selectedDetail && (
        <div className="card">
          <div className="chart-header">
            <h2 className="card-title">
              Détails Registry : {selectedDetail.name} (v{selectedDetail.version})
            </h2>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setSelectedDetail(null)}
            >
              Fermer
            </button>
          </div>
          <p className="kpi-sub">
            Run ID : <code>{selectedDetail.run_id}</code> • Stage : {selectedDetail.stage}
          </p>
          <div className="split-grid">
            <div>
              <h3>Métriques enregistrées</h3>
              <pre>{JSON.stringify(selectedDetail.metrics || {}, null, 2)}</pre>
            </div>
            <div>
              <h3>Tags &amp; Paramètres</h3>
              <pre>
                {JSON.stringify(
                  { tags: selectedDetail.tags, params: selectedDetail.params },
                  null,
                  2
                )}
              </pre>
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <div className="toolbar">
          <h2 className="card-title" style={{ margin: 0 }}>
            Comparaison des modèles ({filteredMetrics.length} évaluations)
          </h2>
          <div className="field">
            <label htmlFor="metrics-filter">Filtrer par cible</label>
            <select
              id="metrics-filter"
              value={targetFilter}
              onChange={(e) => setTargetFilter(e.target.value)}
            >
              <option value="all">Toutes les cibles</option>
              <option value="parc_internet">parc_internet</option>
              <option value="parc_mobile">parc_mobile</option>
              <option value="plaintes_particuliers">plaintes_particuliers</option>
            </select>
          </div>
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Cible</th>
                <th>Horizon</th>
                <th>Modèle</th>
                <th>Val MAE</th>
                <th>Test MAE</th>
                <th>Test RMSE</th>
                <th>Test sMAPE</th>
                <th>Sélection</th>
              </tr>
            </thead>
            <tbody>
              {filteredMetrics.map((m, idx) => (
                <tr key={`${m.target}-${m.horizon}-${m.model}-${idx}`}>
                  <td>{m.target}</td>
                  <td>h{m.horizon}</td>
                  <td>{m.model}</td>
                  <td>{m.val_metrics?.mae?.toFixed(2)}</td>
                  <td>{m.test_metrics?.mae?.toFixed(2)}</td>
                  <td>{m.test_metrics?.rmse?.toFixed(2)}</td>
                  <td>{m.test_metrics?.smape?.toFixed(2)}%</td>
                  <td>
                    {m.selected_by_val ? (
                      <span className="badge badge-ok">Sélectionné</span>
                    ) : (
                      <span className="badge">Candidat</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {experiments && (
        <div className="card">
          <h2 className="card-title">
            Expérience MLflow : {experiments.experiment?.name} ({experiments.count} runs)
          </h2>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Run Name</th>
                  <th>Statut</th>
                  <th>Run ID</th>
                </tr>
              </thead>
              <tbody>
                {(experiments.runs || []).slice(0, 12).map((r) => (
                  <tr key={r.run_id}>
                    <td>{r.run_name || '—'}</td>
                    <td>
                      <span className="badge badge-ok">{r.status}</span>
                    </td>
                    <td>
                      <code>{r.run_id}</code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
