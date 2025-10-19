import React, { useState, useEffect } from "react";
import { 
  FaUser, FaEnvelope, FaPhone, FaCalendar, FaDatabase, FaChartLine, 
  FaRobot, FaFileInvoice, FaEdit, FaSave, FaTimes, FaSpinner 
} from "react-icons/fa";
import axios from "axios";

const API_BASE = "http://localhost:5000/api";

const ProfilPage = ({ setCurrentPage }) => {
  const [user, setUser] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [editMode, setEditMode] = useState(false);
  const [formData, setFormData] = useState({
    nom: "",
    prenom: "",
    email: "",
    telephone: ""
  });
  const [updateSuccess, setUpdateSuccess] = useState(false);
  const [updateError, setUpdateError] = useState("");
  const [updating, setUpdating] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Récupérer les infos utilisateur
        const userRes = await axios.get(`${API_BASE}/auth/me`, {
          headers: { Authorization: `Bearer ${localStorage.getItem("token")}` }
        });
        setUser(userRes.data);
        setFormData({
          nom: userRes.data.nom,
          prenom: userRes.data.prenom,
          email: userRes.data.email,
          telephone: userRes.data.telephone
        });

        // Récupérer les statistiques
        const statsRes = await axios.get(`${API_BASE}/admin/users/me/stats`, {
          headers: { Authorization: `Bearer ${localStorage.getItem("token")}` }
        });

        setStats(statsRes.data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setUpdating(true);
    setUpdateSuccess(false);
    setUpdateError("");
    
    try {
      await axios.put(`${API_BASE}/auth/me`, formData, {
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` }
      });
      setUpdateSuccess(true);
      setUser(prev => ({ ...prev, ...formData }));
      setEditMode(false);
    } catch (err) {
      console.error(err);
      setUpdateError("Erreur lors de la mise à jour du profil.");
    } finally {
      setUpdating(false);
    }
  };

  if (loading) return (
    <div className="flex justify-center items-center h-64">
      <div className="text-center text-gray-400">
        <FaSpinner className="animate-spin text-3xl mx-auto mb-3" />
        Chargement du profil...
      </div>
    </div>
  );

  return (
    <div className="p-6 text-white">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <FaUser className="text-blue-400" />
          Mon Profil
        </h1>
        <button
          onClick={() => setCurrentPage("dashboard")}
          className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg transition"
        >
          Retour au tableau de bord
        </button>
      </div>

      {updateSuccess && (
        <div className="bg-green-900/30 p-3 rounded mb-4 flex items-center gap-3">
          <span>Profil mis à jour avec succès !</span>
        </div>
      )}

      {updateError && (
        <div className="bg-red-900/30 p-3 rounded mb-4 flex items-center gap-3">
          <span>{updateError}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Colonne de gauche : Informations du profil */}
        <div className="lg:col-span-2">
          <div className="bg-gray-800 rounded-lg p-6">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-xl font-semibold">Informations personnelles</h2>
              {!editMode ? (
                <button
                  onClick={() => setEditMode(true)}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg flex items-center gap-2"
                >
                  <FaEdit /> Modifier
                </button>
              ) : (
                <div className="flex gap-2">
                  <button
                    onClick={() => setEditMode(false)}
                    className="px-4 py-2 bg-gray-600 hover:bg-gray-700 rounded-lg flex items-center gap-2"
                  >
                    <FaTimes /> Annuler
                  </button>
                  <button
                    onClick={handleSubmit}
                    disabled={updating}
                    className="px-4 py-2 bg-green-600 hover:bg-green-700 rounded-lg flex items-center gap-2"
                  >
                    {updating ? <FaSpinner className="animate-spin" /> : <FaSave />}
                    {updating ? "Enregistrement..." : "Enregistrer"}
                  </button>
                </div>
              )}
            </div>

            <form onSubmit={handleSubmit}>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-gray-400 mb-2">Nom</label>
                  {editMode ? (
                    <input
                      type="text"
                      name="nom"
                      value={formData.nom}
                      onChange={handleChange}
                      className="w-full bg-gray-700 border border-gray-600 rounded-lg p-3 text-white"
                      required
                    />
                  ) : (
                    <div className="flex items-center gap-3 p-3 bg-gray-700 rounded-lg">
                      <FaUser className="text-blue-400" />
                      <span>{user?.nom}</span>
                    </div>
                  )}
                </div>

                <div>
                  <label className="block text-gray-400 mb-2">Prénom</label>
                  {editMode ? (
                    <input
                      type="text"
                      name="prenom"
                      value={formData.prenom}
                      onChange={handleChange}
                      className="w-full bg-gray-700 border border-gray-600 rounded-lg p-3 text-white"
                      required
                    />
                  ) : (
                    <div className="flex items-center gap-3 p-3 bg-gray-700 rounded-lg">
                      <FaUser className="text-blue-400" />
                      <span>{user?.prenom}</span>
                    </div>
                  )}
                </div>

                <div>
                  <label className="block text-gray-400 mb-2">Email</label>
                  {editMode ? (
                    <input
                      type="email"
                      name="email"
                      value={formData.email}
                      onChange={handleChange}
                      className="w-full bg-gray-700 border border-gray-600 rounded-lg p-3 text-white"
                      required
                    />
                  ) : (
                    <div className="flex items-center gap-3 p-3 bg-gray-700 rounded-lg">
                      <FaEnvelope className="text-blue-400" />
                      <span>{user?.email}</span>
                    </div>
                  )}
                </div>

                <div>
                  <label className="block text-gray-400 mb-2">Téléphone</label>
                  {editMode ? (
                    <input
                      type="text"
                      name="telephone"
                      value={formData.telephone}
                      onChange={handleChange}
                      className="w-full bg-gray-700 border border-gray-600 rounded-lg p-3 text-white"
                    />
                  ) : (
                    <div className="flex items-center gap-3 p-3 bg-gray-700 rounded-lg">
                      <FaPhone className="text-blue-400" />
                      <span>{user?.telephone || "Non renseigné"}</span>
                    </div>
                  )}
                </div>

                <div>
                  <label className="block text-gray-400 mb-2">Rôle</label>
                  <div className="flex items-center gap-3 p-3 bg-gray-700 rounded-lg">
                    <span className="px-2 py-1 bg-purple-900/50 rounded text-purple-300">
                      {user?.role}
                    </span>
                  </div>
                </div>

                <div>
                  <label className="block text-gray-400 mb-2">Date de création</label>
                  <div className="flex items-center gap-3 p-3 bg-gray-700 rounded-lg">
                    <FaCalendar className="text-blue-400" />
                    <span>{new Date(user?.created_at).toLocaleDateString()}</span>
                  </div>
                </div>
              </div>
            </form>
          </div>
        </div>

        {/* Colonne de droite : Statistiques */}
        <div>
          <div className="bg-gray-800 rounded-lg p-6">
            <h2 className="text-xl font-semibold mb-6">Mon activité</h2>
            {stats ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between p-4 bg-gray-700 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="p-3 bg-blue-900/30 rounded-lg">
                      <FaDatabase className="text-blue-400 text-xl" />
                    </div>
                    <div>
                      <p className="text-gray-400">Datasets</p>
                      <p className="text-xl font-bold">{stats.datasets_count}</p>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between p-4 bg-gray-700 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="p-3 bg-purple-900/30 rounded-lg">
                      <FaChartLine className="text-purple-400 text-xl" />
                    </div>
                    <div>
                      <p className="text-gray-400">Requêtes d'entraînement</p>
                      <p className="text-xl font-bold">{stats.training_requests_count}</p>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between p-4 bg-gray-700 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="p-3 bg-green-900/30 rounded-lg">
                      <FaRobot className="text-green-400 text-xl" />
                    </div>
                    <div>
                      <p className="text-gray-400">Modèles entraînés</p>
                      <p className="text-xl font-bold">{stats.trained_models_count}</p>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between p-4 bg-gray-700 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="p-3 bg-yellow-900/30 rounded-lg">
                      <FaFileInvoice className="text-yellow-400 text-xl" />
                    </div>
                    <div>
                      <p className="text-gray-400">Factures</p>
                      <p className="text-xl font-bold">{stats.invoices_count}</p>
                    </div>
                  </div>
                </div>

                {/* Activité récente */}
                <div className="mt-6">
                  <h3 className="text-lg font-semibold mb-3">Activité récente</h3>
                  
                  {stats.recent_datasets && stats.recent_datasets.length > 0 && (
                    <div className="mb-4">
                      <h4 className="text-sm text-gray-400 mb-2">Datasets récents</h4>
                      <div className="space-y-2">
                        {stats.recent_datasets.map((dataset, index) => (
                          <div key={index} className="p-2 bg-gray-700 rounded text-sm">
                            <div className="flex justify-between">
                              <span>{dataset.name}</span>
                              <span className={`px-2 py-1 rounded text-xs ${
                                dataset.status === 'ready' ? 'bg-green-900/50 text-green-300' : 
                                dataset.status === 'processing' ? 'bg-yellow-900/50 text-yellow-300' : 
                                'bg-red-900/50 text-red-300'
                              }`}>
                                {dataset.status}
                              </span>
                            </div>
                            <div className="text-xs text-gray-400 mt-1">
                              {new Date(dataset.created_at).toLocaleDateString()}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {stats.recent_trainings && stats.recent_trainings.length > 0 && (
                  <div>
                    <h4 className="text-sm text-gray-400 mb-2">Entraînements récents</h4>
                    <div className="space-y-2">
                      {stats.recent_trainings.map((training, index) => (
                        <div key={index} className="p-2 bg-gray-700 rounded text-sm">
                          <div className="flex justify-between">
                            <div>
                              <span className="font-semibold">{training.dataset_name || "Dataset inconnu"}</span>
                              <div className="text-xs text-gray-400">
                                {training.models && training.models.length > 0
                                  ? training.models.join(", ")
                                  : "Aucun modèle"}
                              </div>
                            </div>
                            <span
                              className={`px-2 py-1 rounded text-xs ${
                                training.status === "completed"
                                  ? "bg-green-900/50 text-green-300"
                                  : training.status === "processing"
                                  ? "bg-yellow-900/50 text-yellow-300"
                                  : "bg-red-900/50 text-red-300"
                              }`}
                            >
                              {training.status}
                            </span>
                          </div>
                          <div className="text-xs text-gray-400 mt-1">
                            {new Date(training.created_at).toLocaleDateString()}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                </div>
              </div>
            ) : (
              <p>Chargement des statistiques...</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProfilPage;