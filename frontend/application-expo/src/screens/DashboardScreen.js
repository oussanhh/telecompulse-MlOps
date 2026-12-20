/**
 * TelecomPulse Morocco — Dashboard Screen
 * KPI cards and key telecom indicators from real data.
 */

import React, { useEffect } from 'react';
import {
  View,
  Text,
  FlatList,
  StyleSheet,
  ActivityIndicator,
  RefreshControl,
} from 'react-native';
import { useApp } from '../context/AppContext';

export default function DashboardScreen() {
  const { datasets, models, apiStatus, loading, refresh, error } = useApp();
  const [refreshing, setRefreshing] = useState(false);

  const onRefresh = async () => {
    setRefreshing(true);
    await refresh();
    setRefreshing(false);
  };

  const modelCount = models.length;
  const datasetCount = datasets.length;

  if (loading && datasets.length === 0 && models.length === 0) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#1a2332" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Tableau de bord</Text>
        <Text style={styles.headerSubtitle}>
          Indicateurs et Ã©tat des pipelines MLOps
        </Text>
      </View>

      {/* KPI Cards */}
      <View style={styles.kpiRow}>
        <View style={styles.kpiCard}>
          <Text style={styles.kpiLabel}>Datasets intÃ­grÃ©s</Text>
          <Text style={styles.kpiValue}>{datasetCount}</Text>
        </View>
        <View style={styles.kpiCard}>
          <Text style={styles.kpiLabel}>ModÃ¨les enregistrÃ©s</Text>
          <Text style={styles.kpiValue}>{modelCount}</Text>
        </View>
        <View style={styles.kpiCard}>
          <Text style={styles.kpiLabel}>API Backend</Text>
          <Text style={[styles.kpiValue, apiStatus === 'ok' ? styles.kpiOk : styles.kpiOff]}>
            {apiStatus === 'ok' ? 'En ligne' : 'Hors ligne'}
          </Text>
        </View>
      </View>

      {/* Datasets list */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Datasets ANRT</Text>
        <FlatList
          data={datasets}
          keyExtractor={(item) => item.key}
          renderItem={({ item }) => (
            <View style={styles.datasetRow}>
              <View style={styles.datasetInfo}>
                <Text style={styles.datasetName}>{item.description || item.key}</Text>
                <Text style={styles.datasetMeta}>
                  {item.rows} lignes Ã  {item.columns} colonnes
                </Text>
              </View>
              <View style={styles.datasetBadge}>
                <Text style={styles.datasetStatus}>{item.status}</Text>
              </View>
            </View>
          )}
          ListEmptyComponent={
            <Text style={styles.emptyText}>Aucun dataset disponible</Text>
          }
          refreshControl={
            <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
          }
        </FlatList>
      </View>

      {error && (
        <View style={styles.errorBanner}>
          <Text style={styles.errorText}>{error}</Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f4f6f9',
  },
  header: {
    padding: 16,
    paddingBottom: 8,
  },
  headerTitle: {
    fontSize: 22,
    fontWeight: '700',
    color: '#1a2332',
  },
  headerSubtitle: {
    fontSize: 13,
    color: '#6b7a8d',
    marginTop: 4,
  },
  kpiRow: {
    flexDirection: 'row',
    gap: 12,
    paddingHorizontal: 16,
    marginBottom: 16,
  },
  kpiCard: {
    flex: 1,
    backgroundColor: '#ffffff',
    borderRadius: 12,
    padding: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 2,
  },
  kpiLabel: {
    fontSize: 12,
    color: '#6b7a8d',
    marginBottom: 6,
  },
  kpiValue: {
    fontSize: 24,
    fontWeight: '700',
    color: '#1a2332',
  },
  kpiOk: {
    color: '#2e7d32',
  },
  kpiOff: {
    color: '#c62828',
  },
  section: {
    paddingHorizontal: 16,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1a2332',
    marginBottom: 12,
  },
  datasetRow: {
    backgroundColor: '#ffffff',
    borderRadius: 12,
    padding: 14,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.06,
    shadowRadius: 4,
    elevation: 1,
  },
  datasetInfo: {
    flex: 1,
  },
  datasetName: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1a2332',
  },
  datasetMeta: {
    fontSize: 12,
    color: '#6b7a8d',
    marginTop: 2,
  },
  datasetBadge: {
    backgroundColor: '#eef2f7',
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 8,
  },
  datasetStatus: {
    fontSize: 11,
    fontWeight: '600',
    color: '#1a2332',
    textTransform: 'uppercase',
  },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyText: {
    color: '#9a9a9a',
    fontSize: 14,
    textAlign: 'center',
    marginTop: 24,
  },
  errorBanner: {
    backgroundColor: '#fdecea',
    borderLeftWidth: 4,
    borderLeftColor: '#c62828',
    padding: 12,
    margin: 16,
    borderRadius: 4,
  },
  errorText: {
    color: '#c62828',
    fontSize: 13,
  },
});
