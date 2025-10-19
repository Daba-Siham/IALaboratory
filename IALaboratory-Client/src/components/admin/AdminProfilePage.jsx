// src/components/admin/AdminProfilePage.jsx
import React, { useState, useEffect } from 'react';
import { FaUser, FaEnvelope, FaPhone, FaLock, FaSave, FaEdit, FaTimes, FaCalendarAlt, FaShieldAlt } from 'react-icons/fa';
import { useAuth } from '../../context/AuthContext';
import api from "../../api/http";
import { adminService } from '../../api/adminService';

const AdminProfilePage = () => {
  const { user, updateUser } = useAuth();
  const [loading, setLoading] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [notification, setNotification] = useState({ show: false, message: '', type: '' });
  
  const [formData, setFormData] = useState({
    nom: '',
    prenom: '',
    email: '',
    telephone: '',
    currentPassword: '',
    newPassword: '',
    confirmPassword: ''
  });

  useEffect(() => {
    if (user) {
      setFormData({
        nom: user.nom,
        prenom: user.prenom,
        email: user.email,
        telephone: user.telephone,
        currentPassword: '',
        newPassword: '',
        confirmPassword: ''
      });
    }
  }, [user]);

  const showNotification = (message, type = 'success') => {
    setNotification({ show: true, message, type });
    setTimeout(() => setNotification({ show: false, message: '', type: '' }), 3000);
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      // Vérification des mots de passe
      if (formData.newPassword && formData.newPassword !== formData.confirmPassword) {
        showNotification("Les nouveaux mots de passe ne correspondent pas", "error");
        setLoading(false);
        return;
      }

      // NOUVELLE VALIDATION
      if (formData.newPassword && !formData.currentPassword) {
        showNotification("Veuillez entrer votre mot de passe actuel pour le modifier", "error");
        setLoading(false);
        return;
      }

      // Appel API backend pour mettre à jour le profil
      const res = await adminService.updateProfile({
        nom: formData.nom,
        prenom: formData.prenom,
        email: formData.email,
        telephone: formData.telephone,
        currentPassword: formData.currentPassword,
        newPassword: formData.newPassword,
      });

      if (res.status === "error") {
        showNotification(res.message || "Erreur lors de la mise à jour", "error");
      } else {
        updateUser(res.user);
        showNotification("Profil mis à jour avec succès", "success");
        setEditMode(false);
      }
    } catch (error) {
      console.error(error);
      showNotification("Erreur serveur lors de la mise à jour", "error");
    } finally {
      setLoading(false);
    }
  };


  const toggleEditMode = () => {
    if (editMode) {
      // Réinitialiser les données si on annule
      setFormData({
        nom: user.nom,
        prenom: user.prenom,
        email: user.email,
        telephone: user.telephone,
        currentPassword: '',
        newPassword: '',
        confirmPassword: ''
      });
    }
    setEditMode(!editMode);
  };

  return (
        <div className="p-8">
          <div className="flex justify-between items-center mb-8">
            <h1 className="text-3xl font-bold text-white">Mon profil</h1>
            <button 
              onClick={toggleEditMode}
              className="flex items-center px-4 py-2 bg-purple-primary text-white rounded-lg hover:bg-purple-700 transition-colors"
            >
              {editMode ? (
                <>
                  <FaTimes className="mr-2" /> Annuler
                </>
              ) : (
                <>
                  <FaEdit className="mr-2" /> Modifier
                </>
              )}
            </button>
          </div>
          
          {notification.show && (
            <div className={`mb-6 px-4 py-3 rounded-lg ${notification.type === 'success' ? 'bg-green-900 text-green-100' : 'bg-red-900 text-red-100'}`}>
              {notification.message}
            </div>
          )}
          
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-1 border border-gray-700">
            <div className="bg-dark-bg h-full rounded-lg overflow-hidden">
              <div className="p-6">
                <div className="flex flex-col md:flex-row">
                  <div className="md:w-1/3 flex flex-col items-center mb-6 md:mb-0">
                    <div className="w-32 h-32 bg-teal-500 rounded-full flex items-center justify-center mb-4">
                      <span className="text-white text-4xl font-bold">{user?.nom?.charAt(0)}</span>
                    </div>
                    <h2 className="text-xl font-semibold text-white">{user?.prenom} {user?.nom}</h2>
                    <p className="text-gray-400">Administrateur</p>
                  </div>
                  
                  <div className="md:w-2/3">
                    <form onSubmit={handleSaveProfile}>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                          <label className="block text-gray-300 mb-2">Nom</label>
                          <div className="relative">
                            <FaUser className="absolute left-3 top-3 text-gray-400" />
                            <input
                              type="text"
                              name="nom"
                              value={formData.nom}
                              onChange={handleChange}
                              disabled={!editMode}
                              className="w-full pl-10 pr-4 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500 disabled:opacity-70"
                            />
                          </div>
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Prénom</label>
                          <div className="relative">
                            <FaUser className="absolute left-3 top-3 text-gray-400" />
                            <input
                              type="text"
                              name="prenom"
                              value={formData.prenom}
                              onChange={handleChange}
                              disabled={!editMode}
                              className="w-full pl-10 pr-4 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500 disabled:opacity-70"
                            />
                          </div>
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Email</label>
                          <div className="relative">
                            <FaEnvelope className="absolute left-3 top-3 text-gray-400" />
                            <input
                              type="email"
                              name="email"
                              value={formData.email}
                              onChange={handleChange}
                              disabled={!editMode}
                              className="w-full pl-10 pr-4 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500 disabled:opacity-70"
                            />
                          </div>
                        </div>
                        
                        <div>
                          <label className="block text-gray-300 mb-2">Téléphone</label>
                          <div className="relative">
                            <FaPhone className="absolute left-3 top-3 text-gray-400" />
                            <input
                              type="tel"
                              name="telephone"
                              value={formData.telephone}
                              onChange={handleChange}
                              disabled={!editMode}
                              className="w-full pl-10 pr-4 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500 disabled:opacity-70"
                            />
                          </div>
                        </div>
                        
                        {editMode && (
  <>
                          <div>
                            <label className="block text-gray-300 mb-2">
                              Mot de passe actuel <span className="text-red-500">*</span>
                            </label>
                            <div className="relative">
                              <FaLock className="absolute left-3 top-3 text-gray-400" />
                              <input
                                type="password"
                                name="currentPassword"
                                value={formData.currentPassword}
                                onChange={handleChange}
                                className="w-full pl-10 pr-4 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                                placeholder="Requis pour modifier le mot de passe"
                              />
                            </div>
                            {formData.newPassword && !formData.currentPassword && (
                              <p className="text-red-500 text-sm mt-1">Requis pour modifier le mot de passe</p>
                            )}
                          </div>
                            
                            <div>
                              <label className="block text-gray-300 mb-2">Nouveau mot de passe</label>
                              <div className="relative">
                                <FaLock className="absolute left-3 top-3 text-gray-400" />
                                <input
                                  type="password"
                                  name="newPassword"
                                  value={formData.newPassword}
                                  onChange={handleChange}
                                  className="w-full pl-10 pr-4 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                                  placeholder="Laisser vide pour ne pas changer"
                                />
                              </div>
                            </div>
                            
                            <div>
                              <label className="block text-gray-300 mb-2">Confirmer le nouveau mot de passe</label>
                              <div className="relative">
                                <FaLock className="absolute left-3 top-3 text-gray-400" />
                                <input
                                  type="password"
                                  name="confirmPassword"
                                  value={formData.confirmPassword}
                                  onChange={handleChange}
                                  className="w-full pl-10 pr-4 py-2 bg-gray-800 text-white rounded focus:outline-none focus:ring-2 focus:ring-purple-500"
                                  placeholder="Laisser vide pour ne pas changer"
                                />
                              </div>
                            </div>
                          </>
                        )}
                      </div>
                      
                      {editMode && (
                        <div className="mt-6 flex justify-end">
                          <button
                            type="submit"
                            disabled={loading}
                            className="flex items-center px-4 py-2 bg-purple-primary text-white rounded-lg hover:bg-purple-700 transition-colors disabled:opacity-50"
                          >
                            <FaSave className="mr-2" />
                            {loading ? 'Sauvegarde...' : 'Sauvegarder'}
                          </button>
                        </div>
                      )}
                    </form>
                  </div>
                </div>
                
                <div className="mt-8 pt-6 border-t border-gray-700">
                  <h3 className="text-lg font-semibold text-white mb-4">Informations du compte</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="bg-gray-800 p-4 rounded-lg">
                      <p className="text-gray-400 text-sm">Rôle</p>
                      <p className="text-white flex items-center">
                        <FaShieldAlt className="mr-2 text-purple-500" />
                        Administrateur
                      </p>
                    </div>
                    <div className="bg-gray-800 p-4 rounded-lg">
                      <p className="text-gray-400 text-sm">Date de création</p>
                      <p className="text-white flex items-center">
                        <FaCalendarAlt className="mr-2 text-purple-500" />
                        {new Date(user?.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
  );
};

export default AdminProfilePage;