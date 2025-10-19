// src/components/admin/AdminUsersPage.jsx
import React, { useState, useEffect } from "react";
import {
  FaUserPlus,
  FaEdit,
  FaTrash,
  FaSearch,
  FaTimes,
  FaSync,
} from "react-icons/fa";
import { adminService } from "../../api/adminService";

const AdminUsersPage = () => {
  const [users, setUsers] = useState([]);
  const [filteredUsers, setFilteredUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [userToDelete, setUserToDelete] = useState(null);
  const [message, setMessage] = useState({ type: "", text: "" });
  const [roleFilter, setRoleFilter] = useState("all"); 

  const [formData, setFormData] = useState({
    nom: "",
    prenom: "",
    email: "",
    telephone: "",
    password: "",
    role: "user",
  });

  useEffect(() => {
    fetchUsers();
  }, []);

  useEffect(() => {
    const term = searchTerm.toLowerCase();
    setFilteredUsers(
      users.filter(
        (u) =>
          (u.nom.toLowerCase().includes(term) ||
            u.prenom.toLowerCase().includes(term) ||
            u.email.toLowerCase().includes(term)) &&
          (roleFilter === "all" || u.role === roleFilter) // 🔥 filtre rôle
      )
    );
  }, [users, searchTerm, roleFilter]);

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const data = await adminService.getAllUsers();
      const sorted = [...data.items].sort(
        (a, b) => new Date(b.created_at) - new Date(a.created_at)
      );
      setUsers(sorted);
      setFilteredUsers(sorted);
    } catch (err) {
      console.error("Erreur fetch users:", err);
      setMessage({
        type: "error",
        text: "Erreur lors du chargement des utilisateurs",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingUser) {
        await adminService.updateUser(editingUser.user_id, formData);
        setMessage({
          type: "success",
          text: "Utilisateur modifié avec succès",
        });
      } else {
        await adminService.createUser(formData);
        setMessage({
          type: "success",
          text: "Utilisateur ajouté avec succès",
        });
      }
      setShowForm(false);
      setEditingUser(null);
      fetchUsers();
    } catch (err) {
      console.error("Erreur save user:", err);
      setMessage({
        type: "error",
        text: "Erreur lors de l’enregistrement de l’utilisateur",
      });
    }
  };

  const confirmDelete = (user) => {
    setUserToDelete(user);
    setShowDeleteModal(true);
  };

  const handleDelete = async () => {
    try {
      await adminService.deleteUser(userToDelete.user_id);
      setMessage({
        type: "success",
        text: `Utilisateur ${userToDelete.nom} supprimé`,
      });
      setUsers(users.filter((u) => u.user_id !== userToDelete.user_id));
    } catch (err) {
      console.error("Erreur delete user:", err);
      setMessage({ type: "error", text: "Erreur lors de la suppression" });
    } finally {
      setShowDeleteModal(false);
      setUserToDelete(null);
    }
  };

  return (


        <div className="flex-1 container mx-auto p-8">
          {/* Header */}
          <div className="flex justify-between mb-8">
            <h1 className="text-3xl font-bold text-white">
              Gestion des utilisateurs
            </h1>
            <div className="flex gap-3">
              <button
                onClick={fetchUsers}
                className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 px-4 py-2 rounded-lg text-white"
              >
                <FaSync /> Actualiser
              </button>
              <button
                onClick={() => {
                  setShowForm(true);
                  setEditingUser(null);
                  setFormData({
                    nom: "",
                    prenom: "",
                    email: "",
                    telephone: "",
                    password: "",
                    role: "user",
                  });
                }}
                className="flex items-center gap-2 bg-purple-600 hover:bg-purple-500 px-4 py-2 rounded-lg text-white"
              >
                <FaUserPlus /> Ajouter
              </button>
            </div>
          </div>

          {/* Messages */}
          {message.text && (
            <div
              className={`mb-6 p-3 rounded ${
                message.type === "success"
                  ? "bg-green-900/30 border border-green-700 text-green-200"
                  : "bg-red-900/30 border border-red-700 text-red-200"
              }`}
            >
              {message.text}
            </div>
          )}

          {/* Barre de recherche + filtre rôle */}
            <div className="mb-6 flex gap-4">
              {/* Recherche */}
              <div className="relative flex-1">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <FaSearch className="text-gray-400" />
                </div>
                <input
                  type="text"
                  placeholder="Rechercher..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 bg-gray-800 text-white rounded-lg focus:ring-2 focus:ring-purple-500"
                />
              </div>

              {/* Filtre rôle */}
              <select
                value={roleFilter}
                onChange={(e) => setRoleFilter(e.target.value)}
                className="px-3 py-2 bg-gray-800 text-white rounded-lg focus:ring-2 focus:ring-purple-500"
              >
                <option value="all">Tous les rôles</option>
                <option value="admin">Admin</option>
                <option value="user">User</option>
              </select>
            </div>


          {/* Table */}
          {loading ? (
            <div className="flex justify-center items-center h-64 text-white">
              Chargement...
            </div>
          ) : (
            <div className="overflow-x-auto bg-gray-900 rounded-lg shadow">
              <table className="min-w-full divide-y divide-gray-700">
                <thead className="bg-gray-800">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs text-gray-400 uppercase">
                      Nom
                    </th>
                    <th className="px-6 py-3 text-left text-xs text-gray-400 uppercase">
                      Prénom
                    </th>
                    <th className="px-6 py-3 text-left text-xs text-gray-400 uppercase">
                      Email
                    </th>
                    <th className="px-6 py-3 text-left text-xs text-gray-400 uppercase">
                      Téléphone
                    </th>
                    <th className="px-6 py-3 text-left text-xs text-gray-400 uppercase">
                      Rôle
                    </th>
                    <th className="px-6 py-3 text-left text-xs text-gray-400 uppercase">
                      Statut
                    </th>
                    <th className="px-6 py-3 text-left text-xs text-gray-400 uppercase">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {filteredUsers.map((u) => (
                    <tr key={u.user_id} className="hover:bg-gray-800">
                      <td className="px-6 py-4 text-sm text-white">{u.nom}</td>
                      <td className="px-6 py-4 text-sm text-gray-300">
                        {u.prenom}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-300">
                        {u.email}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-300">
                        {u.telephone || "-"}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-300">
                        {u.role}
                      </td>
                      <td className="px-6 py-4 text-sm">
                      <span
                        className={`px-2 py-1 rounded text-xs font-medium ${
                          u.status === "pending"
                            ? "bg-yellow-900/30 text-yellow-400 border border-yellow-700"
                            : "bg-green-900/30 text-green-400 border border-green-700"
                        }`}
                      >
                        {u.status}
                      </span>
                    </td>
                      <td className="px-6 py-4 flex space-x-2">
                        {u.status === "pending" ? (
                          <>
                            <button
                              onClick={() => adminService.updateUserStatus(u.user_id, "accepted")}
                              className="text-green-400 hover:text-green-300"
                            >
                              Accepter
                            </button>
                            <button
                              onClick={() => adminService.updateUserStatus(u.user_id, "rejected")}
                              className="text-red-400 hover:text-red-300"
                            >
                              Refuser
                            </button>
                          </>
                        ) : (
                          <>
                            <button
                              onClick={() => {
                                setEditingUser(u);
                                setShowForm(true);
                                setFormData({ ...u, password: "" });
                              }}
                              className="text-blue-400 hover:text-blue-300"
                            >
                              <FaEdit />
                            </button>
                            <button
                              onClick={() => confirmDelete(u)}
                              className="text-red-400 hover:text-red-300"
                            >
                              <FaTrash />
                            </button>
                          </>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

      {/* Modal Form */}
      {showForm && (
        <div className="fixed inset-0 bg-black bg-opacity-60 flex justify-center items-center z-50">
          <div className="bg-gray-900 p-6 rounded-lg w-full max-w-md shadow-lg">
            <div className="flex justify-between mb-4">
              <h2 className="text-xl font-bold text-white">
                {editingUser ? "Modifier" : "Ajouter"} un utilisateur
              </h2>
              <button
                onClick={() => setShowForm(false)}
                className="text-gray-400 hover:text-white"
              >
                <FaTimes />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-gray-300 mb-1">Nom</label>
                <input
                  type="text"
                  name="nom"
                  value={formData.nom}
                  onChange={handleChange}
                  className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:ring-2 focus:ring-purple-500"
                  required
                />
              </div>

              <div>
                <label className="block text-gray-300 mb-1">Prénom</label>
                <input
                  type="text"
                  name="prenom"
                  value={formData.prenom}
                  onChange={handleChange}
                  className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:ring-2 focus:ring-purple-500"
                  required
                />
              </div>

              <div>
                <label className="block text-gray-300 mb-1">Email</label>
                <input
                  type="email"
                  name="email"
                  value={formData.email}
                  onChange={handleChange}
                  className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:ring-2 focus:ring-purple-500"
                  required
                />
              </div>

              <div>
                <label className="block text-gray-300 mb-1">Téléphone</label>
                <input
                  type="tel"
                  name="telephone"
                  value={formData.telephone}
                  onChange={handleChange}
                  className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:ring-2 focus:ring-purple-500"
                />
              </div>

              <div>
                <label className="block text-gray-300 mb-1">Mot de passe</label>
                <input
                  type="password"
                  name="password"
                  placeholder={
                    editingUser
                      ? "Laisser vide pour ne pas changer"
                      : "Mot de passe"
                  }
                  value={formData.password}
                  onChange={handleChange}
                  className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:ring-2 focus:ring-purple-500"
                  required={!editingUser}
                />
              </div>

              <div>
                <label className="block text-gray-300 mb-1">Rôle</label>
                <select
                  name="role"
                  value={formData.role}
                  onChange={handleChange}
                  className="w-full px-3 py-2 bg-gray-800 text-white rounded focus:ring-2 focus:ring-purple-500"
                  required
                >
                  <option value="user">Utilisateur</option>
                  <option value="admin">Administrateur</option>
                </select>
              </div>

              <div className="flex justify-end space-x-3">
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="px-4 py-2 bg-gray-600 text-white rounded hover:bg-gray-500"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-purple-600 hover:bg-purple-500 rounded text-white font-semibold"
                >
                  {editingUser ? "Modifier" : "Ajouter"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal Delete */}
      {showDeleteModal && userToDelete && (
        <div className="fixed inset-0 bg-black bg-opacity-60 flex justify-center items-center z-50">
          <div className="bg-gray-900 p-6 rounded-lg w-full max-w-md shadow-lg text-center">
            <h2 className="text-xl font-bold text-white mb-4">Confirmation</h2>
            <p className="text-gray-300 mb-6">
              Voulez-vous vraiment supprimer <br />
              <span className="font-semibold text-white">
                {userToDelete.nom} {userToDelete.prenom}
              </span>
              <br />
              <span className="text-purple-400">{userToDelete.email}</span> ?
            </p>
            <div className="flex justify-center space-x-4">
              <button
                onClick={() => setShowDeleteModal(false)}
                className="px-4 py-2 bg-gray-600 text-white rounded hover:bg-gray-500"
              >
                Annuler
              </button>
              <button
                onClick={handleDelete}
                className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-500"
              >
                Supprimer
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminUsersPage;
