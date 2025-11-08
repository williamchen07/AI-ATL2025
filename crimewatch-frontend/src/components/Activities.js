import React, { useState } from 'react';
import BottomNav from './BottomNav';
import { useNavigate } from 'react-router-dom';

const initialActivities = [
  { id: 1, type: 'Armed Theft', time: '10s', addr: '40 Techwood Dr', severity: 'High' },
  { id: 2, type: 'House Fire', time: '20m', addr: '5 Bobby Dodd Way', severity: 'Mid' },
];

export default function Activities() {
  const [filter, setFilter] = useState('All Crimes');
  const navigate = useNavigate();

  const filtered = initialActivities.filter(a => filter === 'All Crimes' ? true : (filter === 'High' ? a.severity === 'High' : a.severity === filter));

  return (
    <div className="screen">
      <header className="topbar">
        <button className="menu-btn" onClick={() => navigate('/')}>←</button>
        <h1 className="title">Activity</h1>
        <div style={{ width: 40 }} />
      </header>

      <div className="content">
        <div className="filters">
          {['All Crimes','High','Mid','Low'].map(f => (
            <button key={f} className={`filter ${filter===f ? 'selected' : ''}`} onClick={() => setFilter(f)}>{f}</button>
          ))}
        </div>

        <div className="activity-list">
          {filtered.map(a => (
            <div className="activity-item" key={a.id}>
              <div className="dot" aria-hidden style={{background: a.severity === 'High' ? '#e53935' : '#f57c00'}} />
              <div>
                <div className="activity-title">{a.type} Reported <span className="activity-time">{a.time}</span></div>
                <div className="activity-addr">{a.addr}</div>
              </div>
              <img alt="" src="https://placehold.co/48x48" className="thumb" />
            </div>
          ))}
        </div>
      </div>

      <BottomNav />
    </div>
  );
}
