import React, { useEffect, useState } from 'react';
import {
  createForecast,
  createPrediction,
  getIndicatorSeries,
  getPredictionExplanation,
} from '../services/api';
import SeriesChart from '../components/SeriesChart';

const TARGETS = [
  {
    key: 'parc_internet',
    label: 'Parc Internet global',
    dataset: 'parc_internet',
    column: 'parc_internet_global',
    horizons: [1, 2, 4, 8],
  },
  {
    key: 'parc_mobile',
    label: 'Parc Mobile global',
    dataset: 'parc_mobile',
    column: 'parc_mobile_global',
    horizons: [1, 2, 4, 8],
  },
  {
    key: 'plaintes_particuliers',
    label: 'Plaintes — Particuliers',
    dataset: 'plaintes',
    column: 'plaintes_particuliers',
    horizons: [1, 2, 4],
  },
];

const FEATURE_KEYS = [
  'y_lag_1',
  'y_lag_2',
  'y_lag_3',
  'y_lag_4',
  'y_lag_8',
  't',
  't_norm',
  'q2',
  'q3',
  'q4',
  'annee',
  'trimestre',
];

function parsePeriodParts(periode) {
  const [qPart, yPart] = String(periode).split('-');
  const trimestre = Number(qPart.replace('T', ''));
  const annee = Number(yPart);
  return { annee, trimestre };
}

function buildAnchorFeaturesFromSeries(values) {
  const valid = values.filter((v) => v.valeur !== null && v.valeur !== undefined);
  if (valid.length < 9) return null;
  const n = valid.length;
  const last = valid[n - 1];
  const { annee, trimestre } = parsePeriodParts(last.periode);
  const t = (annee - 2000) * 4 + (trimestre - 1);
  const first = parsePeriodParts(valid[0].periode);
  const tMin = (first.annee - 2000) * 4 + (first.trimestre - 1);
  const tNorm = t === tMin ? 0 : (t - tMin) / (t - tMin);

  return {
    y_lag_1: valid[n - 2].valeur,
    y_lag_2: valid[n - 3].valeur,
    y_lag_3: valid[n - 4].valeur,
    y_lag_4: valid[n - 5].valeur,
    y_lag_8: valid[n - 9].valeur,
    t,
    t_norm: Number(tNorm.toFixed(4)),
    q2: trimestre === 2 ? 1 : 0,
    q3: trimestre === 3 ? 1 : 0,
    q4: trimestre === 4 ? 1 : 0,
    annee,
    trimestre,
  };
}

export default function ForecastPage() {
  const [target, setTarget] = useState('parc_internet');
  const [horizons, setHorizons] = useState([1, 2, 4, 8]);
  const [historySeries, setHistorySeries] = useState([]);
  const [forecastResult, setForecastResult] = useState(null);
  const [forecastError, setForecastError] = useState(null);
  const [forecastLoading, setForecastLoading] = useState(false);

  const [manualHorizon, setManualHorizon] = useState(1);
  const [features, setFeatures] = useState({});
  const [manualResult, setManualResult] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [manualError, setManualError] = useState(null);
  const [manualLoading, setManualLoading] = useState(false);

  const activeTarget = TARGETS.find((t) => t.key === target) || TARGETS[0];

  useEffect(() => {
    let active = true;
    setForecastResult(null);
    setForecastError(null);
    setManualResult(null);
    setExplanation(null);
    setManualError(null);

    if (target === 'plaintes_particuliers') {
      setHorizons([1, 2, 4]);
      setManualHorizon(1);
    } else {
      setHorizons([1, 2, 4, 8]);
    }

    getIndicatorSeries(activeTarget.dataset)
      .then((res) => {
        if (!active) return;
        const ind = res.indicators?.find((i) => i.key === activeTarget.column);
        const vals = ind?.values || [];
        setHistorySeries(vals);
        const anchor = buildAnchorFeaturesFromSeries(vals);
        if (anchor) setFeatures(anchor);
      })
      .catch(() => {
        if (active) setHistorySeries([]);
      });

    return () => {
      active = false;
    };
  }, [target]);

  const toggleHorizon = (h) => {
    setHorizons((prev) =>
      prev.includes(h) ? prev.filter((item) => item !== h) : [...prev, h].sort((a, b) => a - b)
    );
  };

  async function runForecast(customHorizons = null) {
    const requested = customHorizons || horizons;
    setForecastLoading(true);
    setForecastError(null);
    try {
      const data = await createForecast(target, requested);
      setForecastResult(data);
    } catch (err) {
      setForecastResult(null);
      setForecastError(`HTTP ${err.status || 'ERR'} — ${err.message}`);
    } finally {
      setForecastLoading(false);
    }
  }

  async function runManualAndExplain(overrideFeatures = null) {
    setManualLoading(true);
    setManualError(null);
    setExplanation(null);
    try {
      const payload = overrideFeatures ||
        Object.fromEntries(
          Object.entries(features).map(([k, v]) => [k, Number(v)])
        );
      const pred = await createPrediction(target, Number(manualHorizon), payload);
      setManualResult(pred);
      const exp = await getPredictionExplanation(pred.prediction_id);
      setExplanation(exp);
    } catch (err) {
      setManualResult(null);
      setManualError(`HTTP ${err.status || 'ERR'} — ${err.message}`);
    } finally {
      setManualLoading(false);
    }
  }

  const recentHistory = historySeries
    .slice(-16)
    .map((pt) => ({ label: pt.periode, value: pt.valeur }));

  const forecastPoints = (forecastResult?.forecasts || []).map((f) => ({
    label: f.target_period,
    value: f.prediction,
    meta: `${f.selected_model} v${f.model_version}`,
  }));

  const shapEntries = Object.entries(explanation?.global_shap?.importance || {});
  const maxShap = Math.max(...shapEntries.map(([, v]) => Math.abs(v)), 1);
  const limeWeights = explanation?.local_lime?.lime_weights || [];
  const maxLime = Math.max(...limeWeights.map((w) => Math.abs(w.weight)), 1);

  return (
    <div>
      <div className="page-header">
        <h1>Prévisions &amp; Explicabilité (SHAP / LIME)</h1>
        <p>
          Prévisions multi-horizons servies directement depuis les modèles MLflow du
          Registry et explications SHAP/LIME associées.
        </p>
      </div>

      <div className="card">
        <h2 className="card-title">1. Prévision ancrée multi-horizons (POST /api/v1/forecast)</h2>
        <div className="toolbar">
          <div className="field">
            <label htmlFor="forecast-target">Cible</label>
            <select
              id="forecast-target"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
            >
              {TARGETS.map((t) => (
                <option key={t.key} value={t.key}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label>Horizons (trimestres)</label>
            <div className="chip-group">
              {activeTarget.horizons.map((h) => (
                <button
                  key={h}
                  type="button"
                  className={`chip ${horizons.includes(h) ? 'selected' : ''}`}
                  onClick={() => toggleHorizon(h)}
                >
                  h{h}
                </button>
              ))}
            </div>
          </div>

          <button
            type="button"
            className="btn btn-primary"
            disabled={forecastLoading || horizons.length === 0}
            onClick={() => runForecast()}
          >
            {forecastLoading ? 'Calcul en cours...' : 'Exécuter la prévision'}
          </button>

          {target === 'plaintes_particuliers' && (
            <button
              type="button"
              className="btn btn-danger-outline"
              onClick={() => runForecast([8])}
            >
              Tester h8 refusé (404)
            </button>
          )}
        </div>

        {forecastError && (
          <div className="banner banner-error" role="alert">
            <strong>Erreur API :</strong> {forecastError}
          </div>
        )}

        {forecastResult && (
          <>
            <div className="banner banner-info">
              <strong>Ancrage :</strong> {forecastResult.anchor_period} •{' '}
              <strong>Dernière valeur observée :</strong>{' '}
              {forecastResult.last_observed_value?.toLocaleString('fr-FR')} ({forecastResult.unit})
            </div>

            <div className="banner banner-warn">
              <strong>Note de fiabilité :</strong> {forecastResult.reliability_note}
            </div>

            <SeriesChart
              title={`Prévision ${activeTarget.label}`}
              history={recentHistory}
              forecasts={forecastPoints}
              unit={forecastResult.unit}
            />

            <div className="forecast-cards">
              {forecastResult.forecasts.map((f) => (
                <div key={f.horizon} className="forecast-point">
                  <div className="forecast-period">
                    h{f.horizon} → {f.target_period}
                  </div>
                  <div className="forecast-val">
                    {f.prediction.toLocaleString('fr-FR', { maximumFractionDigits: 2 })}
                  </div>
                  <div className="kpi-sub">
                    Modèle : <strong>{f.selected_model}</strong> (Registry v{f.model_version})
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>

      <div className="card">
        <h2 className="card-title">
          2. Prédiction manuelle &amp; Explication SHAP / LIME (/api/v1/predictions)
        </h2>

        <div className="toolbar">
          <div className="field">
            <label htmlFor="manual-horizon">Horizon</label>
            <select
              id="manual-horizon"
              value={manualHorizon}
              onChange={(e) => setManualHorizon(Number(e.target.value))}
            >
              {activeTarget.horizons.map((h) => (
                <option key={h} value={h}>
                  h{h}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              const anchor = buildAnchorFeaturesFromSeries(historySeries);
              if (anchor) setFeatures(anchor);
            }}
          >
            Pré-remplir depuis la série ANRT
          </button>

          <button
            type="button"
            className="btn btn-primary"
            disabled={manualLoading}
            onClick={() => runManualAndExplain()}
          >
            {manualLoading ? 'Calcul...' : 'Prédire & expliquer (SHAP/LIME)'}
          </button>

          <button
            type="button"
            className="btn btn-danger-outline"
            onClick={() => runManualAndExplain({ t: 106 })}
          >
            Tester features manquantes (422)
          </button>
        </div>

        <div className="features-grid">
          {FEATURE_KEYS.map((fk) => (
            <div key={fk} className="field">
              <label htmlFor={`feat-${fk}`}>{fk}</label>
              <input
                id={`feat-${fk}`}
                type="number"
                step="any"
                value={features[fk] ?? ''}
                onChange={(e) =>
                  setFeatures((prev) => ({ ...prev, [fk]: e.target.value }))
                }
              />
            </div>
          ))}
        </div>

        {manualError && (
          <div className="banner banner-error" role="alert">
            <strong>Validation / Erreur API :</strong> {manualError}
          </div>
        )}

        {manualResult && (
          <div className="banner banner-info">
            <strong>Prédiction ID :</strong> <code>{manualResult.prediction_id}</code> •{' '}
            <strong>Valeur :</strong>{' '}
            {manualResult.prediction.toLocaleString('fr-FR', { maximumFractionDigits: 2 })} •{' '}
            <strong>Modèle :</strong> {manualResult.model_name} v{manualResult.model_version} (
            {manualResult.selected_model})
          </div>
        )}

        {explanation && (
          <div>
            <div className="banner banner-warn">
              <strong>Avertissement :</strong> {explanation.disclaimer}
            </div>

            <div className="explain-grid">
              <div className="card">
                <h3 className="card-title">
                  SHAP Global ({explanation.global_shap?.explainer_kind || 'explainer'})
                </h3>
                {shapEntries.map(([feat, val]) => (
                  <div key={feat} className="bar-row">
                    <span>{feat}</span>
                    <div className="bar-track">
                      <div
                        className="bar-fill"
                        style={{ width: `${(Math.abs(val) / maxShap) * 100}%` }}
                      />
                    </div>
                    <span>{Number(val).toFixed(2)}</span>
                  </div>
                ))}
              </div>

              <div className="card">
                <h3 className="card-title">
                  LIME Local ({explanation.local_lime?.period || 'dernier point'})
                </h3>
                {limeWeights.map((item) => (
                  <div key={item.feature} className="bar-row">
                    <span>{item.feature}</span>
                    <div className="bar-track">
                      <div
                        className={`bar-fill ${item.weight < 0 ? 'neg' : ''}`}
                        style={{ width: `${(Math.abs(item.weight) / maxLime) * 100}%` }}
                      />
                    </div>
                    <span>
                      {item.sign} {Math.abs(Number(item.weight)).toFixed(2)}
                    </span>
                  </div>
                ))}
                {explanation.local_lime?.note && (
                  <div className="kpi-sub">{explanation.local_lime.note}</div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
