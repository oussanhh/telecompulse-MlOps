/**
 * TelecomPulse Morocco — Web API Client
 * Uses relative URLs (/health, /api/v1/...) by default so Nginx (production)
 * or Vite dev proxy handles routing without hardcoded localhost or CORS issues.
 */

const RAW_BASE = import.meta.env.VITE_API_BASE_URL ?? '';
export const API_ORIGIN = RAW_BASE.replace(/\/+$/, '');
export const API_V1_PREFIX = '/api/v1';

export class ApiError extends Error {
  constructor(status, message, payload = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
  }
}

function formatErrorDetail(detail, fallback) {
  if (!detail) return fallback;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const loc = Array.isArray(item.loc) ? item.loc.join('.') : '';
        return loc ? `${loc}: ${item.msg}` : item.msg || JSON.stringify(item);
      })
      .join(' | ');
  }
  return JSON.stringify(detail);
}

async function request(path, options = {}) {
  const url = `${API_ORIGIN}${path}`;
  let response;
  try {
    response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch (networkErr) {
    throw new ApiError(0, `API inaccessible (${networkErr.message || 'erreur réseau'})`);
  }

  let data = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const fallback = `Erreur HTTP ${response.status} ${response.statusText}`.trim();
    const message = formatErrorDetail(data?.detail, fallback);
    throw new ApiError(response.status, message, data);
  }

  return data;
}

export function getHealth() {
  return request('/health');
}

export function listDatasets() {
  return request(`${API_V1_PREFIX}/datasets`);
}

export function listIndicatorDatasets() {
  return request(`${API_V1_PREFIX}/indicators`);
}

export function getIndicatorSeries(dataset) {
  return request(`${API_V1_PREFIX}/indicators/${encodeURIComponent(dataset)}`);
}

export function getQoS() {
  return request(`${API_V1_PREFIX}/indicators/qos`);
}

export function listModels() {
  return request(`${API_V1_PREFIX}/models`);
}

export function getModelVersion(name, version) {
  return request(
    `${API_V1_PREFIX}/models/${encodeURIComponent(name)}/versions/${encodeURIComponent(version)}`
  );
}

export function getExperiments() {
  return request(`${API_V1_PREFIX}/experiments`);
}

export function getMetrics() {
  return request(`${API_V1_PREFIX}/metrics`);
}

export function createForecast(target, horizons) {
  return request(`${API_V1_PREFIX}/forecast`, {
    method: 'POST',
    body: JSON.stringify({ target, horizons }),
  });
}

export function createPrediction(target, horizon, features) {
  return request(`${API_V1_PREFIX}/predictions`, {
    method: 'POST',
    body: JSON.stringify({ target, horizon, features }),
  });
}

export function getPredictionExplanation(predictionId) {
  return request(
    `${API_V1_PREFIX}/predictions/${encodeURIComponent(predictionId)}/explanation`
  );
}
