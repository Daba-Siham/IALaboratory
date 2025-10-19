import React, { useState, useEffect } from "react";
import { FaEdit, FaSave, FaCogs, FaLayerGroup, FaCheckCircle, FaTimesCircle, FaDollarSign } from "react-icons/fa";
import { adminDefaultsService } from "../../api/adminDefaultsService";
import api from "../../api/http";

const AdminDefaultsPage = () => {
  const [models, setModels] = useState([]);
  const [selectedSet, setSelectedSet] = useState(null);
  const [params, setParams] = useState([]);
  const [desc, setDesc] = useState("");
  const [catalog, setCatalog] = useState({});
  const [message, setMessage] = useState(null);

  // === Tarification ===
  const [costPerSec, setCostPerSec] = useState(0);
  const [costLoading, setCostLoading] = useState(true);

  useEffect(() => {
    loadModels();
    loadPricing();
  }, []);

  const loadModels = async () => {
    const res = await adminDefaultsService.listModels();
    setModels(res || []);
  };

  const loadPricing = async () => {
    try {
      setCostLoading(true);
      const res = await api.get("/admin/pricing");
      setCostPerSec(res.data.cost_per_sec);
    } catch (err) {
      console.error("Erreur chargement tarif:", err);
      setMessage({ type: "error", text: "Impossible de charger la tarification." });
    } finally {
      setCostLoading(false);
    }
  };

  const updatePricing = async () => {
    try {
      await api.post("/admin/pricing", { cost_per_sec: costPerSec });
      setMessage({ type: "success", text: "✅ Tarification mise à jour avec succès !" });
    } catch (err) {
      console.error("Erreur update pricing:", err);
      setMessage({ type: "error", text: "❌ Erreur lors de la mise à jour de la tarification." });
    }
  };

  const loadSet = async (setId, modelId, modelName) => {
    const setRes = await adminDefaultsService.getSet(setId);
    const catRes = await api.get(`/admin/defaults/catalog/${modelId}/${setId}`); // ← ici on passe le setId aussi

    setSelectedSet({ ...setRes, model_name: modelName });
    setParams(setRes.params || []);
    setDesc(setRes.description || "");
    setCatalog(catRes.data || {});
    setMessage(null);
  };

  const updateParam = (idx, value) => {
    const newParams = [...params];
    if (Array.isArray(value)) {
      newParams[idx].default_value = JSON.stringify(value);
    } else {
      newParams[idx].default_value = value;
    }
    setParams(newParams);
  };

  const saveSet = async () => {
    try {
      const normalizedParams = params.map((p) => {
        let val = p.default_value;
        try {
          const parsed = typeof val === "string" ? JSON.parse(val) : val;
          val = JSON.stringify(parsed);
        } catch {
          if (!isNaN(Number(val))) {
            val = Number(val);
          } else if (val === "true" || val === "false") {
            val = val === "true";
          } else {
            val = JSON.stringify(val);
          }
        }
        return { ...p, default_value: val };
      });

      await adminDefaultsService.updateSet(selectedSet.set_id, {
        description: desc,
        params: normalizedParams,
      });

      setMessage({ type: "success", text: "✅ Paramètres par défaut mis à jour !" });
      loadModels();
    } catch (err) {
      setMessage({ type: "error", text: "❌ Erreur lors de la mise à jour." });
    }
  };

  const isNumeric = (val) => {
    if (Array.isArray(val)) return false;
    return !isNaN(Number(val));
  };

  const formatOptimization = (optMethod) => {
    return optMethod === "none" ? "Sans optimisation" : "Avec optimisation";
  };
  const parseValue = (val) => {
    try {
      return JSON.parse(val);
    } catch {
      return val;
    }
  };

  return (
        <div className="p-8 text-white">
          <h1 className="text-3xl font-bold mb-8 flex items-center gap-3">
            <FaCogs className="text-blue-400" /> Gestion des hyperparamètres par défaut
          </h1>

          {/* Message global */}
          {message && (
            <div
              className={`mb-6 p-3 rounded flex items-center gap-2 ${
                message.type === "success" ? "bg-green-700 text-green-200" : "bg-red-700 text-red-200"
              }`}
            >
              {message.type === "success" ? <FaCheckCircle /> : <FaTimesCircle />}
              <span>{message.text}</span>
            </div>
          )}

          {/* === Section Tarification === */}
          <div className="mb-10 bg-gray-800 p-6 rounded-lg shadow-lg border border-gray-700">
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
              <FaDollarSign className="text-green-400" /> Tarification (coût unitaire)
            </h2>
            {costLoading ? (
              <p>Chargement...</p>
            ) : (
              <div className="flex items-center gap-4">
                <input
                  type="number"
                  step="0.0001"
                  value={costPerSec}
                  onChange={(e) => setCostPerSec(e.target.value)}
                  className="px-3 py-2 bg-gray-700 rounded border border-gray-600 w-40"
                />
                <span className="text-gray-300">MAD / seconde</span>
                <button
                  onClick={updatePricing}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-500 rounded flex items-center gap-2"
                >
                  <FaSave /> Sauvegarder
                </button>
              </div>
            )}
          </div>

          {/* Liste des modèles */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {models.map((m) => (
              <div
                key={m.model_id}
                className="bg-gray-800 p-5 rounded-lg shadow-lg border border-gray-700 hover:border-blue-500 transition"
              >
                <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
                  <FaLayerGroup className="text-green-400" /> {m.name} ({m.task_type})
                </h2>
                {m.sets.map((s) => (
                  <button
                    key={s.set_id}
                    onClick={() => loadSet(s.set_id, m.model_id, m.name)}
                    className="block mt-2 px-4 py-2 rounded bg-blue-600 hover:bg-blue-500 w-full text-left text-sm font-medium"
                  >
                    {m.task_type === "classification"
                      ? `${s.classification_type} – ${formatOptimization(s.optimization_method)}`
                      : formatOptimization(s.optimization_method)}
                  </button>
                ))}
              </div>
            ))}
          </div>

          {/* Édition d’un set */}
          {selectedSet && (
            <div className="mt-12 bg-gray-800 p-6 rounded-lg shadow-xl border border-gray-700">
              <h2 className="text-2xl font-bold mb-4 flex items-center gap-2">
                <FaEdit className="text-yellow-400" /> Modifier hyperparamètres :{" "}
                <span className="text-blue-300">{selectedSet.model_name}</span>
                <button
                  onClick={() => setSelectedSet(null)}
                  className="ml-auto px-3 py-1 bg-red-600 hover:bg-red-500 rounded text-sm font-medium"
                >
                  ✖ Fermer
                </button>
              </h2>

              <p className="text-sm text-gray-400 mb-6 italic">
                {selectedSet.task_type === "classification"
                  ? `Type : ${selectedSet.classification_type} – ${formatOptimization(
                      selectedSet.optimization_method
                    )}`
                  : formatOptimization(selectedSet.optimization_method)}
              </p>

              <div className="mb-6">
                <label className="block mb-2 font-medium">Description</label>
                <input
                  value={desc}
                  onChange={(e) => setDesc(e.target.value)}
                  className="w-full p-2 bg-gray-700 rounded border border-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-400"
                />
              </div>

              <div className="space-y-5">
                {params.map((p, idx) => {
                  const allowed = catalog[p.name] || [];
                  const parsedVal = parseValue(p.default_value);
                  const isOptimization = selectedSet.optimization_method !== "none";

                  return (
                    <div key={p.name} className="bg-gray-700 p-3 rounded border border-gray-600">
                      <label className="block text-sm font-semibold mb-2">{p.name}</label>
                      {isOptimization && Array.isArray(parsedVal) ? (
                        <div className="space-y-2">
                          {parsedVal.map((val, i) => (
                            <div key={i} className="flex items-center gap-2">
                              {allowed.length > 0 ? (
                                <select
                                  value={val}
                                  onChange={(e) => {
                                    const copy = [...parsedVal];
                                    copy[i] = e.target.value;
                                    updateParam(idx, copy);
                                  }}
                                  className="flex-1 p-2 bg-gray-800 rounded border border-gray-600"
                                >
                                  {allowed.map((opt, j) => (
                                    <option key={j} value={opt}>
                                      {opt}
                                    </option>
                                  ))}
                                </select>
                              ) : (
                                <input
                                  value={val}
                                  onChange={(e) => {
                                    const copy = [...parsedVal];
                                    copy[i] = e.target.value;
                                    updateParam(idx, copy);
                                  }}
                                  className="flex-1 p-2 bg-gray-800 rounded border border-gray-600"
                                />
                              )}
                              <button
                                onClick={() => {
                                  const copy = parsedVal.filter((_, j) => j !== i);
                                  updateParam(idx, copy);
                                }}
                                className="px-2 py-1 bg-red-600 hover:bg-red-500 rounded text-sm"
                              >
                                Suppr
                              </button>
                            </div>
                          ))}
                          <button
                            onClick={() =>
                              updateParam(idx, [...parsedVal, allowed.length > 0 ? allowed[0] : ""])
                            }
                            className="mt-2 px-3 py-1 bg-blue-600 hover:bg-blue-500 rounded text-sm"
                          >
                            ➕ Ajouter une valeur
                          </button>
                        </div>
                      ) : (
                        <>
                          {allowed.length > 0 ? (
                            <select
                              value={
                                Array.isArray(parsedVal)
                                  ? (parsedVal.length > 0 ? parsedVal[0] : "")
                                  : parsedVal ?? ""
                              }
                              onChange={(e) => updateParam(idx, e.target.value)}
                              className="w-full p-2 bg-gray-800 rounded border border-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-400"
                            >
                              {allowed.map((opt, i) => (
                                <option key={i} value={opt}>
                                  {opt}
                                </option>
                              ))}
                            </select>
                          ) : (
                            <input
                              type={isNumeric(parsedVal) ? "number" : "text"}
                              value={Array.isArray(parsedVal) ? parsedVal[0] : parsedVal}
                              onChange={(e) => updateParam(idx, e.target.value)}
                              className="w-full p-2 bg-gray-800 rounded border border-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-400"
                            />
                          )}
                        </>
                      )}
                    </div>
                  );
                })}
              </div>

              <button
                onClick={saveSet}
                className="mt-8 px-6 py-2 bg-green-600 hover:bg-green-500 rounded font-semibold flex items-center gap-2"
              >
                <FaSave /> Sauvegarder
              </button>
            </div>
          )}
    </div>
  );
};

export default AdminDefaultsPage;
