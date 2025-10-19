// src/api/userService.js
import http from './http';

export const userService = {
  me() {
    // L'endpoint correct côté back
    return http.get('/auth/me').then(r => r.data);
  },
};