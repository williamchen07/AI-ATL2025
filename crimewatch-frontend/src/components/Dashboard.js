import React, { useState } from 'react';
import MapView from './MapView';
import BottomNav from './BottomNav';
import { useNavigate } from 'react-router-dom';

export default function Dashboard() {
  const [tab, setTab] = useState('evac'); // 'evac' or 'safe'
  const navigate = useNavigate();

  return (
    <div className="screen">
      <header className="topbar">
        <button className="menu-btn" aria-label="menu">☰</button>
        <h1 className="title">CrimeWatch</h1>
        <img className="avatar" alt="user" src="https://placehold.co/40x40" />
      </header>

      <div className="content">
        <button className="nearby-btn">Activity Near You</button>

        <div className="map-card">
          <MapView />
        </div>

        <div className="tab-controls">
          <button className={`tab ${tab === 'evac' ? 'active' : ''}`} onClick={() => setTab('evac')}>Find Evacuation Route</button>
          <button className={`tab ${tab === 'safe' ? 'active' : ''}`} onClick={() => setTab('safe')}>Find Safe Areas</button>
        </div>

        <div className="route-list">
          <button className="route-item">Suggested Route: Police Station</button>
          <button className="route-item">Route to Nearest Bomb Shelter</button>
          <button className="route-item">Route to Home</button>
          <button className="report-btn" onClick={() => alert('Report flow (mock)')}>Report Crime</button>
        </div>
      </div>

      <BottomNav onGoActivities={() => navigate('/activities')} />
    </div>
  );
}
