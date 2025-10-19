// src/components/admin/AdminRequestDetailPage.jsx
import React, { useState, useEffect } from "react";
import { useParams, Link } from "react-router-dom";
import {
  FaArrowLeft,
  FaDatabase,
  FaCog,
  FaLayerGroup,
  FaChevronDown,
  FaChevronUp,
} from "react-icons/fa";
import { trainingService } from "../../api/trainingService";
import { adminService } from "../../api/adminService";

const AdminRequestDetailPage = () => {
  const { requestId } = useParams();
  const [request, setRequest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expandedModels, setExpandedModels] = useState({});
  const [message, setMessage] = useState(null);

  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [paymentData, setPaymentData] = useState({
    requestId: null,
    amount: 0,
    currency: "MAD",
  });

  useEffect(() => {
    fetchRequest();
  }, [requestId]);

  const fetchRequest = async () => {
    try {
      setLoading(true);
      const detailedRequest =
        await trainingService.getTrainingRequestDetail(requestId);
      setRequest(detailedRequest || null);
    } catch (error) {
      console.error("Erreur fetch demande:", error);
      setRequest(null);
    } finally {
      setLoading(false);
    }
  };

  const toggleExpand = (id) => {
    setExpandedModels((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  };

  const handleUpdateStatus = async (requestId, action) => {
    if (action === "request_payment") {
      try {
        const resp = await adminService.decideRequest(requestId, {
          action: "request_payment",
        });
        setPaymentData({
          requestId,
          amount: resp.amount_total || 0,
          currency: resp.currency || "MAD",
        });
        setShowPaymentModal(true);
      } catch (err) {
        console.error("Erreur pré-calcul frais:", err);
        setMessage({
          type: "error",
          text: "Impossible de calculer le montant.",
        });
      }
      return;
    }

    try {
      await adminService.decideRequest(requestId, { action });
      await fetchRequest();
      setMessage({
        type: "success",
        text: `Demande #${requestId} mise à jour (${action})`,
      });
    } catch (err) {
      console.error("Erreur update status:", err);
      setMessage({ type: "error", text: "Erreur lors de la mise à jour." });
    }
  };

  const formatDuration = (seconds) => {
    if (!seconds) return "-";
    const s = parseFloat(seconds);
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = Math.floor(s % 60);
    let parts = [];
    if (h > 0) parts.push(`${h}h`);
    if (m > 0) parts.push(`${m}m`);
    if (sec > 0) parts.push(`${sec}s`);
    return `${s} sec (${parts.join(" ")})`;
  };

  const formatValue = (val) => {
    try {
      const parsed = JSON.parse(val);
      if (Array.isArray(parsed)) return JSON.stringify(parsed);
      return parsed;
    } catch {
      return val;
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case "pending":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-yellow-900 text-yellow-100">
            En attente
          </span>
        );
      case "accepted":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-green-900 text-green-100">
            Acceptée
          </span>
        );
      case "rejected":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-red-900 text-red-100">
            Refusée
          </span>
        );
      case "payment_requested":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-blue-900 text-blue-100">
            Frais demandés
          </span>
        );
      case "completed":
        case "done":
          return (
            <span className="px-2 py-1 text-xs rounded-full bg-purple-900 text-purple-100">
              Terminée
            </span>
          );
      default:
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-gray-900 text-gray-100">
            Inconnu
          </span>
        );
    }
  };

  if (loading) {
    return (
      <div className="p-8 text-white">Chargement de la demande...</div>
    );
  }

  if (!request) {
    return (
      <div className="p-8">
        <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-1 border border-gray-700">
          <div className="bg-dark-bg h-full rounded-lg p-8 text-center">
            <h2 className="text-2xl font-bold text-white mb-4">
              Demande non trouvée
            </h2>
            <Link
              to="/admin/requests"
              className="text-blue-400 hover:text-blue-300"
            >
              Retour à la liste des demandes
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="mb-6 flex justify-between items-center">
        <Link
          to="/admin/requests"
          className="flex items-center text-blue-400 hover:text-blue-300"
        >
          <FaArrowLeft className="mr-2" /> Retour aux demandes
        </Link>

        {request.status === "pending" && (
          <div className="flex gap-3">
            <button
              onClick={() =>
                handleUpdateStatus(request.request_id, "accept")
              }
              className="px-4 py-2 bg-green-600 rounded hover:bg-green-500 text-white"
            >
              Accepter
            </button>
            <button
              onClick={() =>
                handleUpdateStatus(request.request_id, "reject")
              }
              className="px-4 py-2 bg-red-600 rounded hover:bg-red-500 text-white"
            >
              Refuser
            </button>
            <button
              onClick={() =>
                handleUpdateStatus(request.request_id, "request_payment")
              }
              className="px-4 py-2 bg-blue-600 rounded hover:bg-blue-500 text-white"
            >
              Demander Paiement
            </button>
          </div>
        )}
      </div>

      {message && (
        <div
          className={`mb-6 p-3 rounded ${
            message.type === "success"
              ? "bg-green-900/30 border border-green-700 text-green-200"
              : "bg-red-900/30 border border-red-700 text-red-200"
          }`}
        >
          {message.text}
        </div>
      )}

      {/* En-tête */}
      <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-1 border border-gray-700 mb-8">
        <div className="bg-dark-bg h-full rounded-lg p-6">
          <h1 className="text-2xl font-bold text-white mb-2">
            Demande #{request.request_id}
          </h1>
          <div className="flex items-center space-x-4 mb-6">
            <div>
              <span className="text-gray-400">Statut: </span>
              {getStatusBadge(request.status)}
            </div>
            <div>
              <span className="text-gray-400">Créée le: </span>
              <span className="text-white">
                {new Date(request.created_at).toLocaleString()}
              </span>
            </div>
          </div>

          {/* Infos utilisateur */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-gray-800/50 rounded-lg p-4">
              <h3 className="text-lg font-bold text-white mb-4 flex items-center">
                <FaDatabase className="mr-2" /> Informations utilisateur
              </h3>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-gray-400">Nom complet:</span>
                  <span className="text-white">
                    {request.user?.nom} {request.user?.prenom}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Email:</span>
                  <span className="text-white">{request.user?.email}</span>
                </div>
              </div>
            </div>

            {/* Config demande */}
            <div className="bg-gray-800/50 rounded-lg p-4">
              <h3 className="text-lg font-bold text-white mb-4 flex items-center">
                <FaCog className="mr-2" /> Configuration de la demande
              </h3>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-gray-400">Dataset:</span>
                  <span className="text-white">{request.dataset?.name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Validation croisée:</span>
                  <span className="text-white">
                    {request.cross_validation ? "Oui" : "Non"}
                  </span>
                </div>
                {request.cv_folds && (
                  <div className="flex justify-between">
                    <span className="text-gray-400">Nombre de folds:</span>
                    <span className="text-white">{request.cv_folds}</span>
                  </div>
                )}
                <div className="flex justify-between">
                  <span className="text-gray-400">Méthode d’optimisation:</span>
                  <span className="text-white">
                    {request.optimization_method}
                  </span>
                </div>
                {request.n_iter_random && (
                  <div className="flex justify-between">
                    <span className="text-gray-400">N itérations (random):</span>
                    <span className="text-white">
                      {request.n_iter_random}
                    </span>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Modèles + hyperparams */}
      {request.models && request.models.length > 0 && (
        <div className="bg-gradient-to-br from-gray-800 to-gray-900 rounded-xl p-1 border border-gray-700 mb-8">
          <div className="bg-dark-bg h-full rounded-lg p-6">
            <h2 className="text-xl font-bold text-white mb-4 flex items-center">
              <FaLayerGroup className="mr-2" /> Modèles et hyperparamètres
            </h2>

            <div className="space-y-6">
              {request.models.map((model) => (
                <div
                  key={model.request_model_id}
                  className="bg-gray-800/50 rounded-lg p-4"
                >
                  <h4 className="text-md font-bold text-white mb-1">
                    {model.name}
                  </h4>
                  <p className="text-sm text-gray-400 mb-3">
                    Type :{" "}
                    <span className="text-purple-400 font-medium">
                      {model.task_type === "classification"
                        ? "Classification"
                        : model.task_type === "regression"
                        ? "Régression"
                        : model.task_type}
                    </span>
                  </p>

                  {model.use_default_hyperparams ? (
                    <div>
                      <div className="text-sm text-gray-300 italic mb-2">
                        ✅ Hyperparamètres par défaut appliqués
                      </div>
                      <button
                        onClick={() =>
                          toggleExpand(model.request_model_id)
                        }
                        className="text-xs px-3 py-1 rounded bg-gray-700 hover:bg-gray-600 text-blue-300 flex items-center"
                      >
                        {expandedModels[model.request_model_id] ? (
                          <>
                            <FaChevronUp className="mr-1" /> Masquer les
                            hyperparamètres
                          </>
                        ) : (
                          <>
                            <FaChevronDown className="mr-1" /> Voir les
                            hyperparamètres
                          </>
                        )}
                      </button>

                      {expandedModels[model.request_model_id] &&
                        model.hyperparameters?.length > 0 && (
                          <div className="mt-3 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                            {model.hyperparameters.map((hp) => (
                              <div
                                key={
                                  hp.request_hyperparam_id || hp.hyperparam_id
                                }
                                className="bg-gray-700/50 rounded-lg p-3"
                              >
                                <div className="text-sm font-medium text-white mb-1">
                                  {hp.hyperparam_name ||
                                    `Hyperparamètre #${hp.hyperparam_id}`}
                                </div>
                                <div className="text-sm text-purple-400">
                                  Valeur par défaut:{" "}
                                  {formatValue(hp.selected_value)}
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                    </div>
                  ) : (
                    model.hyperparameters &&
                    model.hyperparameters.length > 0 && (
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {model.hyperparameters.map((hp) => (
                          <div
                            key={
                              hp.request_hyperparam_id || hp.hyperparam_id
                            }
                            className="bg-gray-700/50 rounded-lg p-3"
                          >
                            <div className="text-sm font-medium text-white mb-1">
                              {hp.hyperparam_name ||
                                `Hyperparamètre #${hp.hyperparam_id}`}
                            </div>
                            <div className="text-sm text-purple-400">
                              Valeur choisie: {hp.selected_value}
                            </div>
                          </div>
                        ))}
                      </div>
                    )
                  )}

                  {model.analyses?.length > 0 && (
                    <div className="mt-4 bg-gray-700/30 rounded-lg p-3">
                      <h5 className="text-white font-bold mb-2">
                        Analyse du modèle
                      </h5>
                      {model.analyses.map((a) => (
                        <ul
                          key={a.analysis_id}
                          className="text-sm text-gray-300 space-y-1"
                        >
                          <li>
                            Complexité:{" "}
                            <span className="text-white">
                              {a.complexity_level}
                            </span>
                          </li>
                          <li>
                            Paramètres:{" "}
                            <span className="text-white">
                              {a.n_parameters}
                            </span>
                          </li>
                          <li>
                            Ops/epoch:{" "}
                            <span className="text-white">
                              {a.ops_per_epoch}
                            </span>
                          </li>
                          <li>
                            Temps/epoch (s):{" "}
                            <span className="text-white">
                              {a.time_per_epoch_sec}
                            </span>
                          </li>
                          <li>
                            Total epochs:{" "}
                            <span className="text-white">
                              {a.total_epochs}
                            </span>
                          </li>
                          <li>
                            Temps estimé:{" "}
                            <span className="text-white">
                              {formatDuration(a.estimated_time_sec)}
                            </span>
                          </li>
                        </ul>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Modal Paiement */}
      {showPaymentModal && (
        <div className="fixed inset-0 flex items-center justify-center bg-black bg-opacity-60">
          <div className="bg-gray-900 text-white p-6 rounded-lg shadow-lg w-96">
            <h2 className="text-lg font-bold mb-4">Confirmer le montant</h2>
            <p className="mb-4 text-sm text-gray-300">
              Montant total estimé pour cette demande :{" "}
              <span className="font-bold text-white">
                {paymentData.amount} {paymentData.currency}
              </span>
            </p>
            <label className="block mb-2">Modifier le montant si nécessaire</label>
            <input
              type="number"
              value={paymentData.amount}
              onChange={(e) =>
                setPaymentData({ ...paymentData, amount: e.target.value })
              }
              className="w-full px-3 py-2 mb-4 bg-gray-800 rounded"
            />
            <div className="flex justify-end space-x-3">
              <button
                onClick={() => setShowPaymentModal(false)}
                className="px-4 py-2 bg-gray-600 rounded hover:bg-gray-500"
              >
                Annuler
              </button>
              <button
                onClick={async () => {
                  try {
                    await adminService.decideRequest(paymentData.requestId, {
                      action: "request_payment",
                      amount: paymentData.amount,
                      currency: paymentData.currency,
                    });
                    await fetchRequest();
                    setMessage({
                      type: "success",
                      text: `Paiement demandé: ${paymentData.amount} ${paymentData.currency}`,
                    });
                  } catch (err) {
                    console.error("Erreur demande frais:", err);
                    setMessage({
                      type: "error",
                      text: "Erreur lors de la demande de frais.",
                    });
                  }
                  setShowPaymentModal(false);
                }}
                className="px-4 py-2 bg-blue-600 rounded hover:bg-blue-500"
              >
                Confirmer
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminRequestDetailPage;
