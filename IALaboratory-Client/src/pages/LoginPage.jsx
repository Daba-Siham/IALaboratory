// src/pages/LoginPage.jsx
import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import LoginForm from '../components/auth/LoginForm';
import { FaUserCircle, FaLock, FaInfoCircle } from 'react-icons/fa';

const LoginPage = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (credentials) => {
  setLoading(true);
  setError('');

  try {
    const result = await login(credentials);
    if (result.success) {
      const role = result.user?.role || 'user';
      navigate(role === 'admin' ? '/admin' : '/user');
    } else {
      setError(result.message || 'Identifiants invalides');
    }
  } catch (err) {
    // 🔑 Ici on récupère le message backend même en cas de 403
    if (err.response?.data?.message) {
      setError(err.response.data.message);
    } else {
      setError(err.message || 'Une erreur est survenue lors de la connexion');
    }
  } finally {
    setLoading(false);
  }
};




  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 to-black">
      <div className="bg-gray-800/80 backdrop-blur-sm p-8 rounded-2xl shadow-2xl w-full max-w-md border border-gray-700">
        {/* Header avec icône */}
        <div className="text-center mb-8">
          <div className="mx-auto bg-gradient-to-r from-blue-600 to-indigo-700 w-16 h-16 rounded-full flex items-center justify-center mb-4">
            <FaUserCircle className="text-white text-3xl" />
          </div>
          <h2 className="text-3xl font-bold text-white mb-2">Bienvenue</h2>
          <p className="text-gray-400">Connectez-vous à votre compte</p>
        </div>
        
        {error && (
          <div className="mb-6 p-4 bg-red-900/30 border border-red-700 text-red-300 rounded-lg flex items-center">
            <FaLock className="mr-3 text-red-400" />
            {error}
          </div>
        )}
        
        <LoginForm onLogin={handleLogin} loading={loading} />
        
        <div className="mt-8 text-center">
          <p className="text-gray-400">
            Pas encore de compte ?{' '}
            <Link to="/register" className="text-blue-400 hover:text-blue-300 font-medium transition-colors">
              Créer un compte
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;