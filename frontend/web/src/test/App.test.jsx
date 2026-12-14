import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AppRoutes } from '../App';

function jsonResponse(body, status = 200) {
  return Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    })
  );
}

describe('TelecomPulse Web Frontend', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('1. renders dashboard KPIs, datasets, and loading state', async () => {
    let resolveDatasets;
    const datasetsPromise = new Promise((resolve) => {
      resolveDatasets = resolve;
    });

    vi.stubGlobal(
      'fetch',
      vi.fn((url) => {
        if (url.endsWith('/api/v1/datasets')) return datasetsPromise;
        if (url.endsWith('/api/v1/models')) {
          return jsonResponse({ count: 1, models: [{ name: 'telecompulse-parc_internet-h1' }] });
        }
        if (url.endsWith('/api/v1/experiments')) {
          return jsonResponse({ count: 502, runs: [] });
        }
        return jsonResponse({ count: 77, metrics: [] });
      })
    );

    render(
      <MemoryRouter initialEntries={['/']}>
        <AppRoutes health={{ status: 'ok', mlflow_registry: 'reachable' }} />
      </MemoryRouter>
    );

    // Loading state visible while datasets request is pending
    expect(screen.getByText('Chargement des datasets...')).toBeInTheDocument();

    resolveDatasets(
      new Response(
        JSON.stringify({
          count: 1,
          datasets: [
            {
              key: 'parc_internet',
              file: 'parc_internet.xlsx',
              source_url: 'https://data.gov.ma',
              producer: 'ANRT',
              description: 'Parc Internet global',
              status: 'OK',
              rows: 83,
              columns: 18,
            },
          ],
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      )
    );

    await waitFor(() => {
      expect(screen.getByText('Parc Internet global')).toBeInTheDocument();
    });
    expect(screen.getByText('API : En ligne')).toBeInTheDocument();
    expect(screen.getByText('Registry : Connecté')).toBeInTheDocument();
  });

  it('2. navigates to Indicators page and renders ANRT series', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url) => {
        if (url.endsWith('/api/v1/datasets')) return jsonResponse({ count: 0, datasets: [] });
        if (url.endsWith('/api/v1/models')) return jsonResponse({ count: 0, models: [] });
        if (url.endsWith('/api/v1/experiments')) return jsonResponse({ count: 0, runs: [] });
        if (url.endsWith('/api/v1/metrics')) return jsonResponse({ count: 0, metrics: [] });
        if (url.endsWith('/api/v1/indicators')) {
          return jsonResponse({
            datasets: [{ dataset: 'parc_internet', indicators: ['parc_internet_global'] }],
          });
        }
        if (url.endsWith('/api/v1/indicators/parc_internet')) {
          return jsonResponse({
            dataset: 'parc_internet',
            period_start: 'T1-2006',
            period_end: 'T3-2026',
            n_points: 2,
            indicators: [
              {
                key: 'parc_internet_global',
                label: 'Parc Internet global (milliers)',
                values: [
                  { periode: 'T2-2026', valeur: 43000 },
                  { periode: 'T3-2026', valeur: 44306 },
                ],
              },
            ],
          });
        }
        return jsonResponse({});
      })
    );

    render(
      <MemoryRouter initialEntries={['/']}>
        <AppRoutes health={{ status: 'ok', mlflow_registry: 'reachable' }} />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('link', { name: 'Indicateurs ANRT' }));

    await waitFor(() => {
      expect(screen.getByText('Indicateurs historiques ANRT')).toBeInTheDocument();
      expect(screen.getAllByText('T3-2026').length).toBeGreaterThanOrEqual(1);
    });
  });

  it('3. renders QoS descriptive page and handles API errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => jsonResponse({ detail: 'Service temporairement indisponible' }, 503))
    );

    render(
      <MemoryRouter initialEntries={['/qos']}>
        <AppRoutes health={{ status: 'ok', mlflow_registry: 'reachable' }} />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(
        'Service temporairement indisponible'
      );
    });

    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        jsonResponse({
          granularity: 'annuelle',
          period: '2017-2025',
          n_observations: 9,
          usage: 'descriptif uniquement — aucun modèle prédictif sur QoS',
          indicators: [
            {
              key: 'debit_download_national',
              label: 'Débit moyen Download (Mb/s)',
              values: [
                { annee: 2024, valeur: 41.2 },
                { annee: 2025, valeur: 48.5 },
              ],
            },
          ],
        })
      )
    );

    render(
      <MemoryRouter initialEntries={['/qos']}>
        <AppRoutes health={{ status: 'ok', mlflow_registry: 'reachable' }} />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Usage descriptif uniquement/i)).toBeInTheDocument();
      expect(screen.getByText('Tableau annuel complet (2017–2025)')).toBeInTheDocument();
    });
  });

  it('4. renders Models & MLOps page and loads model version detail', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url) => {
        if (url.endsWith('/api/v1/models')) {
          return jsonResponse({
            count: 1,
            models: [
              {
                name: 'telecompulse-parc_internet-h1',
                version: '7',
                stage: 'None',
                selected_model: 'ridge',
              },
            ],
          });
        }
        if (url.endsWith('/api/v1/models/telecompulse-parc_internet-h1/versions/7')) {
          return jsonResponse({
            name: 'telecompulse-parc_internet-h1',
            version: '7',
            stage: 'None',
            run_id: 'run-abc-123',
            metrics: { val_mae: 842.5 },
            params: { alpha: '1.0' },
            tags: { selected_model: 'ridge' },
          });
        }
        if (url.endsWith('/api/v1/metrics')) {
          return jsonResponse({
            count: 1,
            metrics: [
              {
                target: 'parc_internet',
                horizon: 1,
                model: 'ridge',
                val_metrics: { mae: 842.5 },
                test_metrics: { mae: 1948.87, rmse: 2162.39, smape: 4.59 },
                selected_by_val: true,
              },
            ],
          });
        }
        if (url.endsWith('/api/v1/experiments')) {
          return jsonResponse({
            experiment: { name: 'telecompulse-morocco' },
            count: 1,
            runs: [{ run_id: 'run-abc-123', run_name: 'parc_internet_h1_ridge', status: 'FINISHED' }],
          });
        }
        return jsonResponse({});
      })
    );

    render(
      <MemoryRouter initialEntries={['/models']}>
        <AppRoutes health={{ status: 'ok', mlflow_registry: 'reachable' }} />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('telecompulse-parc_internet-h1')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Détails' }));

    await waitFor(() => {
      expect(
        screen.getByText('Détails Registry : telecompulse-parc_internet-h1 (v7)')
      ).toBeInTheDocument();
    });
  });

  it('5. renders Forecast form, runs forecast, displays SHAP/LIME explanation, and handles API errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url, opts) => {
        if (url.endsWith('/api/v1/indicators/parc_internet')) {
          const vals = Array.from({ length: 10 }, (_, idx) => ({
            periode: `T${(idx % 4) + 1}-${2024 + Math.floor(idx / 4)}`,
            valeur: 40000 + idx * 450,
          }));
          return jsonResponse({
            dataset: 'parc_internet',
            period_start: vals[0].periode,
            period_end: vals[vals.length - 1].periode,
            n_points: vals.length,
            indicators: [{ key: 'parc_internet_global', label: 'Parc Internet', values: vals }],
          });
        }
        if (url.endsWith('/api/v1/forecast')) {
          const body = JSON.parse(opts.body);
          if (body.target === 'plaintes_particuliers' && body.horizons.includes(8)) {
            return jsonResponse({ detail: 'Aucun modèle disponible pour horizon h8' }, 404);
          }
          return jsonResponse({
            target: 'parc_internet',
            anchor_period: 'T3-2026',
            last_observed_value: 44306,
            unit: "milliers d'abonnés",
            reliability_note: 'Prévision dans l’horizon évalué.',
            forecasts: [
              {
                horizon: 1,
                target_period: 'T4-2026',
                prediction: 45819.76,
                model_version: '7',
                selected_model: 'ridge',
              },
            ],
          });
        }
        if (url.endsWith('/api/v1/predictions')) {
          return jsonResponse({
            prediction_id: 'pred-uuid-1',
            target: 'parc_internet',
            horizon: 1,
            prediction: 46344.58,
            model_name: 'telecompulse-parc_internet-h1',
            model_version: '7',
            selected_model: 'ridge',
          });
        }
        if (url.endsWith('/api/v1/predictions/pred-uuid-1/explanation')) {
          return jsonResponse({
            prediction_id: 'pred-uuid-1',
            target: 'parc_internet',
            horizon: 1,
            disclaimer: 'SHAP/LIME attributions are statistical associations, NOT causal effects.',
            global_shap: {
              explainer_kind: 'linear',
              importance: { y_lag_1: 7330.65 },
            },
            local_lime: {
              period: 'T2-2026',
              lime_weights: [{ feature: 'y_lag_1', weight: 2768.27, sign: '+' }],
              note: 'LIME surrogate local weights',
            },
          });
        }
        return jsonResponse({});
      })
    );

    render(
      <MemoryRouter initialEntries={['/forecast']}>
        <AppRoutes health={{ status: 'ok', mlflow_registry: 'reachable' }} />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByLabelText('Cible')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Exécuter la prévision' }));

    await waitFor(() => {
      expect(screen.getByText(/h1 → T4-2026/)).toBeInTheDocument();
      expect(screen.getByText(/Registry v7/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Prédire & expliquer (SHAP/LIME)' }));

    await waitFor(() => {
      expect(screen.getByText(/pred-uuid-1/)).toBeInTheDocument();
      expect(screen.getByText(/NOT causal effects/)).toBeInTheDocument();
      expect(screen.getByText(/SHAP Global \(linear\)/)).toBeInTheDocument();
    });

    // Test API error path (switching to plaintes_particuliers and requesting refused h8)
    fireEvent.change(screen.getByLabelText('Cible'), {
      target: { value: 'plaintes_particuliers' },
    });
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Tester h8 refusé (404)' })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole('button', { name: 'Tester h8 refusé (404)' }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('HTTP 404');
    });
  });
});
