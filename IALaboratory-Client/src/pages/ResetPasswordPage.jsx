// src/pages/ResetPasswordPage.jsx
import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { authService } from '../api/authService';
import ResetPasswordForm from '../components/auth/ResetPasswordForm';
import { FaKey, FaCheckCircle, FaTimesCircle, FaArrowLeft } from 'react-icons/fa';

const ResetPasswordPage = () => {
  const navigate = useNavigate();
  const location = useLocation();

  // on lit les params ?code=... ou ?token=...
  const params = useMemo(() => new URLSearchParams(location.search), [location.search]);
  const code  = (params.get('code')  || '').trim();
  const token = (params.get('token') || '').trim();

  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  // valide: il faut au moins code OU token
  const validParams = Boolean(code || token);

  useEffect(() => {
    if (!validParams) {
      setError("Lien invalide : token ou code requis.");
    }
  }, [validParams]);

  const handleResetPassword = async (passwordData) => {
    setLoading(true);
    setError('');
    try {
      const res = await authService.resetPassword({
        code: code || undefined,
        token: token || undefined,
        new_password: passwordData.password,  // ⚠️ clé exacte attendue par le backend
      });

      if (res?.success) {
        setSuccess(true);
        setTimeout(() => navigate('/login'), 1500);
      } else {
        setError(res?.message || 'Code invalide ou expiré.');
      }
    } catch (err) {
      setError(err?.response?.data?.message || err?.message || 'Une erreur est survenue');
    } finally {
      setLoading(false);
    }
  };

  if (!validParams) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 to-black">
        <div className="bg-gray-800/80 backdrop-blur-sm p-8 rounded-2xl shadow-2xl w-full max-w-md border border-gray-700 text-center">
          <div className="w-20 h-20 bg-red-500/20 rounded-full flex items-center justify-center mx-auto mb-6">
            <FaTimesCircle className="text-red-500 text-4xl" />
          </div>
          <h2 className="text-2xl font-bold text-white mb-4">Lien invalide</h2>
          <p className="text-gray-400 mb-6">{error || "Le lien de réinitialisation est invalide ou a expiré."}</p>
          <button
            onClick={() => navigate('/forgot-password')}
            className="flex items-center justify-center text-blue-400 hover:text-blue-300 font-medium mx-auto"
          >
            <FaArrowLeft className="mr-2" />
            Demander un nouveau code
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 to-black">
      <div className="bg-gray-800/80 backdrop-blur-sm p-8 rounded-2xl shadow-2xl w-full max-w-md border border-gray-700">
        <div className="text-center mb-8">
          <div className="mx-auto bg-gradient-to-r from-green-600 to-emerald-700 w-16 h-16 rounded-full flex items-center justify-center mb-4">
            <FaKey className="text-white text-3xl" />
          </div>
          <h2 className="text-3xl font-bold text-white mb-2">Nouveau mot de passe</h2>
          <p className="text-gray-400">Créez un nouveau mot de passe pour votre compte</p>
        </div>

        {error && (
          <div className="mb-6 p-4 bg-red-900/30 border border-red-700 text-red-300 rounded-lg flex items-center">
            <FaTimesCircle className="mr-3 text-red-400" />
            {error}
          </div>
        )}

        {success ? (
          <div className="text-center py-6">
            <div className="w-20 h-20 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-6">
              <FaCheckCircle className="text-green-500 text-4xl" />
            </div>
            <h3 className="text-2xl font-semibold text-white mb-2">Mot de passe réinitialisé !</h3>
            <p className="text-gray-400 mb-6">Vous allez être redirigé vers la page de connexion…</p>
          </div>
        ) : (
          <>
            {/* ResetPasswordForm doit appeler onSubmit({ password }) */}
            <ResetPasswordForm onSubmit={handleResetPassword} loading={loading} />
            <div className="mt-8 text-center">
              <button
                onClick={() => navigate('/login')}
                className="flex items-center justify-center text-blue-400 hover:text-blue-300 font-medium mx-auto"
              >
                <FaArrowLeft className="mr-2" />
                Retour à la connexion
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default ResetPasswordPage;
