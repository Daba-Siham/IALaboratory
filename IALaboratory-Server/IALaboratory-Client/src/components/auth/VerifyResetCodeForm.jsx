// src/components/auth/VerifyResetCodeForm.jsx
import React, { useState } from 'react';
import { FaKey, FaCheck } from 'react-icons/fa';

const VerifyResetCodeForm = ({ onSubmit, loading, attempts }) => {
  const [code, setCode] = useState(['', '', '', '', '', '']);

  const handleChange = (e, index) => {
    const value = e.target.value;
    
    // Ne permettre que les chiffres
    if (!/^\d*$/.test(value)) return;
    
    const newCode = [...code];
    newCode[index] = value;
    setCode(newCode);
    
    // Passer au champ suivant automatiquement
    if (value && index < 5) {
      const nextInput = document.getElementById(`code-input-${index + 1}`);
      if (nextInput) nextInput.focus();
    }
  };

  const handleKeyDown = (e, index) => {
    // Revenir au champ précédent avec la touche de suppression
    if (e.key === 'Backspace' && !code[index] && index > 0) {
      const prevInput = document.getElementById(`code-input-${index - 1}`);
      if (prevInput) {
        prevInput.focus();
        const newCode = [...code];
        newCode[index - 1] = '';
        setCode(newCode);
      }
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const fullCode = code.join('');
    if (fullCode.length === 6) {
      onSubmit(fullCode);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="flex justify-center space-x-3">
        {code.map((digit, index) => (
          <input
            key={index}
            id={`code-input-${index}`}
            type="text"
            value={digit}
            onChange={(e) => handleChange(e, index)}
            onKeyDown={(e) => handleKeyDown(e, index)}
            className="w-12 h-12 text-center text-xl font-bold bg-gray-700/50 border border-gray-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
            maxLength={1}
            disabled={loading}
          />
        ))}
      </div>
      
      {attempts > 0 && (
        <div className="text-center text-sm">
          <p className="text-red-400">
            Tentatives restantes: {3 - attempts}/3
          </p>
        </div>
      )}
      
      <button
        type="submit"
        disabled={loading || code.join('').length !== 6}
        className="w-full flex justify-center items-center bg-gradient-to-r from-purple-600 to-indigo-700 hover:from-purple-700 hover:to-indigo-800 text-white font-bold py-3 px-4 rounded-lg transition-all duration-300 transform hover:scale-[1.02] disabled:opacity-70 disabled:cursor-not-allowed"
      >
        {loading ? (
          <>
            <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            Vérification...
          </>
        ) : (
          <>
            <FaCheck className="mr-2" />
            Vérifier le code
          </>
        )}
      </button>
    </form>
  );
};

export default VerifyResetCodeForm;