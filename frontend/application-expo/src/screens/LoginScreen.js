/**
 * TelecomPulse Morocco — Login Screen (Local Access MVP)
 * Simple access screen for local development. No real authentication.
 */

import React, { useState } from 'react';
import { View, Text, TouchableOpacity, ActivityIndicator, StyleSheet } from 'react-native';
import { useApp } from '../context/AppContext';

export default function LoginScreen() {
  const [loading, setLoading] = useState(false);
  const { apiStatus, refresh } = useApp();

  const handleEnter = async () => {
    setLoading(true);
    try {
      await refresh();
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.card}>
        <Text style={styles.title}>TelecomPulse Morocco</Text>
        <Text style={styles.subtitle}>
          Plateforme intelligente de surveillance et de prÃ©vision
          du marchÃ© des tÃ©lÃ©communications marocain
        </Text>
        <View style={styles.statusRow}>
          <Text style={styles.statusLabel}>API Backend:</Text>
          <Text
            style={[
              styles.statusValue,
              apiStatus === 'ok' ? styles.statusOk : styles.statusOffline,
            ]}
          >
            {apiStatus === 'ok' ? 'ConnectÃ©' : 'Hors ligne'}
          </Text>
        </View>
        {apiStatus !== 'ok' && (
          <Text style={styles.hint}>
            Assurez-vous que le backend FastAPI est dÃ©marrÃ© sur le port 8000.
          </Text>
        )}
        <TouchableOpacity
          style={styles.button}
          onPress={handleEnter}
          disabled={loading}
        >
          <ActivityIndicator size="small" color="#fff" style={styles.spinner} />
          <Text style={styles.buttonText}>
            {loading ? 'Chargement...' : 'AccÃ©der Ã  l\u2019application'}
          </Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f4f6f9',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 24,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: 16,
    padding: 32,
    width: '100%',
    maxWidth: 400,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1,
    shadowRadius: 12,
    elevation: 4,
  },
  title: {
    fontSize: 26,
    fontWeight: '700',
    color: '#1a2332',
    textAlign: 'center',
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 14,
    color: '#6b7a8d',
    textAlign: 'center',
    marginBottom: 24,
    lineHeight: 20,
  },
  statusRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 24,
    paddingHorizontal: 4,
  },
  statusLabel: {
    fontSize: 13,
    color: '#6b7a8d',
    marginRight: 8,
  },
  statusValue: {
    fontSize: 13,
    fontWeight: '600',
  },
  statusOk: {
    color: '#2e7d32',
  },
  statusOffline: {
    color: '#c62828',
  },
  hint: {
    fontSize: 12,
    color: '#9a9a9a',
    textAlign: 'center',
    marginBottom: 24,
  },
  button: {
    backgroundColor: '#1a2332',
    borderRadius: 12,
    padding: 16,
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'center',
  },
  buttonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
    marginLeft: 8,
  },
  spinner: {
    marginLeft: 8,
  },
});
