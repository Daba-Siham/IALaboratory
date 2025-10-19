// src/pages/VerifyResetCodePage.jsx
import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { authService } from '../api/authService';
import VerifyResetCodeForm from '../components/auth/VerifyResetCodeForm';
import { FaShieldAlt, FaCheckCircle, FaTimesCircle, FaArrowLeft, FaRedo, FaInfoCircle } from 'react-icons/fa';

const VerifyResetCodePage = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);
  const [attempts, setAttempts] = useState(0);
  const [timeLeft, setTimeLeft] = useState(0);
  const [timerActive, setTimerActive] = useState(false);

  useEffect(() => {
    const queryParams = new URLSearchParams(location.search);
    const emailParam = queryParams.get('email');
    
    if (!emailParam) {
      navigate('/forgot-password');
      return;
    }
    
    setEmail(emailParam);
    
    // Démarrer un timer de 15 minutes
    setTimeLeft(15 * 60); // 15 minutes en secondes
    setTimerActive(true);
  }, [location, navigate]);

  useEffect(() => {
    let interval;
    
    if (timerActive && timeLeft > 0) {
      interval = setInterval(() => {
        setTimeLeft(prev => prev - 1);
      }, 1000);
    } else if (timeLeft === 0) {
      setTimerActive(false);
      setError("Le code a expiré. Veuillez demander un nouveau code.");
    }
    
    return () => clearInterval(interval);
  }, [timerActive, timeLeft]);

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  const handleVerifyCode = async (code) => {
    setLoading(true);
    setError('');
    
    try {
      const result = await authService.verifyResetCode(email, code);
      if (result.success) {
        setSuccess(true);
        setTimerActive(false);
        setTimeout(() => {
          navigate(`/reset-password?email=${encodeURIComponent(email)}&code=${code}`);
        }, 1500);
      } else {
        setError(result.message || 'Code incorrect');
        setAttempts(prev => prev + 1);
      }
    } catch (err) {
      setError(err.response?.data?.message || err.message || 'Code incorrect');
      setAttempts(prev => prev + 1);
    } finally {
      setLoading(false);
    }
  };

  const handleResendCode = async () => {
    setLoading(true);
    setError('');
    
    try {
      const result = await authService.requestPasswordReset(email);
      if (result.success) {
        setAttempts(0);
        setTimeLeft(15 * 60);
        setTimerActive(true);
        alert("Un nouveau code a été envoyé à votre email");
      } else {
        setError(result.message || 'Erreur lors de l\'envoi du code');
      }
    } catch (err) {
      setError(err.response?.data?.message || err.message || 'Erreur lors de l\'envoi du code');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 to-black">
      <div className="bg-gray-800/80 backdrop-blur-sm p-8 rounded-2xl shadow-2xl w-full max-w-md border border-gray-700">
        {/* Header avec icône */}
        <div className="text-center mb-8">
          <div className="mx-auto bg-gradient-to-r from-purple-600 to-indigo-700 w-16 h-16 rounded-full flex items-center justify-center mb-4">
            <FaShieldAlt className="text-white text-3xl" />
          </div>
          <h2 className="text-3xl font-bold text-white mb-2">Vérification du code</h2>
          <p className="text-gray-400">Entrez le code à 6 chiffres envoyé à votre email</p>
          <p className="text-blue-400 text-sm mt-2">{email}</p>
          
          {/* Timer */}
          {timerActive && (
            <div className="mt-3 flex items-center justify-center text-yellow-400">
              <FaInfoCircle className="mr-2" />
              <span>Code valide pendant: {formatTime(timeLeft)}</span>
            </div>
          )}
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
            <h3 className="text-2xl font-semibold text-white mb-2">Code vérifié !</h3>
            <p className="text-gray-400">
              Redirection vers la réinitialisation du mot de passe...
            </p>
          </div>
        ) : (
          <>
            <VerifyResetCodeForm 
              onSubmit={handleVerifyCode} 
              loading={loading} 
              attempts={attempts} 
            />
            
            <div className="mt-8 text-center">
              <button
                onClick={handleResendCode}
                disabled={loading || !timerActive}
                className="flex items-center justify-center text-purple-400 hover:text-purple-300 font-medium mx-auto disabled:opacity-50"
              >
                <FaRedo className="mr-2" />
                Renvoyer le code
              </button>
              
              <button
                onClick={() => navigate('/forgot-password')}
                className="flex items-center justify-center text-blue-400 hover:text-blue-300 font-medium mx-auto mt-4"
              >
                <FaArrowLeft className="mr-2" />
                Changer d'email
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default VerifyResetCodePage;