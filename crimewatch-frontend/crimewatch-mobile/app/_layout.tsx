import { Stack } from 'expo-router';
import React from 'react';

export default function RootLayout() {
  return (
    <Stack screenOptions={{ headerShown: false }}>
      {/* The (tabs) folder becomes the main stack entry */}
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />

      {/* Modal screen */}
      <Stack.Screen name="modal" options={{ presentation: 'modal' }} />
    </Stack>
  );
}
