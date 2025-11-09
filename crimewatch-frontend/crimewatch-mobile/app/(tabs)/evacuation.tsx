// app/(tabs)/evacuation.tsx
import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ActivityIndicator,
  Alert,
  TouchableOpacity,
  Animated,
  Dimensions
} from 'react-native';
import MapView, { Marker, Polyline, Circle } from 'react-native-maps';
import * as Location from 'expo-location';
import { Ionicons } from '@expo/vector-icons';

const { width, height } = Dimensions.get('window');

type Threat = {
  id: string;
  lat: number;
  lon: number;
  type: string;
  severity: number;
  text: string;
  distance_km: number;
  source?: string;
};

type SafeZone = {
  name: string;
  lat: number;
  lon: number;
  type: string;
};

type RouteData = {
  safe_zone: {
    name: string;
    lat: number;
    lon: number;
    type: string;
    distance_km: number;
  };
  route: Array<{ lat: number; lon: number }>;
  total_distance_km: number;
  eta_minutes: number;
  nearby_threats: Threat[];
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
        // Add offset in a circular pattern based on index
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

export default function EvacuationScreen() {
  const [location, setLocation] = useState<{ latitude: number; longitude: number } | null>(null);
  const [loading, setLoading] = useState(true);
  const [routeData, setRouteData] = useState<RouteData | null>(null);
  const [generatingRoute, setGeneratingRoute] = useState(false);
  const [buttonScale] = useState(new Animated.Value(1));
  const [threats, setThreats] = useState<Threat[]>([]);
  const [hasGeneratedRoute, setHasGeneratedRoute] = useState(false);

  const BACKEND_URL = 'http://143.215.61.169:8000';

  useEffect(() => {
    initializeLocation();
  }, []);

  useEffect(() => {
    if (location) {
      fetchThreats();
    }
  }, [location]);

  const initializeLocation = async () => {
    try {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') {
        Alert.alert('Permission Denied', 'Location permission is required.');
        setLoading(false);
        return;
      }

      const loc = await Location.getCurrentPositionAsync({});
      setLocation({
        latitude: loc.coords.latitude,
        longitude: loc.coords.longitude
      });
      setLoading(false);
    } catch (err) {
      console.error('Location error:', err);
      setLoading(false);
    }
  };

  const fetchThreats = async () => {
    if (!location) return;

    try {
      const response = await fetch(
        `${BACKEND_URL}/threat/fetch_recent?` +
        `lat=${location.latitude}&` +
        `lon=${location.longitude}&` +
        `radius_km=20&` +
        `limit=50`
      );

      const data = await response.json();

      if (data.status === 'success') {
        // FILTER: Only show MockCrimeService and GTPD threats (NO NewsAPI)
        const mockThreats = data.events.filter((event: Threat) => 
          (event.source === 'MockCrimeService' || event.source === 'Georgia Tech Police Department') &&
          event.source !== 'NewsAPI'
        );
        
        // Remove duplicates by ID (especially for Klaus threat)
        const uniqueThreats = mockThreats.reduce((acc: Threat[], current: Threat) => {
          const duplicate = acc.find(item => item.id === current.id);
          if (!duplicate) {
            return [...acc, current];
          }
          return acc;
        }, []);
        
        // Adjust positions to prevent overlap
        const adjustedThreats = adjustThreatPositions(uniqueThreats);
        
        setThreats(adjustedThreats);
        console.log(`📍 Fetched ${adjustedThreats.length} mock threats for evacuation map (no duplicates)`);
      }
    } catch (err: any) {
      console.error('Error fetching threats:', err);
    }
  };

  const generateEvacuationRoute = async () => {
    if (!location) {
      Alert.alert('Error', 'Location not available');
      return;
    }

    setGeneratingRoute(true);
    animateButton();

    try {
      const response = await fetch(
        `${BACKEND_URL}/evacuation/generate_route?` +
        `user_lat=${location.latitude}&` +
        `user_lon=${location.longitude}&` +
        `radius_km=20&` +
        `force=true`,
        { method: 'POST' }
      );

      const data = await response.json();

      if (data.status === 'success') {
        // Use the route from backend (should follow roads via OpenRouteService)
        let route = data.route;
        
        // Ensure route starts from current location
        if (route.length > 0) {
          const firstPoint = route[0];
          const distanceToFirst = Math.sqrt(
            Math.pow(firstPoint.lat - location.latitude, 2) + 
            Math.pow(firstPoint.lon - location.longitude, 2)
          );
          
          // If first point is not current location (threshold: 0.0001 degrees ~11m), prepend it
          if (distanceToFirst > 0.0001) {
            route = [{ lat: location.latitude, lon: location.longitude }, ...route];
          }
        } else {
          // If route is empty, create simple route from current location to safe zone
          route = [
            { lat: location.latitude, lon: location.longitude },
            { lat: data.safe_zone.lat, lon: data.safe_zone.lon }
          ];
        }
        
        // Use backend distance and time values (already calculated from current location)
        const distanceKm = data.total_distance_km;
        const walkingTime = data.eta_minutes;
        
        console.log(`📏 Route received from backend: ${route.length} waypoints`);
        console.log(`🚶 Uses roads: ${data.uses_roads ? 'Yes' : 'No (fallback)'}`);
        console.log(`📍 Distance from current location: ${distanceKm.toFixed(2)} km`);
        console.log(`⏱️ Walking time: ${walkingTime} minutes`);
        
        // Update route data with backend values
        const updatedData = {
          ...data,
          route: route,
          total_distance_km: distanceKm,
          eta_minutes: walkingTime
        };
        
        setRouteData(updatedData);
        setHasGeneratedRoute(true);
        
        Alert.alert(
          '✅ Evacuation Route Generated',
          `Route to ${data.safe_zone.name} is ready.\n` +
          `Distance: ${(distanceKm * 0.621371).toFixed(1)} miles\n` +
          `Walking time: ${walkingTime} minutes\n` +
          `${data.uses_roads ? '✓ Follows roads' : '⚠️ Direct route (roads unavailable)'}`,
          [{ text: 'OK' }]
        );
      } else {
        throw new Error(data.message || 'Failed to generate route');
      }
    } catch (err: any) {
      console.error('Route generation error:', err);
      Alert.alert('Error', 'Could not generate route. Please try again.');
    } finally {
      setGeneratingRoute(false);
    }
  };

  const animateButton = () => {
    Animated.sequence([
      Animated.timing(buttonScale, { toValue: 0.95, duration: 100, useNativeDriver: true }),
      Animated.timing(buttonScale, { toValue: 1, duration: 100, useNativeDriver: true })
    ]).start();
  };

  const getMarkerColor = (severity: number) => {
    if (severity >= 4) return '#dc2626';
    if (severity >= 3) return '#ea580c';
    if (severity >= 2) return '#eab308';
    return '#94a3b8';
  };

  // Calculate circle radius based on severity and type
  const getThreatRadius = (severity: number, type: string) => {
    // Bomb threats get BIGGER radius (600m)
    if (type === "Bomb Threat" || severity === 5) return 600;
    // Other critical threats (shooting, etc.)
    if (severity >= 4) return 200;
    if (severity >= 3) return 300;
    if (severity >= 2) return 400;
    return 500;
  };

  const kmToMiles = (km: number) => (km * 0.621371).toFixed(1);

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#6366f1" />
        <Text style={styles.loadingText}>Getting your location...</Text>
      </View>
    );
  }

  if (!location) {
    return (
      <View style={styles.center}>
        <Ionicons name="location-off" size={64} color="#94a3b8" />
        <Text style={styles.errorText}>Unable to retrieve location</Text>
        <TouchableOpacity style={styles.retryButton} onPress={initializeLocation}>
          <Text style={styles.retryButtonText}>Retry</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {/* Full Screen Map */}
      <MapView
        style={styles.map}
        region={{
          latitude: location.latitude,
          longitude: location.longitude,
          latitudeDelta: 0.08,
          longitudeDelta: 0.08,
        }}
        showsUserLocation={true}
      >
        {/* Route Polyline */}
        {routeData && routeData.route && routeData.route.length > 0 && (
          <Polyline
            coordinates={routeData.route.map(p => ({
              latitude: p.lat,
              longitude: p.lon
            }))}
            strokeColor="#6366f1"
            strokeWidth={5}
          />
        )}

        {/* Safe Zone Markers (show all safe zones) */}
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

        {/* Highlighted Safe Zone (if route is generated) */}
        {routeData && (
          <Marker
            coordinate={{
              latitude: routeData.safe_zone.lat,
              longitude: routeData.safe_zone.lon
            }}
            title={`🎯 ${routeData.safe_zone.name}`}
            description={`${routeData.safe_zone.type} - ${kmToMiles(routeData.total_distance_km)} miles away`}
          >
            <View style={styles.highlightedSafeZoneMarker}>
              <Ionicons name="shield-checkmark" size={32} color="#fff" />
            </View>
          </Marker>
        )}

        {/* Threat Markers with Danger Zones (adjusted positions) */}
        {threats.map((threat, idx) => (
          <React.Fragment key={threat.id || idx}>
            <Circle
              center={{ latitude: threat.lat, longitude: threat.lon }}
              radius={getThreatRadius(threat.severity, threat.type)}
              fillColor={`${getMarkerColor(threat.severity)}20`}
              strokeColor={getMarkerColor(threat.severity)}
              strokeWidth={threat.type === "Bomb Threat" ? 3 : 2}
            />
            <Marker
              coordinate={{ latitude: threat.lat, longitude: threat.lon }}
              title={`${threat.type} (${threat.severity}/5)`}
              description={`${threat.distance_km}km - ${threat.text.slice(0, 50)}...`}
              pinColor={getMarkerColor(threat.severity)}
            />
          </React.Fragment>
        ))}
      </MapView>

      {/* Route Info Card */}
      {routeData && (
        <View style={styles.routeInfoCard}>
          <View style={styles.infoHeader}>
            <Ionicons name="shield-checkmark" size={24} color="#22c55e" />
            <View style={styles.infoHeaderText}>
              <Text style={styles.infoTitle}>Safe Zone Located</Text>
              <Text style={styles.infoSubtitle}>{routeData.safe_zone.name}</Text>
            </View>
            <TouchableOpacity onPress={() => setRouteData(null)}>
              <Ionicons name="close-circle" size={24} color="#94a3b8" />
            </TouchableOpacity>
          </View>
          
          <View style={styles.infoStats}>
            <View style={styles.statItem}>
              <Ionicons name="walk" size={20} color="#6366f1" />
              <Text style={styles.statValue}>{kmToMiles(routeData.total_distance_km)} mi</Text>
              <Text style={styles.statLabel}>Walking Distance</Text>
            </View>
            <View style={styles.statDivider} />
            <View style={styles.statItem}>
              <Ionicons name="time" size={20} color="#6366f1" />
              <Text style={styles.statValue}>{routeData.eta_minutes} min</Text>
              <Text style={styles.statLabel}>Walking Time</Text>
            </View>
          </View>
        </View>
      )}

      {/* Floating Action Button */}
      <Animated.View style={[styles.fabContainer, { transform: [{ scale: buttonScale }] }]}>
        <TouchableOpacity
          style={[
            styles.fab,
            generatingRoute && styles.fabDisabled
          ]}
          onPress={generateEvacuationRoute}
          disabled={generatingRoute}
          activeOpacity={0.8}
        >
          {generatingRoute ? (
            <>
              <ActivityIndicator color="#fff" size="small" />
              <Text style={styles.fabText}>Generating Route...</Text>
            </>
          ) : (
            <>
              <Ionicons name="navigate" size={24} color="#fff" />
              <Text style={styles.fabText}>
                {hasGeneratedRoute ? 'Regenerate Route' : 'Generate Evacuation Route'}
              </Text>
            </>
          )}
        </TouchableOpacity>
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#fff' },
  map: { flex: 1 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 20 },
  loadingText: { marginTop: 16, fontSize: 16, color: '#64748b' },
  errorText: { marginTop: 16, fontSize: 16, color: '#64748b', textAlign: 'center' },
  retryButton: {
    marginTop: 16,
    backgroundColor: '#6366f1',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8
  },
  retryButtonText: { color: '#fff', fontSize: 16, fontWeight: '600' },
  
  routeInfoCard: {
    position: 'absolute',
    top: 60,
    left: 16,
    right: 16,
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.15,
    shadowRadius: 12,
    elevation: 8,
  },
  infoHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
  },
  infoHeaderText: {
    flex: 1,
    marginLeft: 12,
  },
  infoTitle: {
    fontSize: 14,
    fontWeight: '700',
    color: '#1e293b',
  },
  infoSubtitle: {
    fontSize: 13,
    color: '#64748b',
    marginTop: 2,
  },
  infoStats: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  statItem: {
    flex: 1,
    alignItems: 'center',
  },
  statDivider: {
    width: 1,
    height: 40,
    backgroundColor: '#e2e8f0',
  },
  statValue: {
    fontSize: 18,
    fontWeight: '700',
    color: '#1e293b',
    marginTop: 4,
  },
  statLabel: {
    fontSize: 11,
    color: '#64748b',
    marginTop: 2,
  },
  
  fabContainer: {
    position: 'absolute',
    bottom: 100,
    left: 16,
    right: 16,
  },
  fab: {
    backgroundColor: '#6366f1',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 16,
    borderRadius: 16,
    shadowColor: '#6366f1',
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 0.4,
    shadowRadius: 16,
    elevation: 12,
  },
  fabDisabled: {
    opacity: 0.7,
  },
  fabText: {
    color: '#fff',
    fontSize: 15,
    fontWeight: '700',
    marginLeft: 10,
  },
  
  // Safe zone markers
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
  highlightedSafeZoneMarker: {
    backgroundColor: '#22c55e',
    padding: 14,
    borderRadius: 32,
    borderWidth: 4,
    borderColor: '#fff',
    shadowColor: '#22c55e',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.4,
    shadowRadius: 8,
    elevation: 8
  },
});