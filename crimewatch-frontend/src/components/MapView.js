// src/components/MapView.js
import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, CircleMarker } from 'react-leaflet';

export default function MapView() {
  const DEFAULT_CENTER = [33.7490, -84.3880]; // Atlanta fallback
  const [center, setCenter] = useState(DEFAULT_CENTER);
  const [events, setEvents] = useState([]);
  const [locationLoaded, setLocationLoaded] = useState(false);

  // Get user's real location with high accuracy
  useEffect(() => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        pos => {
          setCenter([pos.coords.latitude, pos.coords.longitude]);
          setLocationLoaded(true);
        },
        err => {
          console.log('Geolocation error:', err);
          setLocationLoaded(true); // still render map if GPS fails
        },
        { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
      );
    } else {
      console.log("Geolocation not supported");
      setLocationLoaded(true);
    }
  }, []);

  // Fetch threats after we have a center
  useEffect(() => {
    if (!locationLoaded) return;

    fetch(`http://localhost:8000/evacuation/compute-route?lat=${center[0]}&lon=${center[1]}`)
      .then(res => res.json())
      .then(data => {
        console.log("Evacuation route data:", data);
        if (data?.threats_nearby) {
          setEvents(data.threats_nearby);
        }
      })
      .catch(err => console.log('Error fetching threats:', err));
  }, [locationLoaded, center]);

  const getColor = severity => {
    if (severity >= 4) return '#e53935'; // High
    if (severity === 3) return '#f57c00'; // Medium
    return '#43a047'; // Low
  };

  return (
    <div className="map-wrapper">
      {!locationLoaded && <p>Loading your location...</p>}
      <MapContainer center={center} zoom={15} style={{ height: 400, width: '100%' }}>
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* User location */}
        <CircleMarker center={center} radius={10} color="#1976d2">
          <Popup>You are here</Popup>
        </CircleMarker>

        {/* Threat markers */}
        {events.map((event, idx) => (
          <Marker key={idx} position={[event.lat, event.lon]}>
            <Popup>
              <strong>{event.type}</strong><br />
              {event.text}<br />
              Severity: {event.severity}
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
