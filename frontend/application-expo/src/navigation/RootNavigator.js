/**
 * TelecomPulse Morocco — Root Navigator
 * Stack navigation between all application screens.
 */

import React from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { NavigationContainer } from '@react-navigation/native';
import { View, Text, SafeAreaView, StatusBar, Button } from 'react-native';

const Stack = createNativeStackNavigator();

// Lazy-load screens to keep bundle small
const LoginScreen = React.lazy(() => import('../screens/LoginScreen'));
const DashboardScreen = React.lazy(() => import('../screens/DashboardScreen'));
const DataExplorerScreen = React.lazy(() => import('../screens/DataExplorerScreen'));
const MarketAnalysisScreen = React.lazy(() => import('../screens/MarketAnalysisScreen'));
const PredictionsScreen = React.lazy(() => import('../screens/PredictionsScreen'));
const ExplainableAIScreen = React.lazy(() => import('../screens/ExplainableAIScreen'));
const MLOpsCenterScreen = React.lazy(() => import('../screens/MLOpsCenterScreen'));
const ModelRegistryScreen = React.lazy(() => import('../screens/ModelRegistryScreen'));
const PipelinesScreen = React.lazy(() => import('../screens/PipelinesScreen'));
const SettingsScreen = React.lazy(() => import('../screens/SettingsScreen'));

export default function RootNavigator() {
  return (
    <NavigationContainer>
      <Stack.Navigator
        screenOptions={{
          headerShown: true,
          headerTitleAlign: 'center',
          headerStyle: {
            backgroundColor: '#1a2332',
            borderBottomWidth: 0,
            elevation: 0,
            shadowOpacity: 0,
          },
          headerTitleStyle: {
            color: '#ffffff',
            fontWeight: '600',
            fontSize: 18,
          },
        }}
      >
        <Stack.Screen
          name="Login"
          component={LoginScreen}
          options={{ title: 'TelecomPulse Morocco', headerShown: false }}
        />
        <Stack.Screen
          name="Dashboard"
          component={DashboardScreen}
          options={{ title: 'Dashboard' }}
        />
        <Stack.Screen
          name="DataExplorer"
          component={DataExplorerScreen}
          options={{ title: 'Data Explorer' }}
        />
        <Stack.Screen
          name="MarketAnalysis"
          component={MarketAnalysisScreen}
          options={{ title: 'Analyse du marché' }}
        />
        <Stack.Screen
          name="Predictions"
          component={PredictionsScreen}
          options={{ title: 'Prédictions' }}
        />
        <Stack.Screen
          name="ExplainableAI"
          component={ExplainableAIScreen}
          options={{ title: 'Explicabilité' }}
        />
        <Stack.Screen
          name="MLOpsCenter"
          component={MLOpsCenterScreen}
          options={{ title: 'MLOps Center' }}
        />
        <Stack.Screen
          name="ModelRegistry"
          component={ModelRegistryScreen}
          options={{ title: 'Registre des modèles' }}
        />
        <Stack.Screen
          name="Pipelines"
          component={PipelinesScreen}
          options={{ title: 'Pipelines' }}
        />
        <Stack.Screen
          name="Settings"
          component={SettingsScreen}
          options={{ title: 'Paramètres' }}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
