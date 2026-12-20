/**
 * TelecomPulse Morocco — API Service
 * Communicates with the FastAPI backend.
 *
 * IMPORTANT — Physical device vs emulator:
 *   - Android Emulator:  http://10.0.2.2:8000
 *   - iOS Simulator:     http://localhost:8000
 *   - Physical device:   http://<your-computer-lan-ip>:8000
 *     (e.g. http://192.168.1.136:8000)
 *
 * Set API_BASE_URL via environment variable or edit the default below.
 */

import axios from 'axios';

const DEFAULT_BASE_URL = 'http://localhost:8000';

const getBaseUrl = () => {
  if (process.env.EXPO_PUBLIC_API_BASE_URL) {
    return process.env.EXPO_PUBLIC_API_BASE_URL;
  }
  return DEFAULT_BASE_URL;
};

const api = axios.create({
  baseURL: getBaseUrl(),
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request logger
api.interceptors.request.use(
  (config) => {
    console.log(`[API] ${config.method?.toUpperCase()} ${config.baseURL}${config.url}`);
    return config;
  },
  (error) => Promise.reject(error)
);

// Response error handler
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      console.error(`[API Error] ${error.response.status} ${error.response.statusText}`);
    } else if (error.request) {
      console.error('[API Error] No response received — check backend URL and connection');
    } else {
      console.error('[API Error]', error.message);
    }
    return Promise.reject(error);
  }
);

export const API_BASE_URL = getBaseUrl();

export default api;

export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export const listDatasets = async () => {
  const response = await api.get('/api/v1/datasets');
  return response.data;
};

export const listModels = async () => {
  const response = await api.get('/api/v1/models');
  return response.data;
};

export const getModelVersion = async (name, version) => {
  const response = await api.get(`/api/v1/models/${name}/versions/${version}`);
  return response.data;
};

export const listExperiments = async () => {
  const response = await api.get('/api/v1/experiments');
  return response.data;
};

export const listMetrics = async () => {
  const response = await api.get('/api/v1/metrics');
  return response.data;
};

export const createPrediction = async (payload) => {
  const response = await api.post('/api/v1/predictions', payload);
  return response.data;
};

export const getPredictionExplanation = async (predictionId) => {
  const response = await api.get(`/api/v1/predictions/${predictionId}/explanation`);
  return response.data;
};
