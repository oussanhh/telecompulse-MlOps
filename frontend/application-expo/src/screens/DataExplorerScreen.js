/**
 * TelecomPulse Morocco — Data Explorer Screen
 * Browse datasets, view columns, statistics, and quality reports.
 */

import React, { useState } from 'react';
import {
  View,
  Text,
  FlatList,
  StyleSheet,
  ActivityIndicator,
  TouchableOpacity,
  ScrollView,
} from 'react-native';
import { useApp } from '../context/AppContext';

export default function DataExplorerScreen() {
  const { datasets, loading } = useApp();
  const [selectedKey, setSelectedKey] = useState(null);

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#1a2332" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Data Explorer</Text>
        <Text style={styles.headerSubtitle}>
          Parcourez les datasets ANRT et leurs mÃ©tadonnÃ©es
        </Text>
      </View>

      <FlatList
        data={datasets}
        keyExtractor={(item) => item.key}
        renderItem={({ item }) => (
          <TouchableOpacity
            style={[styles.datasetRow, selectedKey === item.key && styles.selectedRow]}
            onPress={() => setSelectedKey(selectedKey === item.key ? null : item.key)}
          >
            <View style={styles.datasetMain}>
              <Text style={styles.datasetName}>
                {item.description || item.key}
              </Text>
              <Text style={styles.datasetMeta}>
                {item.file} â€¢ {item.rows} lignes Ã  {item.columns} colonnes
              </Text>
            </View>
            <Text style={styles.chevron}>{selectedKey === item.key ? 'âˆ¢' : '›'}</Text>
          </TouchableOpacity>
        )}
        ListEmptyComponent={
          <Text style={styles.emptyText}>Aucun dataset disponible</Text>
        }
      </FlatList>

      {selectedKey && (
        <View style={styles.detailPanel}>
          <Text style={styles.detailTitle}>
            DÃ©tails : {selectedKey}
          </Text>
          <Text style={styles.detailText}>
            Source URL : {datasets.find((d) => d.key === selectedKey)?.source_url || 'N/A'}
          </Text>
          <Text style={styles.detailText}>
            Producteur : {datasets.find((d) => d.key === selectedKey)?.producer || 'N/A'}
          </Text>
          <Text style={styles.detailText}>
            Statut : {datasets.find((d) => d.key === selectedKey)?.status || 'N/A'}
          </Text>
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
  selectedRow: {
    backgroundColor: '#e8f0fe',
    borderLeftWidth: 4,
    borderLeftColor: '#1a2332',
  },
  datasetMain: {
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
  chevron: {
    fontSize: 16,
    color: '#9a9a9a',
    fontWeight: '600',
  },
  detailPanel: {
    backgroundColor: '#ffffff',
    margin: 16,
    borderRadius: 12,
    padding: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 2,
  },
  detailTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1a2332',
    marginBottom: 12,
  },
  detailText: {
    fontSize: 13,
    color: '#4a5568',
    marginBottom: 8,
  },
  emptyText: {
    color: '#9a9a9a',
    fontSize: 14,
    textAlign: 'center',
    marginTop: 24,
  },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
});
