// src/api/adminService.js
import api from './http';
import { authService } from './authService';

export const adminService = {
  // Récupérer tous les utilisateurs
  getAllUsers: async () => {
    try {
      const response = await api.get("/admin/users");
      return response.data.items || [];
    } catch (error) {
      console.error('Erreur getAllUsers:', error.response?.data || error.message);
      throw error;
    }
  },
  
  // Récupérer un utilisateur par ID
  getUserById: async (userId) => {
    try {
      const response = await api.get(`/admin/users/${userId}`);
      return response.data;
    } catch (error) {
      console.error(`Erreur getUserById (${userId}):`, error.response?.data || error.message);
      throw error;
    }
  },
  
  // Récupérer toutes les demandes d'entraînement
  getAllTrainingRequests: async () => {
    try {
      const response = await api.get("/requests");
      return response.data;
    } catch (error) {
      console.error('Erreur getAllTrainingRequests:', error.response?.data || error.message);
      throw error;
    }
  },
  
  // Récupérer une demande d'entraînement par ID
  getTrainingRequestById: async (requestId) => {
    try {
      const response = await api.get(`/requests/${requestId}`);
      return response.data;
    } catch (error) {
      console.error(`Erreur getTrainingRequestById (${requestId}):`, error.response?.data || error.message);
      throw error;
    }
  },
  
  // Récupérer toutes les notifications
  getAllNotifications: async () => {
    try {
      const response = await api.get("/notifications");
      return response.data;
    } catch (error) {
      console.error('Erreur getAllNotifications:', error.response?.data || error.message);
      throw error;
    }
  },
  
  // Vérifier si l'utilisateur est admin
  checkAdminRole: async () => {
    try {
      const user = await authService.me();
      return user && user.role === 'admin';
    } catch (error) {
      console.error('Erreur checkAdminRole:', error.response?.data || error.message);
      return false;
    }
  },
  // --- USERS ---
  getAllUsers : async (page = 1, page_size = 50) => {
    const { data } = await api.get("/admin/users/", { params: { page, page_size } });
    return data; // { total, page, page_size, items }
  },

  createUser: async (payload) => {
    const { data } = await api.post("/admin/users/", payload);
    return data;
  },

  updateUser: async (user_id, payload) => {
    const { data } = await api.put(`/admin/users/${user_id}`, payload);
    return data;
  },

  deleteUser: async (user_id) => {
    const { data } = await api.delete(`/admin/users/${user_id}`);
    return data;
  },

  // --- REQUESTS ---
  decideRequest: async (request_id, body) => {
    const { data } = await api.post(`/admin/requests/${request_id}/decide`, body);
    return data;
  },
  // --- PROFILE ---
  updateProfile: async (payload) => {
    const { data } = await api.post("/admin/profile/update", payload);
    return data;
  },
  
  // --- DATASETS ---
  getAllDatasets: async () => {
    try {
      const { data } = await api.get("/datasets"); 
      return data.items || [];
    } catch (error) {
      console.error("Erreur getAllDatasets:", error.response?.data || error.message);
      throw error;
    }
  },

  updateUserStatus : async (userId, status) => {
    const { data } = await api.put(`/admin/users/${userId}/status`, { status });
    return data;
  },


};