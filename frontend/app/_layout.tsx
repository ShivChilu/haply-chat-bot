import React from 'react';
import { Stack } from 'expo-router';
import { Platform } from 'react-native';

export default function RootLayout() {
  return (
    <Stack
      screenOptions={{
        headerShown: Platform.OS === 'web',
        contentStyle: { backgroundColor: '#0c0c0c' },
      }}
    >
      <Stack.Screen name="index" options={{ title: 'Haply' }} />
      <Stack.Screen name="chat" options={{ title: 'Haply Bot' }} />
    </Stack>
  );
}