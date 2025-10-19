// src/pages/RegisterPage.jsx
import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import RegisterForm from '../components/auth/RegisterForm';
import { FaUserPlus, FaCheckCircle, FaTimesCircle, FaArrowRight } from 'react-icons/fa';

const RegisterPage = () => {
  const { register, login } = useAuth();     
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleRegister = async (form) => {
    setLoading(true);
    setError('');

    try {
      const reg = await register(form);
      if (!reg.success) {
        setError(reg.message || "Échec de l'inscription");
        return;
      }

      setSuccess(true);
      setTimeout(() => navigate('/login'), 3000);

    } catch (err) {
      setError(err.message || "Une erreur est survenue lors de l'inscription");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 to-black overflow-hidden">
      <div className="bg-gray-800/80 backdrop-blur-sm p-4 rounded-2xl shadow-2xl w-full max-w-md border border-gray-700 max-h-[95vh] overflow-y-auto">
        <div className="text-center mb-4">
          <div className="mx-auto bg-gradient-to-r from-green-600 to-emerald-700 w-12 h-12 rounded-full flex items-center justify-center mb-3">
            <FaUserPlus className="text-white text-2xl" />
          </div>
          <h2 className="text-2xl font-bold text-white mb-1">Créer un compte</h2>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-900/30 border border-red-700 text-red-300 rounded-lg flex items-center text-sm">
            <FaTimesCircle className="mr-2 text-red-400" />
            {error}
          </div>
        )}

        {success ? (
          <div className="text-center py-4">
            <div className="w-16 h-16 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-4">
              <FaCheckCircle className="text-green-500 text-3xl" />
            </div>
            <h3 className="text-xl font-semibold text-white mb-2">Inscription réussie !</h3>
            <p className="text-gray-400 text-sm mb-4">
              Votre compte a été créé avec succès.<br />
              Un administrateur doit valider votre inscription avant que vous puissiez vous connecter.
            </p>
            <div className="flex items-center justify-center text-green-400 text-sm">
              <span>Redirection vers la page de connexion…</span>
              <FaArrowRight className="ml-2 animate-pulse" />
            </div>
          </div>
        ) : (
          <>
            <RegisterForm onRegister={handleRegister} loading={loading} />
            <div className="mt-4 text-center">
              <p className="text-gray-400 text-sm">
                Vous avez déjà un compte ?{' '}
                <Link
                  to="/login"
                  className="text-green-400 hover:text-green-300 font-medium transition-colors flex items-center justify-center"
                >
                  Se connecter
                  <FaArrowRight className="ml-1 text-sm" />
                </Link>
              </p>
            </div>
          </>
        )}

      </div>
    </div>
  );
};

export default RegisterPage;