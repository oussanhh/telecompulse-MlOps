/**
 * TelecomPulse Morocco — Mobile Application Entry Point
 * React Native / Expo
 *
 * Connects to the FastAPI backend at http://<host-ip>:8000
 * For physical device: use your computer's LAN IP (e.g. http://192.168.1.x:8000)
 * For Android emulator: http://10.0.2.2:8000
 * For iOS simulator: http://localhost:8000
 */

import 'expo-gesture-handler';
import React from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import NavigationContainer from './src/navigation/RootNavigator';

export default function App() {
  return (
    <SafeAreaProvider>
      <NavigationContainer />
    </SafeAreaProvider>
  );
}
