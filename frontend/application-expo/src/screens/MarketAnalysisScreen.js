/**
 * TelecomPulse Morocco — Market Analysis Screen
 * Historical telecom indicators from real datasets.
 */

import React from 'react';
import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  ActivityIndicator,
} from 'react-native';
import { useApp } from '../context/AppContext';

export default function MarketAnalysisScreen() {
  const { datasets, loading } = useApp();

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#1a2332" />
      </View>
    );
  }

  // Find relevant datasets for market indicators
  const parcInternet = datasets.find((d) => d.key === 'parc_internet');
  const parcMobile = datasets.find((d) => d.key === 'parc_mobile');
  const plaintes = datasets.find((d) => d.key === 'plaintes');

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Analyse du marchÃ©</Text>
        <Text style={styles.headerSubtitle}>
          Indicateurs historiques des tÃ©lÃ©communications au Maroc
        </Text>
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Parc Internet</Text>
          <Text style={styles.cardSubtitle}>
            {parcInternet ? `${parcInternet.rows} trimestres (T1-2006 â†’ T3-2026)` : 'Indisponible'}
          </Text>
          <Text style={styles.cardNote}>
            Source : ANRT — data.gov.ma
          </Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.cardTitle}>Parc Mobile</Text>
          <Text style={styles.cardSubtitle}>
            {parcMobile ? `${parcMobile.rows} trimestres (T1-2006 â†’ T3-2026)` : 'Indisponible'}
          </Text>
          <Text style={styles.cardNote}>
            Source : ANRT — data.gov.ma
          </Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.cardTitle}>Plaintes consommateurs</Text>
          <Text style={styles.cardSubtitle}>
            {plaintes ? `${plaintes.rows} trimestres (T1-2019 â†’ T3-2026)` : 'Indisponible'}
          </Text>
          <Text style={styles.cardNote}>
            Source : ANRT — data.gov.ma
          </Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.cardTitle}>QualitÃ© de service (QoS)</Text>
          <Text style={styles.cardSubtitle}>
            DonnÃ©es annuelles (9 points, 2017-2025)
          </Text>
          <Text style={styles.cardNote}>
            Insuffisant pour le ML — utilisÃ© pour le dashboard uniquement
          </Text>
        </View>
      </ScrollView>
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
  scrollContent: {
    padding: 16,
    paddingBottom: 24,
    gap: 12,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: 12,
    padding: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 2,
  },
  cardTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1a2332',
    marginBottom: 6,
  },
  cardSubtitle: {
    fontSize: 13,
    color: '#4a5568',
    marginBottom: 4,
  },
  cardNote: {
    fontSize: 11,
    color: '#9a9a9a',
    fontStyle: 'italic',
  },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
});
