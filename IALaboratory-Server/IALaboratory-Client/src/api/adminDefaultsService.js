// src/api/adminDefaultsService.js
import api from "./http";

export const adminDefaultsService = {
  listModels: () => api.get("/admin/defaults/models").then(r => r.data),
  getSet: (setId) => api.get(`/admin/defaults/sets/${setId}`).then(r => r.data),
  updateSet: (setId, payload) => api.post(`/admin/defaults/sets/${setId}`, payload).then(r => r.data),
};
