// src/components/user/NotificationDetailModal.jsx
import React, { useState, useEffect } from "react";
import {
  FaTimes, FaBell, FaDatabase, FaCogs, FaList, FaChartBar, FaUserShield, FaClock, 
  FaUser, FaRobot, FaInfoCircle, FaExclamationTriangle, FaChevronDown, FaChevronUp,
  FaArrowRight
} from "react-icons/fa";

const ChatMessage = ({ sender, content, timestamp, icon: Icon, type = "info", isModel = false, modelData = null, expanded = {}, onToggle = null }) => {
  const getBgColor = () => {
    switch(type) {
      case "admin": return "bg-gradient-to-r from-blue-900/50 to-indigo-900/50 border-blue-500/30";
      case "system": return "bg-gradient-to-r from-purple-900/50 to-violet-900/50 border-purple-500/30";
      case "warning": return "bg-gradient-to-r from-amber-900/50 to-orange-900/50 border-amber-500/30";
      default: return "bg-gradient-to-r from-gray-800/50 to-gray-900/50 border-gray-600/30";
    }
  };

  const getIconColor = () => {
    switch(type) {
      case "admin": return "text-blue-400";
      case "system": return "text-purple-400";
      case "warning": return "text-amber-400";
      default: return "text-gray-300";
    }
  };
  
  return (
    <div className={`mb-5 p-5 rounded-xl border backdrop-blur-sm transition-all duration-300 hover:shadow-lg ${getBgColor()}`}>
      <div className="flex items-start gap-4">
        <div className="mt-1 p-2 rounded-full bg-gray-800/50">
          {Icon && <Icon className={`${getIconColor()} text-lg`} />}
        </div>
        <div className="flex-1">
          <div className="flex justify-between items-center mb-3">
            <span className="font-bold text-white text-lg tracking-wide">{sender}</span>
            <span className="text-xs text-gray-400 flex items-center gap-1 bg-gray-800/50 px-2 py-1 rounded-full">
              <FaClock size={10} />
              {new Date(timestamp).toLocaleString("fr-FR", { 
                day: '2-digit', 
                month: '2-digit', 
                year: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
              })}
            </span>
          </div>
          
          {isModel && modelData ? (
            <div className="text-gray-200">
              <div className="bg-gray-800/40 p-4 rounded-xl border border-gray-700/50 shadow-inner">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                  <div className="bg-gray-900/50 p-3 rounded-lg">
                    <p className="text-xs text-gray-400 mb-1">Nom</p>
                    <p className="font-medium text-white">{modelData.name}</p>
                  </div>
                  <div className="bg-gray-900/50 p-3 rounded-lg">
                    <p className="text-xs text-gray-400 mb-1">Type</p>
                    <p className="font-medium text-white">{modelData.task_type}</p>
                  </div>
                  <div className="bg-gray-900/50 p-3 rounded-lg">
                    <p className="text-xs text-gray-400 mb-1">Hyperparamètres par défaut</p>
                    <p className="font-medium text-white">
                      {modelData.use_default_hyperparams ? 
                        <span className="text-green-400">Oui</span> : 
                        <span className="text-amber-400">Non</span>
                      }
                    </p>
                  </div>
                </div>
                
                <button 
                  onClick={() => onToggle(modelData.request_model_id)} 
                  className="text-blue-400 hover:text-blue-300 transition-colors duration-200 mt-2 flex items-center gap-2 text-sm font-medium"
                >
                  {expanded[modelData.request_model_id] ? (
                    <>
                      <FaChevronUp size={12} /> Masquer hyperparamètres
                    </>
                  ) : (
                    <>
                      <FaChevronDown size={12} /> Voir hyperparamètres
                    </>
                  )}
                </button>
                
                {expanded[modelData.request_model_id] && (
                  <div className="mt-4 bg-gray-900/50 p-4 rounded-xl border border-gray-700/50">
                    <h4 className="text-sm font-medium text-gray-300 mb-3">Hyperparamètres sélectionnés</h4>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {modelData.hyperparameters?.map((hp, i) => (
                        <div key={i} className="flex items-start gap-2 p-2 bg-gray-800/50 rounded-lg">
                          <span className="text-blue-400 mt-1">•</span>
                          <div>
                            <span className="text-gray-300 font-medium">{hp.hyperparam_name || hp.name}:</span>
                            <span className="text-gray-200 ml-2">{hp.selected_value}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="text-gray-200 whitespace-pre-line leading-relaxed">
              {content}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

const NotificationDetailModal = ({ notification, request, onClose, setSelectedForEntrainement, setCurrentPage }) => {
  const [messages, setMessages] = useState([]);
  const [expandedModels, setExpandedModels] = useState({});

  const toggleExpand = (id) => {
    setExpandedModels(prev => ({ ...prev, [id]: !prev[id] }));
  };

  useEffect(() => {
    const newMessages = [];
    
    // Message de notification
    if (notification) {
      newMessages.push({
        sender: "Système",
        content: `Type: ${notification.type}\nMessage: ${notification.message}`,
        timestamp: notification.created_at,
        icon: FaBell,
        type: "system"
      });
    }
    
    // Message de demande principale
    if (request) {
      newMessages.push({
        sender: "Demande d'entraînement",
        content: `Dataset: ${request.dataset?.name}\n` +
                `Validation croisée: ${request.cross_validation ? `Oui (${request.cv_folds} folds)` : "Non"}\n` +
                `Méthode optimisation: ${request.optimization_method}\n` +
                `Itérations aléatoires: ${request.n_iter_random || "—"}\n` +
                `Statut: ${request.status}`,
        timestamp: request.created_at,
        icon: FaList,
        type: "system"
      });
      
      // Message dataset
      if (request.dataset) {
        newMessages.push({
          sender: "Dataset",
          content: `Nom: ${request.dataset.name}\n` +
                  `Colonne cible: ${request.dataset.target_col}\n` +
                  `Statut: ${request.dataset.status}`,
          timestamp: request.dataset.created_at,
          icon: FaDatabase,
          type: "info"
        });
      }
      
      // Messages modèles
      if (request.models?.length > 0) {
        request.models.forEach((model, index) => {
          newMessages.push({
            sender: `Modèle ${index + 1}`,
            isModel: true,
            modelData: model,
            timestamp: request.created_at,
            icon: FaCogs,
            type: "info"
          });
        });
      }
      
      // Messages analyses
      if (request.analyses?.length > 0) {
        request.analyses.forEach((analysis, index) => {
          newMessages.push({
            sender: `Analyse ${index + 1}`,
            content: `Ops/epoch: ${analysis.ops_per_epoch}\n` +
                    `Temps/epoch: ${analysis.time_per_epoch_sec} sec\n` +
                    `Époques: ${analysis.total_epochs}\n` +
                    `Durée estimée: ${analysis.estimated_time_sec} sec\n` +
                    `Paramètres: ${analysis.n_parameters}\n` +
                    `Complexité: ${analysis.complexity_level}`,
            timestamp: analysis.created_at,
            icon: FaChartBar,
            type: "info"
          });
        });
      }
      
      // Messages décisions admin
      if (request.decisions?.length > 0) {
        request.decisions.forEach((decision, index) => {
          newMessages.push({
            sender: `Décision Admin ${index + 1}`,
            content: `Action: ${decision.action}\n` +
                    `Motif: ${decision.reason || "—"}\n` +
                    `Changement statut: ${decision.previous_status} → ${decision.new_status}\n` +
                    `Admin: ${decision.admin_user?.nom} ${decision.admin_user?.prenom}`,
            timestamp: decision.created_at,
            icon: FaUserShield,
            type: "admin"
          });
        });
      }
    }
    
    setMessages(newMessages);
  }, [notification, request]);

  if (!notification && !request) return null;

  return (
    <div className="fixed inset-0 flex items-center justify-center bg-black/70 backdrop-blur-sm z-50 p-4">
      <div className="bg-gradient-to-br from-gray-900 to-gray-800 rounded-2xl shadow-2xl w-full max-w-5xl h-[90vh] flex flex-col border border-gray-700/50 overflow-hidden">
        {/* En-tête */}
        <div className="p-5 border-b border-gray-700/50 bg-gradient-to-r from-gray-800/50 to-gray-900/50 flex justify-between items-center">
          <h2 className="text-2xl font-bold text-white flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-900/30">
              <FaInfoCircle className="text-blue-400" />
            </div>
            Détails de la demande
          </h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white p-2 rounded-full hover:bg-gray-800/50 transition-colors duration-200"
          >
            <FaTimes size={20} />
          </button>
        </div>
        
        {/* Contenu du chat */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5 bg-gradient-to-b from-gray-900/20 to-gray-800/20">
          {messages.length > 0 ? (
            messages.map((msg, index) => (
              <ChatMessage 
                key={index} 
                {...msg} 
                expanded={expandedModels}
                onToggle={toggleExpand}
              />
            ))
          ) : (
            <div className="text-center py-16 text-gray-400 bg-gradient-to-br from-gray-800/30 to-gray-900/30 rounded-2xl border border-gray-700/30">
              <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-amber-900/20 mb-4">
                <FaExclamationTriangle className="text-amber-500" size={24} />
              </div>
              <p className="text-lg">Aucun détail disponible pour cette demande</p>
            </div>
          )}
        </div>
        
        {request?.status === "completed" && (
          <div className="p-5 border-t border-gray-700/50 bg-gradient-to-r from-gray-800/50 to-gray-900/50 flex justify-end">
            <button
              onClick={() => {
                onClose(); 
                setSelectedForEntrainement(request.request_id);
                setCurrentPage("entrainement");
              }}
              className="bg-gradient-to-r from-purple-700 to-indigo-700 hover:from-purple-600 hover:to-indigo-600 text-white px-5 py-3 rounded-xl flex items-center gap-3 transition-all duration-300 transform hover:scale-[1.02] shadow-lg hover:shadow-purple-500/20 font-medium"
            >
              Voir résultats
              <FaArrowRight />
            </button>
          </div>
        )}
        
        {/* Pied de page */}
        <div className="p-4 border-t border-gray-700/50 bg-gradient-to-r from-gray-800/50 to-gray-900/50 text-xs text-gray-500 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-blue-500"></div>
            <span>{messages.length} message{messages.length > 1 ? 's' : ''}</span>
          </div>
          <div className="flex items-center gap-2">
            <div className={`w-2 h-2 rounded-full ${
              request?.status === 'completed' ? 'bg-green-500' : 
              request?.status === 'pending' ? 'bg-yellow-500' : 
              request?.status === 'failed' ? 'bg-red-500' : 'bg-gray-500'
            }`}></div>
            <span>{request?.status && `Statut: ${request.status}`}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default NotificationDetailModal;