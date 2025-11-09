import React from "react";
import { Tabs } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { Platform } from "react-native";

export default function TabsLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarShowLabel: false,
        tabBarStyle: {
          backgroundColor: "#fff",
          borderTopLeftRadius: 20,
          borderTopRightRadius: 20,
          height: Platform.OS === 'ios' ? 95 : 85, // Increased height
          position: "absolute",
          shadowColor: "#000",
          shadowOpacity: 0.1,
          shadowRadius: 5,
          paddingBottom: Platform.OS === 'ios' ? 25 : 15, // More bottom padding
          paddingTop: 15, // More top padding
        },
        tabBarIconStyle: {
          marginTop: Platform.OS === 'ios' ? 5 : 0, // Extra margin for iOS
        },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          tabBarIcon: ({ focused }) => (
            <Ionicons
              name={focused ? "map" : "map-outline"}
              size={30} // Reduced to ensure no cutoff
              color={focused ? "#6366f1" : "#94a3b8"}
            />
          ),
        }}
      />
      <Tabs.Screen
        name="evacuation"
        options={{
          tabBarIcon: ({ focused }) => (
            <Ionicons
              name={focused ? "navigate-circle" : "navigate-circle-outline"}
              size={30} // Reduced to ensure no cutoff
              color={focused ? "#6366f1" : "#94a3b8"}
            />
          ),
        }}
      />
    </Tabs>
  );
}