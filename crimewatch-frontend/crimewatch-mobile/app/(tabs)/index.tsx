import React, { useEffect, useState } from 'react';
import { View, Text, ActivityIndicator, StyleSheet, Alert } from 'react-native';
import MapView, { Marker } from 'react-native-maps';
import * as Location from 'expo-location';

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

// Neighborhood bounding boxes for realistic placement
const NEIGHBORHOOD_BOUNDS: Record<
  string,
  { lat: number; lon: number; lat_delta: number; lon_delta: number }
> = {
  "Downtown": { lat: 33.7490, lon: -84.3880, lat_delta: 0.005, lon_delta: 0.005 },
  "Midtown": { lat: 33.7901, lon: -84.3879, lat_delta: 0.004, lon_delta: 0.004 },
  "Buckhead": { lat: 33.8443, lon: -84.3733, lat_delta: 0.004, lon_delta: 0.004 },
  "West End": { lat: 33.7406, lon: -84.4199, lat_delta: 0.004, lon_delta: 0.004 },
  "Old Fourth Ward": { lat: 33.7621, lon: -84.3649, lat_delta: 0.003, lon_delta: 0.003 },
  "East Atlanta Village": { lat: 33.7403, lon: -84.3408, lat_delta: 0.003, lon_delta: 0.003 },
  "Virginia-Highland": { lat: 33.7766, lon: -84.3667, lat_delta: 0.003, lon_delta: 0.003 },
};

// Match neighborhood from description
const matchNeighborhood = (desc: string) => {
  return Object.keys(NEIGHBORHOOD_BOUNDS).find(n => desc.includes(n)) || null;
};

// Map threat types in description to numeric severity
const severityFromDescription = (desc: string): number => {
  const text = desc.toLowerCase();
  if (text.includes("shooting")) return 5;
  if (text.includes("theft")) return 3;
  if (text.includes("suspicious")) return 2;
  if (text.includes("vandalism")) return 1;
  return 1; // default to minimal severity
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
          `${BACKEND_URL}?lat=${loc.coords.latitude}&lon=${loc.coords.longitude}&radius_km=20&limit=5`
        );
        const data = await response.json();

        if (data.status === 'success') {
          console.log('Threats fetched:', data.events);

          const fetchedThreats = data.events.map((t: any) => {
            const neighborhood = matchNeighborhood(t.text);
            const bounds = neighborhood ? NEIGHBORHOOD_BOUNDS[neighborhood] : null;

            // Position
            const lat = bounds
              ? bounds.lat + (Math.random() - 0.5) * bounds.lat_delta
              : Number(t.lat) + (Math.random() - 0.5) * 0.02;
            const lon = bounds
              ? bounds.lon + (Math.random() - 0.5) * bounds.lon_delta
              : Number(t.lon) + (Math.random() - 0.5) * 0.02;

            // Severity from description
            const severity = severityFromDescription(t.text);

            return {
              ...t,
              lat,
              lon,
              severity,
              neighborhood: neighborhood || t.neighborhood,
            };
          });

          setThreats(fetchedThreats);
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
    if (threat.severity >= 4) return 'red';    // Shooting
    if (threat.severity >= 2) return 'orange'; // Suspicious
    if (threat.severity === 1) return 'yellow';  // Vandalism / Other
    return 'gray';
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
      {threats.map((t, index) => (
        <Marker
          key={t.id ?? `${t.lat}-${t.lon}-${t.type}-${index}`}
          coordinate={{ latitude: t.lat, longitude: t.lon }}
          title={`${t.type} (Severity: ${t.severity})`}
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
});