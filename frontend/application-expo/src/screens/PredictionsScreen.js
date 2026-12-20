/**
 * TelecomPulse Morocco — Predictions Screen
 * Choose a model, provide inputs, get a real prediction via FastAPI.
 */

import React, { useState } from 'react';
import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  TextInput,
  Alert,
} from 'react-native';
import { useApp } from '../context/AppContext';

const TARGETS = [
  { key: 'parc_internet', label: 'Parc Internet total' },
  { key: 'parc_mobile', label: 'Parc mobile total' },
  { key: 'plaintes_particuliers', label: 'Plaintes (Particuliers)' },
];

export default function PredictionsScreen() {
  const { runPrediction, prediction, explanation, loading, error, clearPrediction, loadExplanation } = useApp();
  const [target, setTarget] = useState('parc_internet');
  const [horizon, setHorizon] = useState(1);
  const [featureValues, setFeatureValues] = useState({});

  const runPred = async () => {
    const payload = {
      target,
      horizon,
      features: featureValues,
    };
    const result = await runPrediction(payload);
    if (result) {
      await loadExplanation(result.prediction_id);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>PrÃ©visions</Text>
        <Text style={styles.headerSubtitle}>
          SÃ©lectionnez un modÃ¨le et fournissez les entrÃ©es
        </Text>
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Cible de prÃ©vision</Text>
          {TARGETS.map((t) => (
            <TouchableOpacity
              key={t.key}
              style={[
                styles.targetChip,
                target === t.key && styles.targetChipSelected,
              ]}
              onPress={() => setTarget(t.key)}
            >
              <Text style={[styles.targetChipText, target === t.key && styles.targetChipTextSelected]}>
                {t.label}
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Horizon (trimestres)</Text>
          <View style={styles.horizonRow}>
            {[1, 2, 4, 8].map((h) => (
              <TouchableOpacity
                key={h}
                style={[
                  styles.horizonChip,
                  horizon === h && styles.horizonChipSelected,
                ]}
                onPress={() => setHorizon(h)}
              >
                <Text style={[styles.horizonChipText, horizon === h && styles.horizonChipTextSelected]}>
                  h{h}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>EntrÃ©es (features)</Text>
          {['t', 't_norm', 'y_lag_1', 'y_lag_2', 'y_lag_3', 'y_lag_4', 'y_lag_8', 'q2', 'q3', 'q4', 'annee', 'trimestre'].map((feat) => (
            <View key={feat} style={styles.inputRow}>
              <Text style={styles.inputLabel}>{feat}</Text>
              <TextInput
                style={styles.input}
                value={featureValues[feat] || ''}
                onChangeText={(v) =>
                  setFeatureValues((prev) => ({ ...prev, [feat]: v || 0 }))
                }
                keyboardType="numeric"
              />
            </View>
          ))}
        </View>

        <TouchableOpacity
          style={styles.predictButton}
          onPress={runPred}
          disabled={loading}
        >
          <ActivityIndicator size="small" color="#fff" style={styles.spinner} />
          <Text style={styles.predictButtonText}>
            {loading ? 'PrÃ©vision en cours...' : 'Lancer la prÃ©vision via FastAPI'}
          </Text>
        </TouchableOpacity>

        {error && (
          <View style={styles.errorBanner}>
            <Text style={styles.errorText}>{error}</Text>
          </View>
        )}

        {prediction && (
          <View style={styles.resultCard}>
            <Text style={styles.resultTitle}>RÃ©sultat de la prÃ©vision</Text>
            <Text style={styles.resultValue}>{prediction.prediction.toLocaleString()}</Text>
            <Text style={styles.resultMeta}>
              ModÃ¨le : {prediction.model_name} (v{prediction.model_version})
            </Text>
            <Text style={styles.resultMeta}>
              Cible : {prediction.target} â€¢ Horizon : h{prediction.horizon}
            </Text>
            {prediction.confidence_note && (
              <Text style={styles.resultNote}>{prediction.confidence_note}</Text>
            )}
            <TouchableOpacity
              style={styles.explainButton}
              onPress={() => loadExplanation(prediction.prediction_id)}
            >
              <Text style={styles.explainButtonText}>Voir l\u2019explication (SHAP/LIME)</Text>
            </TouchableOpacity>
          </View>
        )}

        {explanation && (
          <View style={styles.resultCard}>
            <Text style={styles.resultTitle}>Explication (SHAP / LIME)</Text>
            {explanation.global_shap && (
              <View>
                <Text style={styles.subtitle}>Importance globale (SHAP)</Text>
                {Object.entries(explanation.global_shap.importance || {}).map(([feat, val]) => (
                  <View key={feat} style={styles.featureRow}>
                    <Text style={styles.featureName}>{feat}</Text>
                    <Text style={styles.featureValue}>{val.toFixed(4)}</Text>
                  </View>
                ))}
              </View>
            )}
            {explanation.disclaimer && (
              <Text style={styles.disclaimer}>
                {explanation.disclaimer}
              </Text>
            )}
          </View>
        )}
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
  sectionTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#1a2332',
    marginBottom: 10,
  },
  targetChip: {
    backgroundColor: '#eef2f7',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    marginRight: 8,
  },
  targetChipSelected: {
    backgroundColor: '#1a2332',
  },
  targetChipText: {
    fontSize: 13,
    color: '#6b7a8d',
  },
  targetChipTextSelected: {
    color: '#ffffff',
    fontWeight: '600',
  },
  horizonRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  horizonChip: {
    backgroundColor: '#eef2f7',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  horizonChipSelected: {
    backgroundColor: '#1a2332',
  },
  horizonChipText: {
    fontSize: 13,
    color: '#6b7a8d',
    fontWeight: '600',
  },
  horizonChipTextSelected: {
    color: '#ffffff',
  },
  inputRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 6,
    borderBottomWidth: 1,
    borderBottomColor: '#e2e8f0',
  },
  inputLabel: {
    fontSize: 13,
    color: '#4a5568',
    width: 100,
  },
  input: {
    flex: 1,
    fontSize: 13,
    color: '#1a2332',
    paddingVertical: 4,
  },
  predictButton: {
    backgroundColor: '#1a2332',
    borderRadius: 12,
    padding: 16,
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'center',
    marginTop: 8,
  },
  predictButtonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
    marginLeft: 8,
  },
  spinner: {
    marginLeft: 8,
  },
  errorBanner: {
    backgroundColor: '#fdecea',
    borderLeftWidth: 4,
    borderLeftColor: '#c62828',
    padding: 12,
    marginTop: 12,
    borderRadius: 4,
  },
  errorText: {
    color: '#c62828',
    fontSize: 13,
  },
  resultCard: {
    backgroundColor: '#f0f7ff',
    borderRadius: 12,
    padding: 16,
    marginTop: 16,
    borderLeftWidth: 4,
    borderLeftColor: '#1a2332',
  },
  resultTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1a2332',
    marginBottom: 8,
  },
  resultValue: {
    fontSize: 28,
    fontWeight: '700',
    color: '#1a2332',
    marginBottom: 8,
  },
  resultMeta: {
    fontSize: 13,
    color: '#6b7a8d',
    marginBottom: 4,
  },
  resultNote: {
    fontSize: 12,
    color: '#9a9a9a',
    fontStyle: 'italic',
    marginTop: 8,
  },
  explainButton: {
    backgroundColor: '#eef2f7',
    borderRadius: 8,
    padding: 10,
    alignItems: 'center',
    marginTop: 12,
  },
  explainButtonText: {
    fontSize: 13,
    color: '#1a2332',
    fontWeight: '600',
  },
  subtitle: {
    fontSize: 13,
    fontWeight: '600',
    color: '#1a2332',
    marginTop: 12,
    marginBottom: 8,
  },
  featureRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 4,
    borderBottomWidth: 1,
    borderBottomColor: '#e2e8f0',
  },
  featureName: {
    fontSize: 13,
    color: '#4a5568',
  },
  featureValue: {
    fontSize: 13,
    color: '#1a2332',
    fontWeight: '600',
  },
  disclaimer: {
    fontSize: 11,
    color: '#9a9a9a',
    fontStyle: 'italic',
    marginTop: 12,
    lineHeight: 16,
  },
});

