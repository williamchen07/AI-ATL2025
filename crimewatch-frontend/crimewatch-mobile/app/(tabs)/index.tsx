// app/(tabs)/index.tsx
import React, { useEffect, useState } from 'react';
import { View, Text, ActivityIndicator, StyleSheet, Alert } from 'react-native';
import MapView, { Marker } from 'react-native-maps';
import * as Location from 'expo-location';
import { Ionicons } from '@expo/vector-icons';

type Threat = {
  id: string | null;
  lat: number;
  lon: number;
  type: string;
  text: string;
  severity: number;
  neighborhood?: string;
  source?: string;
  distance_km?: number;
};

type SafeZone = {
  name: string;
  lat: number;
  lon: number;
  type: string;
};

// Safe zones from backend
const SAFE_ZONES: SafeZone[] = [
  { name: "GT Police Station", lat: 33.7811, lon: -84.4037, type: "Police Station" },
  { name: "Emory Hospital - Midtown", lat: 33.76867, lon: -84.38688, type: "Hospital" },
  { name: "Fire Station - Buckhead", lat: 33.8465, lon: -84.3620, type: "Public" },
];

// Helper function to prevent marker overlap
const adjustThreatPositions = (threats: Threat[]): Threat[] => {
  const MIN_DISTANCE = 0.002; // Minimum distance between markers (~200m)
  const adjustedThreats = [...threats];
  
  for (let i = 0; i < adjustedThreats.length; i++) {
    for (let j = i + 1; j < adjustedThreats.length; j++) {
      const threat1 = adjustedThreats[i];
      const threat2 = adjustedThreats[j];
      
      // Calculate distance between threats
      const latDiff = Math.abs(threat1.lat - threat2.lat);
      const lonDiff = Math.abs(threat1.lon - threat2.lon);
      const distance = Math.sqrt(latDiff * latDiff + lonDiff * lonDiff);
      
      // If too close, adjust position
      if (distance < MIN_DISTANCE) {
        // Add small offset in a circular pattern based on index
        const angle = (j * 2 * Math.PI) / adjustedThreats.length;
        const offset = MIN_DISTANCE * 1.5;
        
        adjustedThreats[j] = {
          ...threat2,
          lat: threat2.lat + Math.sin(angle) * offset,
          lon: threat2.lon + Math.cos(angle) * offset,
        };
      }
    }
  }
  
  return adjustedThreats;
};

// Map threat types to numeric severity (USE BACKEND VALUES WHEN AVAILABLE)
const severityFromType = (type: string): number => {
  const severityMap: Record<string, number> = {
    "Bomb Threat": 5,
    "Shooting": 5,
    "Robbery": 4,
    "Assault": 4,
    "Theft": 3,
    "Suspicion": 2,
    "Vandalism": 1,
    "Other": 1,
    "Unknown": 1
  };
  return severityMap[type] || 1;
};

export default function MapScreen() {
  const [location, setLocation] = useState<{ latitude: number; longitude: number } | null>(null);
  const [loading, setLoading] = useState(true);
  const [threats, setThreats] = useState<Threat[]>([]);

  const BACKEND_URL = 'http://143.215.61.169:8000/threat/fetch_recent';

  useEffect(() => {
    (async () => {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') {
        Alert.alert('Permission Denied', 'Location permission is required to show your position.');
        setLoading(false);
        return;
      }

      const loc = await Location.getCurrentPositionAsync({});
      setLocation({ latitude: loc.coords.latitude, longitude: loc.coords.longitude });

      try {
        const response = await fetch(
          `${BACKEND_URL}?lat=${loc.coords.latitude}&lon=${loc.coords.longitude}&radius_km=20&limit=50`
        );
        const data = await response.json();

        if (data.status === 'success') {
          console.log('Threats fetched:', data.events);

          // FILTER: Only show MockCrimeService and GTPD threats (NO NewsAPI)
          const fetchedThreats = data.events
            .filter((t: any) => 
              (t.source === 'MockCrimeService' || t.source === 'Georgia Tech Police Department') &&
              t.source !== 'NewsAPI'
            )
            .map((t: any) => {
              // USE BACKEND SEVERITY IF AVAILABLE, OTHERWISE CALCULATE FROM TYPE
              const severity = t.severity !== undefined && t.severity !== null 
                ? t.severity 
                : severityFromType(t.type);

              return {
                ...t,
                lat: Number(t.lat),
                lon: Number(t.lon),
                severity,
              };
            });

          // Remove duplicates by ID (especially for Klaus threat)
          const uniqueThreats = fetchedThreats.reduce((acc: Threat[], current: Threat) => {
            const duplicate = acc.find(item => item.id === current.id);
            if (!duplicate) {
              return [...acc, current];
            }
            return acc;
          }, []);

          // Adjust positions to prevent overlap
          const adjustedThreats = adjustThreatPositions(uniqueThreats);

          setThreats(adjustedThreats);
          console.log(`Total unique mock threats (adjusted for overlap, no duplicates): ${adjustedThreats.length}`);
        } else {
          console.log('Error fetching threats:', data.message);
        }
      } catch (err) {
        console.log('Network error fetching threats:', err);
      }

      setLoading(false);
    })();
  }, []);

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#007AFF" />
        <Text>Loading threats near you...</Text>
      </View>
    );
  }

  if (!location) {
    return (
      <View style={styles.center}>
        <Text>Unable to retrieve your location.</Text>
      </View>
    );
  }

  const getMarkerColor = (threat: Threat) => {
    // Use severity for color, not type
    if (threat.severity >= 4) return 'red';    // Critical: Bomb, Shooting, Robbery, Assault
    if (threat.severity === 3) return 'orange'; // Theft
    if (threat.severity === 2) return 'yellow';  // Suspicious activity
    return 'gray'; // Low severity (Vandalism)
  };

  return (
    <MapView
      style={styles.map}
      initialRegion={{
        latitude: location.latitude,
        longitude: location.longitude,
        latitudeDelta: 0.15,
        longitudeDelta: 0.15,
      }}
      showsUserLocation={true}
    >
      {/* Safe Zone Markers */}
      {SAFE_ZONES.map((zone, idx) => (
        <Marker
          key={`safezone-${idx}`}
          coordinate={{ latitude: zone.lat, longitude: zone.lon }}
          title={zone.name}
          description={zone.type}
        >
          <View style={styles.safeZoneMarker}>
            <Ionicons name="shield-checkmark" size={24} color="#fff" />
          </View>
        </Marker>
      ))}

      {/* Threat Markers (adjusted positions to prevent overlap, no duplicates) */}
      {threats.map((t, index) => (
        <Marker
          key={t.id ?? `${t.lat}-${t.lon}-${t.type}-${index}`}
          coordinate={{ latitude: t.lat, longitude: t.lon }}
          title={`${t.type} (Severity: ${t.severity}/5)`}
          description={t.text}
          pinColor={getMarkerColor(t)}
        />
      ))}
    </MapView>
  );
}

const styles = StyleSheet.create({
  map: { flex: 1 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  safeZoneMarker: {
    backgroundColor: '#22c55e',
    padding: 10,
    borderRadius: 24,
    borderWidth: 3,
    borderColor: '#fff',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 4,
    elevation: 5
  },
});