import React from 'react';
import { useNavigate } from 'react-router-dom';

export default function BottomNav({ onGoActivities }) {
  const navigate = useNavigate();
  return (
    <nav className="bottom-nav" role="navigation" aria-label="Main">
      <button className="nav-btn" onClick={() => navigate('/')}>🏠</button>
      <button className="nav-btn" onClick={() => navigate('/activities')}>🔍</button>
      <button className="nav-btn" onClick={() => alert('swap')}>⇆</button>
      <button className="nav-btn" onClick={() => alert('files')}>📁</button>
    </nav>
  );
}
