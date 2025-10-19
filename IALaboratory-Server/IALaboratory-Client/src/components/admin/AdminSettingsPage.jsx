// src/components/admin/AdminSettingsPage.jsx
import React, { useState, useEffect } from 'react';
import { FaSave, FaBell, FaLock, FaPalette, FaServer, FaUserShield, FaInfoCircle } from 'react-icons/fa';


const AdminSettingsPage = () => {
  const [activeTab, setActiveTab] = useState('general');
  const [loading, setLoading] = useState(false);
  const [notification, setNotification] = useState({ show: false, message: '', type: '' });
  
  // États pour les différents paramètres
  const [generalSettings, setGeneralSettings] = useState({
    siteName: 'AI Laboratory',
    siteDescription: 'Plateforme d\'entraînement de modèles d\'IA',
    adminEmail: 'admin@ailab.com',
    contactEmail: 'contact@ailab.com',
    maintenanceMode: false
  });
  
  const [notificationSettings, setNotificationSettings] = useState({
    emailNotifications: true,
    systemNotifications: true,
    requestUpdates: true,
    paymentAlerts: true
  });
  
  const [securitySettings, setSecuritySettings] = useState({
    sessionTimeout: 30,
    passwordMinLength: 8,
    requireTwoFactor: false,
    loginAttempts: 5
  });
  
  const [appearanceSettings, setAppearanceSettings] = useState({
    theme: 'dark',
    primaryColor: '#7c3aed',
    sidebarCollapsed: false
  });
  
  const [systemSettings, setSystemSettings] = useState({
    maxFileSize: 10,
    allowedFileTypes: '.csv,.json,.xlsx',
    maxConcurrentRequests: 3,
    autoCleanupDays: 30
  });

  const showNotification = (message, type = 'success') => {
    setNotification({ show: true, message, type });
    setTimeout(() => setNotification({ show: false, message: '', type: '' }), 3000);
  };

  const handleSaveSettings = async () => {
    setLoading(true);
    try {
      // Simuler un appel API
      await new Promise(resolve => setTimeout(resolve, 1000));
      
      showNotification('Paramètres sauvegardés avec succès', 'success');
    } catch (error) {
      showNotification('Erreur lors de la sauvegarde des paramètres', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleGeneralChange = (e) => {
    const { name, value, type, checked } = e.target;
    setGeneralSettings(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleNotificationChange = (e) => {
    const { name, checked } = e.target;
    setNotificationSettings(prev => ({
      ...prev,
      [name]: checked
    }));
  };

  const handleSecurityChange = (e) => {
    const { name, value, type, checked } = e.target;
    setSecuritySettings(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleAppearanceChange = (e) => {
    const { name, value, type, checked } = e.target;
    setAppearanceSettings(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleSystemChange = (e) => {
    const { name, value } = e.target;
    setSystemSettings(prev => ({
      ...prev,
      [name]: value
    }));
  };

  return (
    <div className="min-h-screen bg-dark-bg p-8">
    <div className="flex justify-between items-center mb-8">
            <h1 className="text-3xl font-bold text-white">Paramètres du système</h1>
            <button 
              onClick={handleSaveSettings}
              disabled={loading}
              className="flex items-center px-4 py-2 bg-purple-primary text-white rounded-lg hover:bg-purple-700 transition-colors disabled:opacity-50"
            >
              <FaSave className="mr-2" />
              {loading ? 'Sauvegarde...' : 'Sauvegarder'}
            </button>
          </div>
          
          {notification.show && (
            <div className={`mb-6 px-4 py-3 rounded-lg ${notification.type === 'success' ? 'bg-green-900 text-green-100' : 'bg-red-900 text-red-100'}`}>
              {notification.message}
            </div>
          )}
          
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-1 border border-gray-700">
            <div className="bg-dark-bg h-full rounded-lg overflow-hidden">
              {/* Onglets */}
              <div className="flex border-b border-gray-700">
                <button
                  onClick={() => setActiveTab('general')}
                  className={`px-6 py-3 font-medium text-sm ${activeTab === 'general' ? 'text-purple-primary border-b-2 border-purple-primary' : 'text-gray-400 hover:text-gray-300'}`}
                >
                  <FaInfoCircle className="inline mr-2" /> Général
                </button>
                <button
                  onClick={() => setActiveTab('notifications')}
                  className={`px-6 py-3 font-medium text-sm ${activeTab === 'notifications' ? 'text-purple-primary border-b-2 border-purple-primary' : 'text-gray-400 hover:text-gray-300'}`}
                >
                  <FaBell className="inline mr-2" /> Notifications
                </button>
                <button
                  onClick={() => setActiveTab('security')}
                  className={`px-6 py-3 font-medium text-sm ${activeTab === 'security' ? 'text-purple-primary border-b-2 border-purple-primary' : 'text-gray-400 hover:text-gray-300'}`}
                >
                  <FaLock className="inline mr-2" /> Sécurité
                </button>
                <button
                  onClick={() => setActiveTab('appearance')}
                  className={`px-6 py-3 font-medium text-sm ${activeTab === 'appearance' ? 'text-purple-primary border-b-2 border-purple-primary' : 'text-gray-400 hover:text-gray-300'}`}
                >
                  <FaPalette className="inline mr-2" /> Apparence
                </button>
                <button
                  onClick={() => setActiveTab('system')}
                  className={`px-6 py-3 font-medium text-sm ${activeTab === 'system' ? 'text-purple-primary border-b-2 border-purple-primary' : 'text-gray-400 hover:text-gray-300'}`}
                >
                  <FaServer className="inline mr-2" /> Système
                </button>
              </div>
              
              {/* Contenu des onglets */}
              <div className="p-6">
                {/* Onglet Général */}
                {activeTab === 'general' && (
                  <div className="space-y-6">
                    <div>
                      <h2 className="text-xl font-semibold text-white mb-4">Paramètres généraux</h2>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                          <label className="block text-gray-300 mb-2">Nom du site</label>
                          <input
                            type="text"
                            name="siteName"
                            value={generalSettings.siteName}
                            onChange={handleGeneralChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Email administrateur</label>
                          <input
                            type="email"
                            name="adminEmail"
                            value={generalSettings.adminEmail}
                            onChange={handleGeneralChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Email de contact</label>
                          <input
                            type="email"
                            name="contactEmail"
                            value={generalSettings.contactEmail}
                            onChange={handleGeneralChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Description du site</label>
                          <textarea
                            name="siteDescription"
                            value={generalSettings.siteDescription}
                            onChange={handleGeneralChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                            rows="3"
                          />
                        </div>
                        
                        <div className="flex items-center">
                          <input
                            type="checkbox"
                            name="maintenanceMode"
                            checked={generalSettings.maintenanceMode}
                            onChange={handleGeneralChange}
                            className="w-4 h-4 text-purple-primary bg-gray-800 border-gray-600 rounded focus:ring-purple-500"
                          />
                          <label className="ml-2 text-gray-300">Mode maintenance</label>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
                
                {/* Onglet Notifications */}
                {activeTab === 'notifications' && (
                  <div className="space-y-6">
                    <div>
                      <h2 className="text-xl font-semibold text-white mb-4">Paramètres de notification</h2>
                      
                      <div className="space-y-4">
                        <div className="flex items-center">
                          <input
                            type="checkbox"
                            name="emailNotifications"
                            checked={notificationSettings.emailNotifications}
                            onChange={handleNotificationChange}
                            className="w-4 h-4 text-purple-primary bg-gray-800 border-gray-600 rounded focus:ring-purple-500"
                          />
                          <label className="ml-2 text-gray-300">Notifications par email</label>
                        </div>
                        
                        <div className="flex items-center">
                          <input
                            type="checkbox"
                            name="systemNotifications"
                            checked={notificationSettings.systemNotifications}
                            onChange={handleNotificationChange}
                            className="w-4 h-4 text-purple-primary bg-gray-800 border-gray-600 rounded focus:ring-purple-500"
                          />
                          <label className="ml-2 text-gray-300">Notifications système</label>
                        </div>
                        
                        <div className="flex items-center">
                          <input
                            type="checkbox"
                            name="requestUpdates"
                            checked={notificationSettings.requestUpdates}
                            onChange={handleNotificationChange}
                            className="w-4 h-4 text-purple-primary bg-gray-800 border-gray-600 rounded focus:ring-purple-500"
                          />
                          <label className="ml-2 text-gray-300">Mises à jour des demandes</label>
                        </div>
                        
                        <div className="flex items-center">
                          <input
                            type="checkbox"
                            name="paymentAlerts"
                            checked={notificationSettings.paymentAlerts}
                            onChange={handleNotificationChange}
                            className="w-4 h-4 text-purple-primary bg-gray-800 border-gray-600 rounded focus:ring-purple-500"
                          />
                          <label className="ml-2 text-gray-300">Alertes de paiement</label>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
                
                {/* Onglet Sécurité */}
                {activeTab === 'security' && (
                  <div className="space-y-6">
                    <div>
                      <h2 className="text-xl font-semibold text-white mb-4">Paramètres de sécurité</h2>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                          <label className="block text-gray-300 mb-2">Durée de session (minutes)</label>
                          <input
                            type="number"
                            name="sessionTimeout"
                            value={securitySettings.sessionTimeout}
                            onChange={handleSecurityChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Longueur minimale du mot de passe</label>
                          <input
                            type="number"
                            name="passwordMinLength"
                            value={securitySettings.passwordMinLength}
                            onChange={handleSecurityChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Tentatives de connexion maximales</label>
                          <input
                            type="number"
                            name="loginAttempts"
                            value={securitySettings.loginAttempts}
                            onChange={handleSecurityChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div className="flex items-center">
                          <input
                            type="checkbox"
                            name="requireTwoFactor"
                            checked={securitySettings.requireTwoFactor}
                            onChange={handleSecurityChange}
                            className="w-4 h-4 text-purple-primary bg-gray-800 border-gray-600 rounded focus:ring-purple-500"
                          />
                          <label className="ml-2 text-gray-300">Exiger l'authentification à deux facteurs</label>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
                
                {/* Onglet Apparence */}
                {activeTab === 'appearance' && (
                  <div className="space-y-6">
                    <div>
                      <h2 className="text-xl font-semibold text-white mb-4">Paramètres d'apparence</h2>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                          <label className="block text-gray-300 mb-2">Thème</label>
                          <select
                            name="theme"
                            value={appearanceSettings.theme}
                            onChange={handleAppearanceChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          >
                            <option value="dark">Sombre</option>
                            <option value="light">Clair</option>
                            <option value="system">Système</option>
                          </select>
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Couleur principale</label>
                          <div className="flex items-center">
                            <input
                              type="color"
                              name="primaryColor"
                              value={appearanceSettings.primaryColor}
                              onChange={handleAppearanceChange}
                              className="w-10 h-10 border-0 bg-transparent cursor-pointer"
                            />
                            <span className="ml-2 text-gray-300">{appearanceSettings.primaryColor}</span>
                          </div>
                        </div>
                        
                        <div className="flex items-center">
                          <input
                            type="checkbox"
                            name="sidebarCollapsed"
                            checked={appearanceSettings.sidebarCollapsed}
                            onChange={handleAppearanceChange}
                            className="w-4 h-4 text-purple-primary bg-gray-800 border-gray-600 rounded focus:ring-purple-500"
                          />
                          <label className="ml-2 text-gray-300">Barre latérale réduite par défaut</label>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
                
                {/* Onglet Système */}
                {activeTab === 'system' && (
                  <div className="space-y-6">
                    <div>
                      <h2 className="text-xl font-semibold text-white mb-4">Paramètres système</h2>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                          <label className="block text-gray-300 mb-2">Taille maximale de fichier (MB)</label>
                          <input
                            type="number"
                            name="maxFileSize"
                            value={systemSettings.maxFileSize}
                            onChange={handleSystemChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Types de fichiers autorisés</label>
                          <input
                            type="text"
                            name="allowedFileTypes"
                            value={systemSettings.allowedFileTypes}
                            onChange={handleSystemChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Demandes simultanées maximales</label>
                          <input
                            type="number"
                            name="maxConcurrentRequests"
                            value={systemSettings.maxConcurrentRequests}
                            onChange={handleSystemChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Nettoyage automatique après (jours)</label>
                          <input
                            type="number"
                            name="autoCleanupDays"
                            value={systemSettings.autoCleanupDays}
                            onChange={handleSystemChange}
                            className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
  );
};

export default AdminSettingsPage;