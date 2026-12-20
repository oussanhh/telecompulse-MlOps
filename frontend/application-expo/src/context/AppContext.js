/**
 * TelecomPulse Morocco — Global State Context
 * Manages: datasets, models, experiments, metrics, predictions, explanations
 */

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import * as api from '../services/api';

const AppContext = createContext(null);

export const AppProvider = ({ children }) => {
  const [datasets, setDatasets] = useState([]);
  const [models, setModels] = useState([]);
  const [experiments, setExperiments] = useState(null);
  const [metrics, setMetrics] = useState([]);
  const [prediction, setPrediction] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [apiStatus, setApiStatus] = useState('unknown');

  const setAppError = useCallback((msg) => {
    setError(msg);
    setLoading(false);
  }, []);

  const loadHealth = useCallback(async () => {
    try {
      setLoading(true);
      const data = await api.healthCheck();
      setApiStatus(data.status);
    } catch (err) {
      setApiStatus('offline');
      setAppError('Backend API is not reachable. Check your connection and API_BASE_URL.');
    } finally {
      setLoading(false);
    }
  }, [setAppError]);

  const loadDatasets = useCallback(async () => {
    try {
      setLoading(true);
      const data = await api.listDatasets();
      setDatasets(data.datasets || []);
    } catch (err) {
      setAppError('Failed to load datasets');
    } finally {
      setLoading(false);
    }
  }, [setAppError]);

  const loadModels = useCallback(async () => {
    try {
      setLoading(true);
      const data = await api.listModels();
      setModels(data.models || []);
    } catch (err) {
      setAppError('Failed to load models');
    } finally {
      setLoading(false);
    }
  }, [setAppError]);

  const loadExperiments = useCallback(async () => {
    try {
      setLoading(true);
      const data = await api.listExperiments();
      setExperiments(data);
    } catch (err) {
      setAppError('Failed to load experiments');
    } finally {
      setLoading(false);
    }
  }, [setAppError]);

  const loadMetrics = useCallback(async () => {
    try {
      setLoading(true);
      const data = await api.listMetrics();
      setMetrics(data.metrics || []);
    } catch (err) {
      setAppError('Failed to load metrics');
    } finally {
      setLoading(false);
    }
  }, [setAppError]);

  const runPrediction = useCallback(async (payload) => {
    try {
      setLoading(true);
      setError(null);
      const result = await api.createPrediction(payload);
      setPrediction(result);
      return result;
    } catch (err) {
      setAppError(err.response?.data?.detail || 'Prediction failed');
      return null;
    } finally {
      setLoading(false);
    }
  }, [setAppError]);

  const loadExplanation = useCallback(async (predictionId) => {
    try {
      setLoading(true);
      const result = await api.getPredictionExplanation(predictionId);
      setExplanation(result);
      return result;
    } catch (err) {
      setAppError('Failed to load explanation');
      return null;
    } finally {
      setLoading(false);
    }
  }, [setAppError]);

  const clearPrediction = useCallback(() => {
    setPrediction(null);
    setExplanation(null);
  }, []);

  useEffect(() => {
    loadHealth();
    loadDatasets();
    loadModels();
    loadExperiments();
    loadMetrics();
  }, [loadHealth, loadDatasets, loadModels, loadExperiments, loadMetrics]);

  return (
    <AppContext.Provider
      value={{
        datasets,
        models,
        experiments,
        metrics,
        prediction,
        explanation,
        loading,
        error,
        apiStatus,
        runPrediction,
        loadExplanation,
        clearPrediction,
        refresh: () => {
          loadHealth();
          loadDatasets();
          loadModels();
          loadExperiments();
          loadMetrics();
        },
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};
