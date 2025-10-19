// src/components/admin/AdminDashboardPage.jsx
import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { FaUsers, FaClipboardList, FaChartLine, FaClock, FaCheck, FaTimes, FaDollarSign, FaArrowRight, FaDatabase, FaSync, FaExclamationTriangle } from 'react-icons/fa';
import { adminService } from '../../api/adminService';

const AdminDashboardPage = () => {
  const [stats, setStats] = useState({
    totalUsers: 0,
    totalDatasets: 0,
    pendingRequests: 0,
    acceptedRequests: 0,
    rejectedRequests: 0,
    feeRequests: 0
  });
  const [recentRequests, setRecentRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [modelsStats, setModelsStats] = useState({
    SLP: 0,
    MLP: 0,
    CNN: 0
  });
  const [lastUpdated, setLastUpdated] = useState(null);
  const [isAdmin, setIsAdmin] = useState(false);
  const [apiErrors, setApiErrors] = useState({
    users: null,
    requests: null,
    notifications: null
  });

  // Fonction pour charger les données depuis le backend
  const fetchData = async () => {
    setLoading(true);
    setError(null);
    setApiErrors({ users: null, requests: null, notifications: null });
    
    try {
      // Vérifier si l'utilisateur est admin
      const adminCheck = await adminService.checkAdminRole();
      setIsAdmin(adminCheck);
      
      if (!adminCheck) {
        setError("Vous n'avez pas les droits d'administrateur pour accéder à cette page");
        setLoading(false);
        return;
      }
      
      // Récupérer toutes les données en parallèle avec gestion d'erreur individuelle
      const [users, requests,datasets, notifications] = await Promise.allSettled([
        adminService.getAllUsers(),
        adminService.getAllTrainingRequests(),
        adminService.getAllDatasets(),  
        adminService.getAllNotifications()
      ]);
      
      // Traiter les résultats
      const usersData = users.status === 'fulfilled' ? (users.value.items || []) : [];
      const requestsData = requests.status === 'fulfilled' ? requests.value : [];
      const datasetsData = datasets.status === 'fulfilled' ? datasets.value : [];
      const notificationsData = notifications.status === 'fulfilled' ? notifications.value : [];
      
      // Stocker les erreurs individuelles
      setApiErrors({
        users: users.status === 'rejected' ? users.reason.message : null,
        requests: requests.status === 'rejected' ? requests.reason.message : null,
        notifications: notifications.status === 'rejected' ? notifications.reason.message : null
      });
      
      // Calculer les statistiques
      const totalUsers = usersData.length;
      const pendingRequests = requestsData.filter(req => req.status === 'pending').length;
      const acceptedRequests = requestsData.filter(req => req.status === 'accepted').length;
      const rejectedRequests = requestsData.filter(req => req.status === 'rejected').length;
      const feeRequests = requestsData.filter(req => req.status === 'payment_requested').length;
      
      // Pour les datasets, compter les datasets uniques
      const datasetIds = new Set(requestsData.map(req => req.dataset_id));
      const totalDatasets = datasetsData.length;
      
      setStats({
        totalUsers,
        totalDatasets,
        pendingRequests,
        acceptedRequests,
        rejectedRequests,
        feeRequests
      });
      
      // Calculer les statistiques des modèles
      const modelCounts = { SLP: 0, MLP: 0, CNN: 0 };
      
      // Enrichir les demandes avec les informations utilisateur et modèles
      const enrichedRequests = requestsData.slice(0, 5).map(req => {
        const user = usersData.find(u => u.user_id === req.user_id);
        const modelNames = (req.models || []).map(m => m.name).filter(Boolean);
        modelNames.forEach(n => {
          if (n === 'SLP') modelCounts.SLP++;
          else if (n === 'MLP') modelCounts.MLP++;
          else if (n === 'CNN') modelCounts.CNN++;
        });
        return {
          ...req,
          user: user ? `${user.prenom} ${user.nom}` : 'Utilisateur inconnu',
          userEmail: user?.email || '',
          dataset: req.dataset?.name || 'Dataset inconnu',
          models: modelNames,
          modelCount: modelNames.length
        };
      });
      setModelsStats(modelCounts);
      setRecentRequests(enrichedRequests);
      setLastUpdated(new Date());
    } catch (err) {
      console.error('Erreur lors du chargement des données:', err);
      setError(`Impossible de charger les données du tableau de bord: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const getStatusBadge = (status) => {
    switch (status) {
      case "pending":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-yellow-900 text-yellow-100">
            En attente
          </span>
        );
      case "accepted":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-green-900 text-green-100">
            Acceptée
          </span>
        );
      case "rejected":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-red-900 text-red-100">
            Refusée
          </span>
        );
      case "payment_requested":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-blue-900 text-blue-100">
            Paiement requis
          </span>
        );
      case "completed":
      case "done":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-purple-900 text-purple-100">
            Terminée
          </span>
        );
      default:
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-gray-700 text-gray-200">
            Inconnu
          </span>
        );
    }
  };

  const handleRefresh = () => {
    if (!loading) {
      fetchData();
    }
  };

  return (
        <div className="min-h-screen bg-dark-bg p-8">
          <div className="flex justify-between items-center mb-8">
            <h1 className="text-3xl font-bold text-white">Tableau de bord administrateur</h1>
            <button 
              onClick={handleRefresh}
              className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 px-4 py-2 rounded-lg text-white"
            >
              <FaSync /> Actualiser
            </button>
          </div>
          
          {error && (
            <div className="bg-red-900/30 border border-red-700 text-red-300 px-4 py-3 rounded-lg mb-6">
              {error}
            </div>
          )}
          
          {lastUpdated && (
            <div className="text-gray-400 text-sm mb-6">
              Dernière mise à jour: {lastUpdated.toLocaleString()}
            </div>
          )}
          
          {/* Cartes de statistiques */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-6 gap-6 mb-8">
            <div className="bg-gradient-to-br from-purple-900 to-purple-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6 flex flex-col">
                <div className="flex items-center mb-4">
                  <div className="p-3 bg-purple-800 rounded-lg mr-4">
                    <FaUsers className="text-xl text-white" />
                  </div>
                  <div>
                    <p className="text-gray-400">Utilisateurs</p>
                    <p className="text-2xl font-bold text-white">{loading ? '...' : stats.totalUsers}</p>
                  </div>
                </div>
              </div>
            </div>
            
            <div className="bg-gradient-to-br from-cyan-900 to-cyan-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6 flex flex-col">
                <div className="flex items-center mb-4">
                  <div className="p-3 bg-cyan-800 rounded-lg mr-4">
                    <FaDatabase className="text-xl text-white" />
                  </div>
                  <div>
                    <p className="text-gray-400">Datasets</p>
                    <p className="text-2xl font-bold text-white">{loading ? '...' : stats.totalDatasets}</p>
                  </div>
                </div>
              </div>
            </div>
            
            <div className="bg-gradient-to-br from-yellow-900 to-yellow-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6 flex flex-col">
                <div className="flex items-center mb-4">
                  <div className="p-3 bg-yellow-800 rounded-lg mr-4">
                    <FaClock className="text-xl text-white" />
                  </div>
                  <div>
                    <p className="text-gray-400">En attente</p>
                    <p className="text-2xl font-bold text-white">{loading ? '...' : stats.pendingRequests}</p>
                  </div>
                </div>
              </div>
            </div>
            
            <div className="bg-gradient-to-br from-green-900 to-green-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6 flex flex-col">
                <div className="flex items-center mb-4">
                  <div className="p-3 bg-green-800 rounded-lg mr-4">
                    <FaCheck className="text-xl text-white" />
                  </div>
                  <div>
                    <p className="text-gray-400">Acceptées</p>
                    <p className="text-2xl font-bold text-white">{loading ? '...' : stats.acceptedRequests}</p>
                  </div>
                </div>
              </div>
            </div>
            
            <div className="bg-gradient-to-br from-red-900 to-red-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6 flex flex-col">
                <div className="flex items-center mb-4">
                  <div className="p-3 bg-red-800 rounded-lg mr-4">
                    <FaTimes className="text-xl text-white" />
                  </div>
                  <div>
                    <p className="text-gray-400">Refusées</p>
                    <p className="text-2xl font-bold text-white">{loading ? '...' : stats.rejectedRequests}</p>
                  </div>
                </div>
              </div>
            </div>
            
            <div className="bg-gradient-to-br from-blue-900 to-blue-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6 flex flex-col">
                <div className="flex items-center mb-4">
                  <div className="p-3 bg-blue-800 rounded-lg mr-4">
                    <FaDollarSign className="text-xl text-white" />
                  </div>
                  <div>
                    <p className="text-gray-400">Paiement requis</p>
                    <p className="text-2xl font-bold text-white">{loading ? '...' : stats.feeRequests}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
          
          {/* Statistiques des modèles */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div className="bg-gradient-to-br from-indigo-900 to-indigo-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6">
                <h3 className="text-lg font-semibold text-white mb-4">Modèles SLP</h3>
                <p className="text-3xl font-bold text-white">{loading ? '...' : modelsStats.SLP}</p>
                <p className="text-gray-400 text-sm mt-2">Single Layer Perceptron</p>
              </div>
            </div>
            
            <div className="bg-gradient-to-br from-pink-900 to-pink-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6">
                <h3 className="text-lg font-semibold text-white mb-4">Modèles MLP</h3>
                <p className="text-3xl font-bold text-white">{loading ? '...' : modelsStats.MLP}</p>
                <p className="text-gray-400 text-sm mt-2">Multi Layer Perceptron</p>
              </div>
            </div>
            
            <div className="bg-gradient-to-br from-teal-900 to-teal-700 rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg">
              <div className="bg-dark-bg h-full rounded-lg p-6">
                <h3 className="text-lg font-semibold text-white mb-4">Modèles CNN</h3>
                <p className="text-3xl font-bold text-white">{loading ? '...' : modelsStats.CNN}</p>
                <p className="text-gray-400 text-sm mt-2">Convolutional Neural Network</p>
              </div>
            </div>
          </div>
          
          {/* Dernières demandes */}
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-1 border border-gray-700">
            <div className="bg-dark-bg h-full rounded-lg p-6">
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-xl font-bold text-white">Dernières demandes</h2>
                <Link to="/admin/requests" className="text-blue-400 hover:text-blue-300 flex items-center">
                  Voir tout <FaArrowRight className="ml-2" />
                </Link>
              </div>
              
              {loading ? (
                <div className="p-8 text-center">
                  <p className="text-gray-400">Chargement des demandes...</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-700">
                    <thead className="bg-gray-800">
                      <tr>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Utilisateur</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Dataset</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Modèles</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Statut</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Date</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-700">
                      {recentRequests.map((request) => (
                        <tr key={request.request_id} className="hover:bg-gray-800">
                          <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-white">
                            <div>
                              <div>{request.user}</div>
                              <div className="text-xs text-gray-400">{request.userEmail}</div>
                            </div>
                          </td>
                          <td className="px-6 py-4 text-sm text-gray-300">{request.dataset}</td>
                          <td className="px-6 py-4 text-sm text-gray-300">
                            <div className="flex flex-wrap gap-1">
                              {request.models.map((model, index) => (
                                <span key={index} className="px-2 py-1 text-xs rounded-full bg-gray-700 text-gray-300">
                                  {model}
                                </span>
                              ))}
                            </div>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            {getStatusBadge(request.status)}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                            {request.created_at ? new Date(request.created_at).toLocaleDateString() : 'N/A'}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                            <Link 
                              to={`/admin/requests/${request.request_id}`} 
                              className="text-blue-400 hover:text-blue-300"
                            >
                              Voir
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
          
          {/* Section d'information */}
          <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-1 border border-gray-700 mt-8">
            <div className="bg-dark-bg h-full rounded-lg p-6">
              <h2 className="text-xl font-bold text-white mb-4">Comment gérer les demandes ?</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 bg-gray-800/50 rounded-lg">
                  <div className="text-purple-primary font-bold text-lg mb-2">1. Analyse</div>
                  <p className="text-gray-400 text-sm">Examinez les détails de chaque demande, y compris les hyperparamètres et les données d'entraînement</p>
                </div>
                <div className="p-4 bg-gray-800/50 rounded-lg">
                  <div className="text-purple-primary font-bold text-lg mb-2">2. Décision</div>
                  <p className="text-gray-400 text-sm">Acceptez, refusez ou demandez des frais pour chaque demande en fonction de l'analyse</p>
                </div>
                <div className="p-4 bg-gray-800/50 rounded-lg">
                  <div className="text-purple-primary font-bold text-lg mb-2">3. Notification</div>
                  <p className="text-gray-400 text-sm">L'utilisateur reçoit automatiquement une notification concernant votre décision</p>
                </div>
              </div>
            </div>
          </div>
        </div>
  );
};

export default AdminDashboardPage;