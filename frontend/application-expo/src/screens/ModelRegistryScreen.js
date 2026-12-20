/**
 * TelecomPulse Morocco — Model Registry Screen
 * Registered models from MLflow Model Registry.
 */

import React from 'react';
import { View, Text, ScrollView, StyleSheet, ActivityIndicator, FlatList } from 'react-native';
import { useApp } from '../context/AppContext';

export default function ModelRegistryScreen() {
  const { models, loading } = useApp();
  if (loading) {
    return <View style={styles.center}><ActivityIndicator size="large" color="#1a2332" /></View>;
  }
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Registre des modÃ¨les</Text>
        <Text style={styles.headerSubtitle}>ModÃ¨les enregistrÃ©s dans MLflow Model Registry</Text>
      </View>
      <FlatList
        data={models}
        keyExtractor={(item) => item.name}
        renderItem={({ item }) => (
          <View style={styles.modelRow}>
            <View style={styles.modelInfo}>
              <Text style={styles.modelName}>{item.name}</Text>
              <Text style={styles.modelMeta}>Version {item.version} â€¢ {item.stage || 'None'}</Text>
            </View>
            <View style={styles.modelBadge}>
              <Text style={styles.badgeText}>{item.stage || '—'}</Text>
            </View>
          </View>
        )}
        ListEmptyComponent={<Text style={styles.emptyText}>Aucun modÃ¨le enregistrÃ©</Text>}
      </FlatList>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f4f6f9' },
  header: { padding: 16, paddingBottom: 8 },
  headerTitle: { fontSize: 22, fontWeight: '700', color: '#1a2332' },
  headerSubtitle: { fontSize: 13, color: '#6b7a8d', marginTop: 4 },
  modelRow: { backgroundColor: '#fff', borderRadius: 12, padding: 14, flexDirection: 'row', justifyContent: 'space-between', marginHorizontal: 16, marginBottom: 8, elevation: 1 },
  modelInfo: { flex: 1 },
  modelName: { fontSize: 14, fontWeight: '600', color: '#1a2332' },
  modelMeta: { fontSize: 12, color: '#6b7a8d', marginTop: 2 },
  modelBadge: { paddingHorizontal: 8, paddingVertical: 4, borderRadius: 6, backgroundColor: '#eef2f7' },
  badgeText: { fontSize: 11, fontWeight: '600', color: '#1a2332', textTransform: 'uppercase' },
  emptyText: { color: '#9a9a9a', fontSize: 13, textAlign: 'center', marginTop: 24 },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
});
