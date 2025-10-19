// src/api/http.js
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:5000/api",
  withCredentials: false,
  timeout: 60000, // Ajouter un timeout de 60 secondes
});

// Ajout du token à chaque requête
api.interceptors.request.use((config) => {
  const token =
    localStorage.getItem("token") ||
    localStorage.getItem("access_token") ||
    sessionStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
    console.log(`Envoi de la requête à ${config.url} avec token`);
  } else {
    console.log(`Envoi de la requête à ${config.url} sans token`);
  }
  return config;
});

// Intercepteur pour logger les réponses
api.interceptors.response.use(
  (response) => {
    console.log(`Réponse reçue de ${response.config.url}:`, response.status, response.data);
    return response;
  },
  (error) => {
    // Gérer les erreurs de connexion
    if (!error.response) {
      console.error(`Erreur de connexion à ${error.config?.url}:`, error.message);
      if (error.code === 'ECONNABORTED') {
        console.error('La requête a expiré');
      }
    } else {
      console.error(`Erreur lors de la requête à ${error.config?.url}:`, error.response?.status, error.response?.data);
    }
    
    const status = error?.response?.status;
    if (status === 401) {
      const hadToken =
        !!localStorage.getItem("token") ||
        !!localStorage.getItem("access_token") ||
        !!sessionStorage.getItem("token");
      
      if (!hadToken) {
        return Promise.reject(error);
      }
      
      console.warn("[API] 401 non authentifié (token expiré ?)");
      // Déconnecter automatiquement
      localStorage.removeItem("token");
      localStorage.removeItem("access_token");
      sessionStorage.removeItem("token");
      localStorage.removeItem("user");
      
      
    }
    
    return Promise.reject(error);
  }
);

export default api;