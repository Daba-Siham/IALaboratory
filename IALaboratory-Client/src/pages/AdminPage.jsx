// src/pages/AdminPage.jsx
import React from 'react';
import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import AdminNavbar from '../components/admin/AdminNavbar';
import AdminSidebar from '../components/admin/AdminSidebar';
import AdminDashboardPage from '../components/admin/AdminDashboardPage';
import AdminUsersPage from '../components/admin/AdminUsersPage';
import AdminRequestsPage from '../components/admin/AdminRequestsPage';
import AdminRequestDetailPage from '../components/admin/AdminRequestDetailPage';
import AdminSettingsPage from '../components/admin/AdminSettingsPage';
import AdminProfilePage from '../components/admin/AdminProfilePage'; 
import AdminDefaultsPage from '../components/admin/AdminDefaultsPage';

const AdminPage = () => {
  const location = useLocation();

  if (location.pathname === '/admin') {
    return <Navigate to="/admin/dashboard" replace />;
  }

  return (
    <div className="flex min-h-screen w-full bg-dark-bg">
      <AdminSidebar />
      <div className="flex-1 flex flex-col w-full">
        <AdminNavbar />
        <main className="flex-1 w-full p-4 overflow-y-auto">
          <Routes>
            <Route path="dashboard" element={<AdminDashboardPage />} />
            <Route path="users" element={<AdminUsersPage />} />
            <Route path="requests" element={<AdminRequestsPage />} />
            <Route path="requests/:requestId" element={<AdminRequestDetailPage />} />
            <Route path="defaults" element={<AdminDefaultsPage />} />
            <Route path="settings" element={<AdminSettingsPage />} />
            <Route path="profile" element={<AdminProfilePage />} />
            <Route path="*" element={<Navigate to="/admin/dashboard" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
};

export default AdminPage;
