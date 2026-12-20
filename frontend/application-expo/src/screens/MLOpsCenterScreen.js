/**
 * TelecomPulse Morocco — MLOps Center Screen
 */

import React from 'react';
import { View, Text, ScrollView, StyleSheet, ActivityIndicator, FlatList } from 'react-native';
import { useApp } from '../context/AppContext';

export default function MLOpsCenterScreen() {
  const { experiments, metrics, loading, apiStatus } = useApp();
  if (loading) {
    return <View style={styles.center}><ActivityIndicator size="large" color="#1a2332" /></View>;
  }
  const runCount = experiments?.runs?.length || 0;
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>MLOps Center</Text>
        <Text style={styles.headerSubtitle}>Suivi des expÃ©riences MLflow</Text>
      </View>
      <View style={styles.kpiRow}>
        <View style={styles.kpiCard}><Text style={styles.kpiLabel}>ExpÃ©riences</Text><Text style={styles.kpiValue}>{experiments?.experiment_id ? 1 : 0}</Text></View>
        <View style={styles.kpiCard}><Text style={styles.kpiLabel}>Runs MLflow</Text><Text style={styles.kpiValue}>{runCount}</Text></View>
        <View style={styles.kpiCard}><Text style={styles.kpiLabel}>Comparaisons</Text><Text style={styles.kpiValue}>{metrics.length}</Text></View>
      </View>
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>DerniÃ¨res expÃ©riences</Text>
        <FlatList
          data={experiments?.runs || []}
          keyExtractor={(item) => item.run_id}
          renderItem={({ item }) => (
            <View style={styles.runRow}>
              <Text style={styles.runName}>{item.run_name || item.run_id.substring(0, 8)}</Text>
              <Text style={styles.runMeta}>{item.status}</Text>
            </View>
          )}
          ListEmptyComponent={<Text style={styles.emptyText}>Aucune exÃ©cution trouvÃ©e</Text>}
        </FlatList>
      </View>
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>MÃ©triques (sÃ©lectionnÃ©es)</Text>
        <FlatList
          data={metrics.filter(m => m.selected_by_val)}
          keyExtractor={(item, idx) => idx.toString()}
          renderItem={({ item }) => (
            <View style={styles.metricRow}>
              <Text style={styles.metricName}>{item.target} h{item.horizon} â€¢ {item.model}</Text>
              <Text style={styles.metricValue}>MAE: {(item.test_metrics?.mae || 0).toFixed(2)}</Text>
            </View>
          )}
          ListEmptyComponent={<Text style={styles.emptyText}>Aucune mÃ©trique sÃ©lectionnÃ©e</Text>}
        </FlatList>
      </View>
      <View style={styles.statusBar}>
        <Text style={styles.statusLabel}>API:</Text>
        <Text style={[styles.statusValue, apiStatus === 'ok' ? styles.statusOk : styles.statusOff]}>{apiStatus === 'ok' ? 'En ligne' : 'Hors ligne'}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f4f6f9' },
  header: { padding: 16, paddingBottom: 8 },
  headerTitle: { fontSize: 22, fontWeight: '700', color: '#1a2332' },
  headerSubtitle: { fontSize: 13, color: '#6b7a8d', marginTop: 4 },
  kpiRow: { flexDirection: 'row', gap: 12, paddingHorizontal: 16, marginBottom: 16 },
  kpiCard: { flex: 1, backgroundColor: '#fff', borderRadius: 12, padding: 16, elevation: 2 },
  kpiLabel: { fontSize: 12, color: '#6b7a8d', marginBottom: 6 },
  kpiValue: { fontSize: 24, fontWeight: '700', color: '#1a2332' },
  section: { paddingHorizontal: 16 },
  sectionTitle: { fontSize: 16, fontWeight: '600', color: '#1a2332', marginBottom: 12 },
  runRow: { backgroundColor: '#fff', borderRadius: 12, padding: 14, flexDirection: 'row', justifyContent: 'space-between', marginBottom: 8, elevation: 1 },
  runName: { fontSize: 14, fontWeight: '600', color: '#1a2332' },
  runMeta: { fontSize: 12, color: '#6b7a8d' },
  metricRow: { backgroundColor: '#fff', borderRadius: 12, padding: 14, flexDirection: 'row', justifyContent: 'space-between', marginBottom: 8, elevation: 1 },
  metricName: { fontSize: 13, fontWeight: '600', color: '#1a2332' },
  metricValue: { fontSize: 13, fontWeight: '600', color: '#2e7d32' },
  emptyText: { color: '#9a9a9a', fontSize: 13, textAlign: 'center', marginTop: 24 },
  statusBar: { backgroundColor: '#fff', borderRadius: 12, padding: 14, flexDirection: 'row', justifyContent: 'space-between', margin: 16, elevation: 1 },
  statusLabel: { fontSize: 13, color: '#6b7a8d' },
  statusValue: { fontSize: 13, fontWeight: '600' },
  statusOk: { color: '#2e7d32' },
  statusOff: { color: '#c62828' },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
});
