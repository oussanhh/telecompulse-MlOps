import React, { useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import DashboardPage from './pages/DashboardPage';
import IndicatorsPage from './pages/IndicatorsPage';
import QosPage from './pages/QosPage';
import ForecastPage from './pages/ForecastPage';
import ModelsPage from './pages/ModelsPage';
import { getHealth } from './services/api';

export function AppRoutes({ health, onRefresh }) {
  return (
    <Layout health={health} onRefresh={onRefresh}>
      <Routes>
        <Route path="/" element={<DashboardPage health={health} />} />
        <Route path="/indicators" element={<IndicatorsPage />} />
        <Route path="/qos" element={<QosPage />} />
        <Route path="/forecast" element={<ForecastPage />} />
        <Route path="/models" element={<ModelsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}

export default function App() {
  const [health, setHealth] = useState(null);

  const refreshHealth = useCallback(async () => {
    try {
      const res = await getHealth();
      setHealth(res);
    } catch {
      setHealth({ status: 'unreachable', mlflow_registry: 'unreachable' });
    }
  }, []);

  useEffect(() => {
    refreshHealth();
  }, [refreshHealth]);

  return (
    <BrowserRouter>
      <AppRoutes health={health} onRefresh={refreshHealth} />
    </BrowserRouter>
  );
}
