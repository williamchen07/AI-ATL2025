import React, { useRef } from 'react';
import { MapContainer, TileLayer, Marker, Popup, CircleMarker, useMapEvents } from 'react-leaflet';
import L from 'leaflet';

// small helper to show a clickable map pin for demo
function MapEvents() {
  useMapEvents({
    click(e) {
      console.log('map clicked', e.latlng);
      // in a real app open report modal or show details
    },
  });
  return null;
}

// Because default marker icons are not bundled automatically, we use CircleMarker for demo
export default function MapView() {
  const center = [37.7749, -122.4194]; // sample coords (San Francisco)
  return (
    <div className="map-wrapper">
      <MapContainer center={center} zoom={15} style={{ height: 300, width: '100%' }}>
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <CircleMarker center={center} radius={10}>
          <Popup>You are here</Popup>
        </CircleMarker>

        {/* sample event markers */}
        <Marker position={[37.776, -122.417]}>
          <Popup>Armed Theft — 10s ago</Popup>
        </Marker>
        <Marker position={[37.774, -122.421]}>
          <Popup>House Fire — 20m ago</Popup>
        </Marker>

        <MapEvents />
      </MapContainer>
    </div>
  );
}
