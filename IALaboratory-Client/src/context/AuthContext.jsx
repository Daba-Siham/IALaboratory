// src/context/AuthContext.jsx
import React, { createContext, useState, useContext, useEffect } from 'react';
import { authService } from '../api/authService';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initializeAuth = async () => {
      try {
        const storedUser = localStorage.getItem('user');
        const token = localStorage.getItem('token');

        if (token) {
          const { valid } = await authService.verifyToken(token);
          if (valid) {
            if (storedUser) {
              setUser(JSON.parse(storedUser));
            } else {
              const me = await authService.me();
              setUser(me);
              localStorage.setItem('user', JSON.stringify(me));
            }
            setIsAuthenticated(true);
          } else {
            localStorage.removeItem('user');
            localStorage.removeItem('token');
          }
        }
      } finally {
        setLoading(false);
      }
    };
    initializeAuth();
  }, []);

  const login = async (credentials) => {
    const res = await authService.login(credentials);
    if (res.success) {
      // res.user est garanti rempli (on a fetch /auth/me si besoin)
      setUser(res.user || null);
      setIsAuthenticated(Boolean(res.user));
      return { success: Boolean(res.user), user: res.user, message: res.message };
    }
    return { success: false, user: null, message: res.message || "Login failed" };
  };

  const register = async (userData) => {
    const res = await authService.register(userData);
    // Pas de token/user ici -> on laisse la page décider (auto-login, etc.)
    return { success: res.success, user: null, message: res.message };
  };

  const logout = async () => {
    await authService.logout();
    setUser(null);
    setIsAuthenticated(false);
  };
  const updateUser = (newUser) => {
    setUser(newUser);
    localStorage.setItem("user", JSON.stringify(newUser));
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated, loading, login, register, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
