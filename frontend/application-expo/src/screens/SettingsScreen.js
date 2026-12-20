/**
 * TelecomPulse Morocco — Settings Screen
 * Application configuration and API connection.
 */

import React from 'react';
import { View, Text, ScrollView, StyleSheet, TextInput, TouchableOpacity } from 'react-native';

export default function SettingsScreen() {
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>ParamÃ¨tres</Text>
        <Text style={styles.headerSubtitle}>Configuration de l\u2019application</Text>
      </View>
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>API Backend</Text>
        <Text style={styles.fieldLabel}>URL de l\u2019API FastAPI</Text>
        <TextInput style={styles.input} defaultValue="http://localhost:8000" editable={false} />
        <Text style={styles.hint}>
          Pour un tÃ©lÃ©phone physique, utilisez lâ€™adresse LAN de votre ordinateur (ex: http://192.168.1.x:8000).
          Configurez EXPO_PUBLIC_API_BASE_URL dans .env du frontend.
        </Text>
      </View>
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>À propos</Text>
        <Text style={styles.aboutText}>
          TelecomPulse Morocco — Plateforme intelligente de surveillance et de prÃ©vision du marchÃ© des tÃ©lÃ©communications marocain.
        </Text>
        <Text style={styles.aboutText}>
          Projet universitaire — DÃ©ploiement dâ€™applications intelligentes.
          DonnÃ©es : ANRT / data.gov.ma.
        </Text>
        <Text style={styles.aboutText}>
          Stack : Python, FastAPI, MLflow, DVC, Prefect, FLAML, XGBoost, SHAP, LIME, Docker, Kubernetes, React Native / Expo.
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
  card: { backgroundColor: '#fff', borderRadius: 12, padding: 16, margin: 16, elevation: 2 },
  sectionTitle: { fontSize: 16, fontWeight: '600', color: '#1a2332', marginBottom: 10 },
  fieldLabel: { fontSize: 13, color: '#6b7a8d', marginBottom: 6 },
  input: { fontSize: 13, color: '#1a2332', paddingVertical: 8, backgroundColor: '#f4f6f9', borderRadius: 8 },
  hint: { fontSize: 11, color: '#9a9a9a', fontStyle: 'italic', marginTop: 8, lineHeight: 16 },
  aboutText: { fontSize: 13, color: '#4a5568', marginBottom: 8, lineHeight: 18 },
});
