/**
 * TelecomPulse Morocco — Pipelines Screen
 * Prefect pipeline status and triggers.
 */

import React from 'react';
import { View, Text, ScrollView, StyleSheet, ActivityIndicator, TouchableOpacity } from 'react-native';
import { useApp } from '../context/AppContext';

export default function PipelinesScreen() {
  const { loading, apiStatus } = useApp();
  if (loading) {
    return <View style={styles.center}><ActivityIndicator size="large" color="#1a2332" /></View>;
  }
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Pipelines</Text>
        <Text style={styles.headerSubtitle}>Orchestrateur Prefect — DonnÃ©es et ML</Text>
      </View>
      <View style={styles.pipelineCard}>
        <Text style={styles.pipelineTitle}>Pipeline de donnÃ©es</Text>
        <Text style={styles.pipelineDesc}>
          Chargement â†’ Validation â†’ Nettoyage â†’ Transformation â†' Versionnement DVC
        </Text>
        <TouchableOpacity style={styles.triggerButton} onPress={() => {}}>
          <Text style={styles.triggerText}>DÃ©clencher le pipeline (via Prefect)</Text>
        </TouchableOpacity>
      </View>
      <View style={styles.pipelineCard}>
        <Text style={styles.pipelineTitle}>Pipeline ML</Text>
        <Text style={styles.pipelineDesc}>
          EntraÃ®nement â†’ Optimisation FLAML â€™ Évaluation â†’ Enregistrement MLflow Registry
        </Text>
        <TouchableOpacity style={styles.triggerButton} onPress={() => {}}>
          <Text style={styles.triggerText}>DÃ©clencher lâ€™entraÃ®nement (via Prefect)</Text>
        </TouchableOpacity>
      </View>
      <View style={styles.statusBar}>
        <Text style={styles.statusLabel}>Prefect Server:</Text>
        <Text style={[styles.statusValue, apiStatus === 'ok' ? styles.statusOk : styles.statusOff]}>
          {apiStatus === 'ok' ? 'Disponible' : 'Hors ligne'}
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f4f6f9' },
  header: { padding: 16, paddingBottom: 8 },
  headerTitle: { fontSize: 22, fontWeight: '700', color: '#1a2332' },
  headerSubtitle: { fontSize: 13, color: '#6b7a8d', marginTop: 4 },
  pipelineCard: { backgroundColor: '#fff', borderRadius: 12, padding: 16, margin: 16, elevation: 2 },
  pipelineTitle: { fontSize: 16, fontWeight: '600', color: '#1a2332', marginBottom: 6 },
  pipelineDesc: { fontSize: 13, color: '#6b7a8d', marginBottom: 12 },
  triggerButton: { backgroundColor: '#1a2332', borderRadius: 8, padding: 12, alignItems: 'center' },
  triggerText: { color: '#fff', fontSize: 13, fontWeight: '600' },
  statusBar: { backgroundColor: '#fff', borderRadius: 12, padding: 14, flexDirection: 'row', justifyContent: 'space-between', margin: 16, elevation: 1 },
  statusLabel: { fontSize: 13, color: '#6b7a8d' },
  statusValue: { fontSize: 13, fontWeight: '600' },
  statusOk: { color: '#2e7d32' },
  statusOff: { color: '#c62828' },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
});
