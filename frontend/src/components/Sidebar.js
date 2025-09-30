import React from 'react';
import { Link, useLocation } from 'react-router-dom';

function Sidebar() {
  const location = useLocation();

  const menuItems = [
    { path: '/dashboard', label: 'Dashboard', icon: '📊' },
    { path: '/epidemiology', label: 'Epidemiology', icon: '🦠' },
    { path: '/immunization', label: 'Immunization', icon: '💉' },
    { path: '/cold-chain', label: 'Cold Chain', icon: '❄️' },
    { path: '/inventory', label: 'Inventory', icon: '📦' },
    { path: '/facilities', label: 'Facilities', icon: '🏥' },
    { path: '/alerts', label: 'Alerts', icon: '🚨' },
    { path: '/analytics', label: 'Analytics', icon: '📈' },
  ];

  return (
    <nav className="nav flex-column">
      {menuItems.map((item) => (
        <Link
          key={item.path}
          to={item.path}
          className={`nav-link ${location.pathname === item.path ? 'active' : ''}`}
        >
          <span className="me-2">{item.icon}</span>
          {item.label}
        </Link>
      ))}
    </nav>
  );
}

export default Sidebar;