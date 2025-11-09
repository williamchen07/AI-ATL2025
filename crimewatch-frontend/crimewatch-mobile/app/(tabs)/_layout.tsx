import React from "react";
import { Tabs } from "expo-router";
import { Ionicons } from "@expo/vector-icons";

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
          height: 70,
          position: "absolute",
          shadowColor: "#000",
          shadowOpacity: 0.1,
          shadowRadius: 5,
        },
      }}
    >
      <Tabs.Screen
        name="index" // matches the filename index.tsx
        options={{
          tabBarIcon: ({ focused }) => (
            <Ionicons
              name={focused ? "map" : "map-outline"}
              size={36}
              color={focused ? "#6366f1" : "#94a3b8"}
            />
          ),
          tabBarItemStyle: { alignSelf: "center" },
        }}
      />
    </Tabs>
  );
}
