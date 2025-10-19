// src/pages/ForgotPasswordPage.jsx
import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { authService } from '../api/authService';
import ForgotPasswordForm from '../components/auth/ForgotPasswordForm';
import { FaEnvelope, FaArrowLeft, FaCheckCircle } from 'react-icons/fa';

const ForgotPasswordPage = () => {
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);

  const handleForgotPassword = async (emailInput) => {
    setLoading(true);
    setError('');
    setEmail(emailInput);
    
    try {
      const result = await authService.requestPasswordReset(emailInput);
      if (result.success) {
        setSuccess(true);
      } else {
        setError(result.message || 'Une erreur est survenue');
      }
    } catch (err) {
      setError(err.response?.data?.message || err.message || 'Une erreur est survenue');
    } finally {
      setLoading(false);
    }
  };
  const onSubmit = async () => {
    setError(""); setInfo(""); setLoading(true);
    try {
      const res = await authService.requestPasswordReset(email);
      setInfo(res.message);
      // en dev tu peux afficher res.debug_code
      navigate("/verify-reset-code", { state: { email } });
    } catch (e) {
      setError("Une erreur est survenue. Réessayez.");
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
            <FaEnvelope className="text-white text-3xl" />
          </div>
          <h2 className="text-3xl font-bold text-white mb-2">Mot de passe oublié</h2>
          <p className="text-gray-400">Entrez votre email pour recevoir un code de vérification</p>
        </div>
        
        {error && (
          <div className="mb-6 p-4 bg-red-900/30 border border-red-700 text-red-300 rounded-lg">
            {error}
          </div>
        )}
        
        {success ? (
          <div className="text-center py-6">
            <div className="w-20 h-20 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-6">
              <FaCheckCircle className="text-green-500 text-4xl" />
            </div>
            <h3 className="text-2xl font-semibold text-white mb-2">Email envoyé !</h3>
            <p className="text-gray-400 mb-6">
              Si un compte existe avec cet email, vous recevrez un code de vérification à 6 chiffres.
            </p>
            <p className="text-gray-500 text-sm mb-6">
              Vérifiez votre boîte de réception et vos spams. Le code est valide pendant 1 heure.
            </p>
            
            <button
              onClick={() => navigate(`/verify-code?email=${encodeURIComponent(email)}`)}
              className="w-full bg-gradient-to-r from-blue-600 to-indigo-700 hover:from-blue-700 hover:to-indigo-800 text-white font-bold py-3 px-4 rounded-lg transition-all duration-300 mb-4"
            >
              J'ai reçu mon code
            </button>
            
            <button
              onClick={() => navigate('/login')}
              className="flex items-center justify-center text-blue-400 hover:text-blue-300 font-medium mx-auto"
            >
              <FaArrowLeft className="mr-2" />
              Retour à la connexion
            </button>
          </div>
        ) : (
          <>
            <ForgotPasswordForm onSubmit={handleForgotPassword} loading={loading} />
            
            <div className="mt-8 text-center">
              <p className="text-gray-400">
                Vous vous souvenez de votre mot de passe ?{' '}
                <Link to="/login" className="text-blue-400 hover:text-blue-300 font-medium">
                  Se connecter
                </Link>
              </p>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default ForgotPasswordPage;