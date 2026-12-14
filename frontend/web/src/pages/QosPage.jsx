import React, { useEffect, useState } from 'react';
import { getQoS } from '../services/api';
import SeriesChart from '../components/SeriesChart';

export default function QosPage() {
  const [qos, setQos] = useState(null);
  const [selectedKey, setSelectedKey] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    getQoS()
      .then((res) => {
        if (!active) return;
        setQos(res);
        setSelectedKey(res.indicators?.[0]?.key || '');
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const activeInd =
    qos?.indicators?.find((ind) => ind.key === selectedKey) || qos?.indicators?.[0];

  const chartPoints = (activeInd?.values || []).map((pt) => ({
    label: String(pt.annee),
    value: pt.valeur,
  }));

  return (
    <div>
      <div className="page-header">
        <h1>Qualité de service (QoS) — ANRT</h1>
        <p>Indicateurs annuels de qualité de service des réseaux mobiles et data.</p>
      </div>

      {error && (
        <div className="banner banner-error" role="alert">
          <strong>Erreur API :</strong> {error}
        </div>
      )}

      {qos && (
        <div className="banner banner-warn">
          <strong>Usage descriptif uniquement :</strong> {qos.usage} — granularité{' '}
          {qos.granularity} ({qos.period}, {qos.n_observations} observations).
        </div>
      )}

      {loading ? (
        <div className="card empty-state">Chargement des données QoS...</div>
      ) : qos ? (
        <>
          <div className="card">
            <div className="toolbar">
              <div className="field">
                <label htmlFor="qos-select">Indicateur QoS</label>
                <select
                  id="qos-select"
                  value={activeInd?.key || ''}
                  onChange={(e) => setSelectedKey(e.target.value)}
                >
                  {qos.indicators.map((ind) => (
                    <option key={ind.key} value={ind.key}>
                      {ind.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {activeInd && (
              <SeriesChart title={activeInd.label} history={chartPoints} />
            )}
          </div>

          <div className="card">
            <h2 className="card-title">Tableau annuel complet (2017–2025)</h2>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Indicateur</th>
                    {(qos.indicators[0]?.values || []).map((v) => (
                      <th key={v.annee}>{v.annee}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {qos.indicators.map((ind) => (
                    <tr key={ind.key}>
                      <td>
                        <strong>{ind.label}</strong>
                      </td>
                      {ind.values.map((v) => (
                        <td key={v.annee}>
                          {v.valeur !== null && v.valeur !== undefined ? v.valeur : '—'}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
