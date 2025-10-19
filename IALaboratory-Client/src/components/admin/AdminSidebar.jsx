// src/components/admin/AdminSidebar.jsx
import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { FaTachometerAlt, FaUsers, FaClipboardList, FaCog } from 'react-icons/fa';

const AdminSidebar = () => {
  const location = useLocation();
  
  const isActive = (path) => {
    return location.pathname === path;
  };
  
  const menuItems = [
    { path: '/admin/dashboard', icon: FaTachometerAlt, label: 'Tableau de bord', id: 'dashboard' },
    { path: '/admin/users', icon: FaUsers, label: 'Utilisateurs', id: 'users' },
    { path: '/admin/requests', icon: FaClipboardList, label: 'Demandes', id: 'requests' },
    { path: '/admin/defaults', icon: FaClipboardList, label: 'Gestion des hyperparamètres', id: 'defaults' },
    { path: '/admin/settings', icon: FaCog, label: 'Paramètres', id: 'settings' }
  ];

  return (
    <aside className="w-64 bg-dark-sidebar min-h-screen flex flex-col">
      <div className="p-4">
        <div className="flex items-center space-x-2">
          <div className="w-8 h-8 bg-purple-primary rounded-lg flex items-center justify-center">
            <span className="text-white font-bold text-sm">IA</span>
          </div>
          <span className="text-white font-semibold text-lg">Admin Panel</span>
        </div>
      </div>
      
      <nav className="flex-1 px-2 py-4">
        <ul>
          {menuItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;
            
            return (
              <li key={item.id} className="mb-1">
                <Link
                  to={item.path}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-left transition-colors ${
                    isActive 
                      ? 'bg-purple-primary text-white' 
                      : 'text-gray-300 hover:bg-gray-700 hover:text-white'
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <Icon className="w-5 h-5" />
                    <span className="text-sm">{item.label}</span>
                  </div>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
      
      <div className="p-4 border-t border-gray-700">
        <div className="text-xs text-gray-500">
          <div>Powered by</div>
          <div className="text-purple-primary">AI Laboratory</div>
        </div>
      </div>
    </aside>
  );
};

export default AdminSidebar;