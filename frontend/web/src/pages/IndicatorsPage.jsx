import React, { useEffect, useState } from 'react';
import { getIndicatorSeries, listIndicatorDatasets } from '../services/api';
import SeriesChart from '../components/SeriesChart';

export default function IndicatorsPage() {
  const [catalog, setCatalog] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState('parc_internet');
  const [seriesData, setSeriesData] = useState(null);
  const [selectedIndicator, setSelectedIndicator] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    listIndicatorDatasets()
      .then((res) => {
        if (!active) return;
        const list = res.datasets || [];
        setCatalog(list);
        if (list.length > 0 && !list.some((d) => d.dataset === selectedDataset)) {
          setSelectedDataset(list[0].dataset);
        }
      })
      .catch((err) => {
        if (active) setError(err.message);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!selectedDataset) return;
    let active = true;
    setLoading(true);
    setError(null);
    getIndicatorSeries(selectedDataset)
      .then((res) => {
        if (!active) return;
        setSeriesData(res);
        const firstKey = res.indicators?.[0]?.key || '';
        setSelectedIndicator(firstKey);
      })
      .catch((err) => {
        if (active) {
          setSeriesData(null);
          setError(err.message);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedDataset]);

  const currentSeries =
    seriesData?.indicators?.find((ind) => ind.key === selectedIndicator) ||
    seriesData?.indicators?.[0];

  const chartPoints = (currentSeries?.values || []).map((pt) => ({
    label: pt.periode,
    value: pt.valeur,
  }));

  const recentRows = (currentSeries?.values || []).slice(-12).reverse();

  return (
    <div>
      <div className="page-header">
        <h1>Indicateurs historiques ANRT</h1>
        <p>
          Séries trimestrielles issues des données officielles ANRT (parc Internet,
          parc mobile, plaintes, téléphonie fixe, trafic, portabilité, usage et ARPM).
        </p>
      </div>

      {error && (
        <div className="banner banner-error" role="alert">
          <strong>Erreur API :</strong> {error}
        </div>
      )}

      <div className="card">
        <div className="toolbar">
          <div className="field">
            <label htmlFor="dataset-select">Dataset ANRT</label>
            <select
              id="dataset-select"
              value={selectedDataset}
              onChange={(e) => setSelectedDataset(e.target.value)}
            >
              {catalog.map((d) => (
                <option key={d.dataset} value={d.dataset}>
                  {d.dataset}
                </option>
              ))}
            </select>
          </div>

          {seriesData?.indicators && (
            <div className="field">
              <label htmlFor="indicator-select">Indicateur</label>
              <select
                id="indicator-select"
                value={currentSeries?.key || ''}
                onChange={(e) => setSelectedIndicator(e.target.value)}
              >
                {seriesData.indicators.map((ind) => (
                  <option key={ind.key} value={ind.key}>
                    {ind.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          {seriesData && (
            <div className="kpi-sub">
              Période : <strong>{seriesData.period_start}</strong> →{' '}
              <strong>{seriesData.period_end}</strong> ({seriesData.n_points} trimestres)
            </div>
          )}
        </div>

        {loading ? (
          <div className="empty-state">Chargement des séries...</div>
        ) : currentSeries ? (
          <SeriesChart
            title={currentSeries.label}
            history={chartPoints}
          />
        ) : (
          <div className="empty-state">Aucune série disponible.</div>
        )}
      </div>

      {recentRows.length > 0 && (
        <div className="card">
          <h2 className="card-title">12 derniers trimestres observés</h2>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Période</th>
                  <th>Valeur</th>
                </tr>
              </thead>
              <tbody>
                {recentRows.map((row) => (
                  <tr key={row.periode}>
                    <td>{row.periode}</td>
                    <td>
                      {row.valeur !== null && row.valeur !== undefined
                        ? row.valeur.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
                        : '—'}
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
