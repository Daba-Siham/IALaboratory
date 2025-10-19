// src/components/user/EntrainementPage.jsx
import React, { useEffect, useState } from "react";
import { trainingService } from "../../api/trainingService";
import {
  FaChartBar, FaCheckCircle, FaExclamationTriangle, FaDownload,
  FaDatabase, FaCogs, FaUserShield, FaChevronDown, FaChevronUp
} from "react-icons/fa";

const EntrainementPage = ({ requestId, setCurrentPage }) => {
  const [requestDetail, setRequestDetail] = useState(null);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [expanded, setExpanded] = useState({});

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const req = await trainingService.getTrainingRequestDetail(requestId);
        const res = await trainingService.getTrainingResults(requestId);
        setRequestDetail(req);
        setResults(res);
      } catch (err) {
        console.error(err);
        setError("Erreur lors du chargement du résultat.");
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [requestId]);

  const toggleExpand = (id) => {
    setExpanded((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleDownload = async (result_id) => {
    try {
      const blob = await trainingService.downloadModel(result_id);
      const url = window.URL.createObjectURL(new Blob([blob]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `model_${result_id}.h5`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      console.error("Erreur téléchargement:", err);
    }
  };

  if (loading) return <div className="text-center text-gray-400">Chargement...</div>;
  if (error) return <div className="text-center text-red-500">{error}</div>;
  if (!requestDetail) return null;

  return (
    <div className="p-6 text-white">
      <h1 className="text-2xl font-bold mb-4 flex items-center gap-2">
        <FaChartBar className="text-blue-400" />
        Résultats de l'entraînement
      </h1>

      {/* Infos globales */}
      <div className="bg-gray-900/40 p-4 rounded-lg border border-gray-700 mb-6">
        <h2 className="font-semibold text-lg mb-2 flex items-center gap-2">
          <FaDatabase className="text-green-400" /> Dataset : {requestDetail.dataset?.name}
        </h2>
        <p><b>Colonne cible :</b> {requestDetail.dataset?.target_col}</p>
        <p><b>Optimisation :</b> {requestDetail.optimization_method}</p>
        <p><b>Validation croisée :</b> {requestDetail.cross_validation ? `Oui (${requestDetail.cv_folds} folds)` : "Non"}</p>
        <p>
          <b>Admin :</b>{" "}
          {requestDetail.decisions?.[0]?.admin_user
            ? `${requestDetail.decisions[0].admin_user.nom} ${requestDetail.decisions[0].admin_user.prenom}`
            : "—"}
        </p>
      </div>

      {results && results.length > 0 ? (
        results.map((model) => {
          const modelMeta = requestDetail.models.find((m) => m.model_id === model.model_id);
          return (
            <div key={model.request_model_id} className="bg-gray-800 p-4 rounded-lg shadow mb-6">
              <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
                <FaCogs className="text-purple-400" />
                {modelMeta?.name || `Modèle ${model.model_id}`} ({modelMeta?.task_type})
              </h2>

              {model.results.map((res) => (
                <div
                  key={res.result_id}
                  className={`p-4 rounded mb-4 ${res.is_best
                    ? "border-2 border-yellow-400 bg-yellow-900/20"
                    : "bg-gray-700"
                  }`}
                >
                  {res.is_best && (
                    <p className="text-yellow-400 font-bold mb-2">
                      ⭐ Meilleur modèle sélectionné
                    </p>
                  )}

                  {/* Date et chemin affichés en petit */}
                  <p className="text-xs text-gray-400">
                    Enregistré le {new Date(res.created_at).toLocaleString()}
                  </p>

                  {/* Métriques */}
                  {res.metrics && (
                    <div className="mt-3">
                      <h3 className="font-semibold text-gray-200">📊 Métriques :</h3>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-2">
                        {Object.entries(res.metrics).map(([k, v]) => {
                          if (k === "best_params") {
                            return (
                              <div key={k} className="bg-gray-800/50 p-3 rounded">
                                <p className="text-sm text-gray-400 mb-1">Hyperparamètres optimaux</p>
                                <pre className="text-xs text-green-400">{JSON.stringify(v, null, 2)}</pre>
                              </div>
                            );
                          }
                          if (k === "classification_report") {
                            return (
                              <div key={k} className="bg-gray-800/50 p-3 rounded col-span-2">
                                <p className="text-sm text-gray-400 mb-1">Rapport de classification</p>
                                <pre className="text-xs whitespace-pre-wrap text-blue-300">{v}</pre>
                              </div>
                            );
                          }
                          return (
                            <div key={k} className="bg-gray-800/50 p-3 rounded">
                              <p className="text-sm text-gray-400">{k}</p>
                              <p className="text-white font-medium">{JSON.stringify(v)}</p>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* Hyperparams choisis */}
                  <button
                    onClick={() => toggleExpand(model.request_model_id)}
                    className="mt-3 text-blue-400 hover:text-blue-300 flex items-center gap-2 text-sm"
                  >
                    {expanded[model.request_model_id] ? <FaChevronUp /> : <FaChevronDown />}
                    {expanded[model.request_model_id] ? "Masquer hyperparamètres" : "Voir hyperparamètres saisis"}
                  </button>

                  {expanded[model.request_model_id] && (
                    <div className="mt-3 bg-gray-900/40 p-3 rounded-lg">
                      {modelMeta?.hyperparameters?.length > 0 ? (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          {modelMeta.hyperparameters.map((hp, i) => (
                            <div key={i} className="bg-gray-800/50 p-2 rounded">
                              <p className="text-sm text-gray-300">
                                <b>{hp.name || hp.hyperparam_name} :</b>{" "}
                                <span className="text-white">
                                  {Array.isArray(hp.selected_value)
                                    ? hp.selected_value.join(", ")
                                    : String(hp.selected_value)}
                                </span>
                              </p>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-sm text-gray-400">Aucun hyperparamètre saisi.</p>
                      )}
                    </div>
                  )}

                  {/* Téléchargement */}
                  <button
                    onClick={() => handleDownload(res.result_id)}
                    className="mt-3 inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 px-3 py-1 rounded-lg text-white font-semibold transition"
                  >
                    <FaDownload /> Télécharger le modèle
                  </button>
                </div>
              ))}
            </div>
          );
        })
      ) : (
        <div className="bg-red-900/30 p-4 rounded-lg border border-red-700">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <FaExclamationTriangle className="text-yellow-500" />
            Aucun résultat disponible
          </h2>
        </div>
      )}
    </div>
  );
};

export default EntrainementPage;
