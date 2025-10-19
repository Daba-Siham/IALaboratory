import React, { useState, useEffect } from 'react';
import { FaBrain, FaCog, FaCheck, FaPlus, FaTrash, FaPaperPlane, FaInfoCircle } from 'react-icons/fa';
import { trainingService } from '../../api/trainingService';
import { requestModelService } from '../../api/requestModelService';

const note = (s) => {
  if (s === null || s === undefined) return "";
  return String(s).trim();
};

const splitMulti = (s) => {
  const str = note(s);
  return str.split(',')
    .map(v => v.trim())
    .filter(v => v.length > 0);
};


const parseHpValue = (v) => {
  if (!v) return [];
  try {
    const parsed = typeof v === 'string' ? JSON.parse(v) : v;
    // On a des cas où la valeur est une liste de listes (ex: neurons_per_layer)
    // On normalise tout en string pour l’affichage.
    const toStr = (x) => (typeof x === 'string' ? x : JSON.stringify(x));
    return Array.isArray(parsed) ? parsed.map(toStr) : [];
  } catch {
    // si jamais value est du CSV (rare chez toi), fallback simple
    return String(v)
      .replace(/^\[|\]$/g, '') // enlève crochets éventuels
      .split(',')
      .map(s => s.trim())
      .filter(Boolean);
  }
};

// ====== Composants UI ======
const ModelCard = ({ model, isSelected, onAdd, onRemove }) => (
  <div className={`p-4 rounded-lg border-2 transition-all ${
    isSelected
      ? 'border-blue-500 bg-blue-900/20'
      : 'border-gray-600 bg-gray-800/50 hover:border-gray-500'
  }`}>
    <div className="flex items-center justify-between mb-3">
      <div className="flex items-center">
        <FaBrain className="text-blue-500 mr-3" />
        <div>
          <h3 className="text-lg font-semibold text-white">{model.name}</h3>
          <p className="text-sm text-gray-400">{model.task_type}</p>
        </div>
      </div>
      {isSelected ? (
        <button
          onClick={() => onRemove(model.model_id)}
          className="p-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
          title="Retirer"
        >
          <FaTrash />
        </button>
      ) : (
        <button
          onClick={() => onAdd(model)}
          className="p-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
          title="Ajouter"
        >
          <FaPlus />
        </button>
      )}
    </div>
    <p className="text-gray-300 text-sm">{model.description}</p>
  </div>
);

const SelectedModelCard = ({
  model,
  hpCatalog = [],
  onToggleDefault,
  onRemove,
  onChangeHPValue
}) => (
  <div className="bg-gray-800/50 p-4 rounded-lg">
    <div className="flex items-center justify-between mb-3">
      <div className="flex items-center">
        <FaBrain className="text-green-500 mr-3" />
        <div>
          <h3 className="text-lg font-semibold text-white">{model.name}</h3>
          <p className="text-sm text-gray-400">{model.task_type}</p>
        </div>
      </div>
      <button
        onClick={() => onRemove(model.model_id)}
        className="p-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
        title="Retirer"
      >
        <FaTrash />
      </button>
    </div>

    <div className="space-y-3">
      <label className="flex items-center">
        <input
          type="checkbox"
          checked={model.use_default_hyperparams}
          onChange={(e) => onToggleDefault(model.model_id, e.target.checked)}
          className="mr-2"
        />
        <span className="text-gray-300">Utiliser les hyperparamètres par défaut</span>
      </label>

      {!model.use_default_hyperparams && (
        <div className="mt-2 space-y-2">
          <div className="flex items-start text-xs text-gray-400 gap-2">
            <FaInfoCircle className="mt-0.5" />
            <span>
              {/*
                Texte d’aide dynamique selon optimisation :
              */}
              {/**/}
              {model._optMethod === 'none' ? (
                <>Choisissez <b>une valeur</b> par hyperparamètre.</>
              ) : (
                <>Choisissez <b>une ou plusieurs valeurs</b> (Ctrl/Cmd + clic) pour au moins un hyperparamètre.</>
              )}
            </span>
          </div>

          {hpCatalog.length === 0 ? (
            <div className="text-gray-400 text-sm">Aucun hyperparamètre configurable pour ce modèle.</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {hpCatalog.map(hp => {
                const options = parseHpValue(hp.value);
                const multi = model._optMethod !== 'none';
                const current = model.hp_values?.[hp.hyperparam_id] ?? (multi ? [] : '');

                // Récupère helpers (liens maître/esclave)
                const isMaster = ["n_layers", "conv_layers", "dense_layers"].includes(hp.name);
                const slaveMap = {
                  n_layers: "neurons_per_layer",
                  conv_layers: "filters",
                  dense_layers: "dense_neurons"
                };
                const slaveName = slaveMap[hp.name];

                return (
                  <div key={hp.hyperparam_id} className="bg-gray-700/50 rounded-lg p-3">
                    <div className="text-sm text-gray-200 mb-1">{hp.name}</div>

                    {/* Cas spécial: epochs */}
                    {hp.name === "epochs" ? (
                      <input
                        type="number"
                        min="1"
                        step="1"
                        placeholder="ex: 10 ou 20"
                        value={current}
                        onChange={(e) =>
                          onChangeHPValue(model.model_id, hp.hyperparam_id, e.target.value)
                        }
                        className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                      />
                    ) : hp.name === "dropout" ? (
                      <input
                        type="number"
                        min="0" max="1" step="0.1"
                        value={current}
                        placeholder="0.0 – 1.0"
                        onChange={(e) => {
                          let val = parseFloat(e.target.value);
                          if (isNaN(val)) val = 0;
                          if (val < 0) val = 0;
                          if (val > 1) val = 1;
                          onChangeHPValue(model.model_id, hp.hyperparam_id, val);
                        }}
                        className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                      />
                    ) : hp.name === "kernel_size" ? (
                      <input
                        type="number"
                        min="1"
                        step="1"
                        value={current}
                        placeholder="ex: 3"
                        onChange={(e) => {
                          let val = parseInt(e.target.value || "1", 10);
                          if (val <= 0) val = 1;
                          onChangeHPValue(model.model_id, hp.hyperparam_id, val);
                        }}
                        className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                      />
                    ) : hp.name === "pool_size" ? (
                      <input
                        type="number"
                        min="1"
                        step="1"
                        value={current}
                        placeholder="ex: 2"
                        onChange={(e) => {
                          let val = parseInt(e.target.value || "1", 10);
                          if (val <= 0) val = 1;
                          onChangeHPValue(model.model_id, hp.hyperparam_id, val);
                        }}
                        className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                      />
                    ) : isMaster ? (
                      // Cas des hyperparams maîtres (n_layers, conv_layers, dense_layers)
                      <input
                        type="number"
                        min="1"
                        value={current || 1}
                        onChange={(e) => {
                          const n = parseInt(e.target.value || "1", 10);
                          onChangeHPValue(model.model_id, hp.hyperparam_id, n);

                          // initialise aussi l'esclave (neurons_per_layer, filters, dense_neurons)
                          const slaveHp = hpCatalog.find(h => h.name === slaveName);
                          if (slaveHp) {
                            const arr = Array(n).fill(64); // valeurs par défaut
                            onChangeHPValue(model.model_id, slaveHp.hyperparam_id, JSON.stringify(arr));
                          }
                        }}
                        className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                      />
                    ) : ["neurons_per_layer", "filters", "dense_neurons"].includes(hp.name) ? (
                      // Cas des hyperparams esclaves → champs dynamiques selon le maître
                      <div>
                        {(Array.isArray(current) ? current : (() => {
                          try { return JSON.parse(current); } catch { return []; }
                        })()).map((val, idx, arr) => (
                          <input
                            key={idx}
                            type="number"
                            placeholder={`${hp.name} ${idx+1}`}
                            value={val}
                            onChange={(e) => {
                              let newArr = [...arr];
                              newArr[idx] = parseInt(e.target.value || "0", 10);
                              onChangeHPValue(model.model_id, hp.hyperparam_id, JSON.stringify(newArr));
                            }}
                            className="w-full mb-2 p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                          />
                        ))}
                      </div>
                    ) : options.length > 0 ? (
                      // Cas normal avec liste d’options
                      multi ? (
                        <select
                          multiple
                          size={Math.min(6, options.length)}
                          className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                          value={Array.isArray(current) ? current : splitMulti(current)}
                          onChange={(e) => {
                            const sel = Array.from(e.target.selectedOptions).map(o => o.value);
                            onChangeHPValue(model.model_id, hp.hyperparam_id, sel.join(','));
                          }}
                        >
                          {options.map(opt => (
                            <option key={opt} value={opt}>{opt}</option>
                          ))}
                        </select>
                      ) : (
                        <select
                          className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                          value={current}
                          onChange={(e) =>
                            onChangeHPValue(model.model_id, hp.hyperparam_id, e.target.value)
                          }
                        >
                          <option value="">— choisir —</option>
                          {options.map(opt => (
                            <option key={opt} value={opt}>{opt}</option>
                          ))}
                        </select>
                      )
                    ) : (
                      // fallback input texte libre
                      <input
                        type="text"
                        placeholder="ex: 0.01,0.1,1"
                        value={current}
                        onChange={(e) =>
                          onChangeHPValue(model.model_id, hp.hyperparam_id, e.target.value)
                        }
                        className="w-full p-2 bg-gray-800 border border-gray-700 rounded text-gray-100 text-sm"
                      />
                    )}

                    {!!hp.value && (
                      <div className="mt-1 text-[11px] text-gray-400">
                        Valeurs possibles: {typeof hp.value === 'string' ? hp.value : JSON.stringify(hp.value)}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

          )}
        </div>
      )}

    </div>
  </div>
);

// ====== Page ======
const ModelesPage = ({ selectedDataset, onBack, onNext }) => {
  const [availableModels, setAvailableModels] = useState([]);
  const [selectedModels, setSelectedModels] = useState([]);
  // hpByModelId: { [model_id]: [{hyperparam_id, name, value}] }
  const [hpByModelId, setHpByModelId] = useState({});

  const [trainingConfig, setTrainingConfig] = useState({
    cross_validation: false,
    cv_folds: 5,
    optimization_method: 'none', // 'none' | 'random' | 'grid' | 'bayesian'
    n_iter_random: 10
  });

  const [loading, setLoading] = useState(false);
  const [loadingModels, setLoadingModels] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const ds = selectedDataset || (() => {
    try { return JSON.parse(localStorage.getItem('selectedDataset') || 'null'); }
    catch { return null; }
  })();

  useEffect(() => {
    const run = async () => {
      if (!ds?.dataset_id) return;
      try {
        // 1) récupère le type de tâche du dataset
        const data = await requestModelService.detectTaskType(ds.dataset_id);

        // 2) récupère tous les modèles
        const models = await requestModelService.getAvailableModels();

        // 3) filtre selon task_type
        if (data?.task_type) {
          const filtered = models.filter(m => m.task_type === data.task_type);
          setAvailableModels(filtered);
        } else {
          setAvailableModels(models);
        }
      } catch (e) {
        console.error("Erreur détection task_type", e);
        setAvailableModels([]); // évite un état incohérent
      }
    };
    run();
  }, [ds?.dataset_id]);

    

  // Ajoute un modèle + charge ses hyperparams si absents
  const addModel = async (model) => {
    setError('');
    if (selectedModels.some(m => m.model_id === model.model_id)) return;

    // modèle sélectionné local
    const newModel = {
      model_id: model.model_id,
      name: model.name,
      task_type: model.task_type,
      description: model.description,
      use_default_hyperparams: true,
      // hp_values: { [hyperparam_id]: "value,or,values" }
      hp_values: {}
    };

    setSelectedModels(prev => [...prev, newModel]);

    // si on a déjà les HP en cache, ne rien faire
    if (hpByModelId[model.model_id]?.length) return;

    // essaie d'abord de lire hp depuis model (si l’API renvoie déjà la relation)
    let hp = Array.isArray(model.hyperparameters) ? model.hyperparameters : null;

    // sinon, fetch côté API
    if (!hp) {
      try {
        hp = await requestModelService.getHyperparameters(model.model_id, ds.dataset_id);
      } catch (e) {
        console.warn("Impossible de charger les hyperparamètres pour", model.model_id, e);
        hp = [];
      }
    }
    setHpByModelId(prev => ({ ...prev, [model.model_id]: hp || [] }));
  };

  const removeModel = (modelId) => {
    setSelectedModels(prev => prev.filter(m => m.model_id !== modelId));
  };

  const toggleUseDefault = (modelId, useDefault) => {
    setSelectedModels(prev => prev.map(m =>
      m.model_id === modelId ? { ...m, use_default_hyperparams: useDefault } : m
    ));
  };

  const changeHPValue = (modelId, hyperparamId, value) => {
    setSelectedModels(prev => prev.map(m =>
      m.model_id === modelId
        ? { ...m, hp_values: { ...(m.hp_values || {}), [hyperparamId]: value } }
        : m
    ));
  };

  

  // ===== Validation métier avant submit =====
  const validateBeforeSubmit = () => {
    if (!ds?.dataset_id) {
      return "Veuillez sélectionner un dataset.";
    }
    if (selectedModels.length === 0) {
      return "Veuillez sélectionner au moins un modèle.";
    }
    if (trainingConfig.cross_validation) {
      const k = Number(trainingConfig.cv_folds);
      if (!Number.isInteger(k) || k < 2 || k > 20) {
        return "Nombre de plis (CV) invalide. Choisissez une valeur entre 2 et 20.";
      }
    }
    // Règle: optimisation ≠ none ET hyperparams manuels => au moins un HP avec ≥ 2 valeurs
    if (trainingConfig.optimization_method !== 'none') {
      for (const m of selectedModels) {
        if (m.use_default_hyperparams) continue;
        const hpValues = m.hp_values || {};
        const hasMulti = Object.values(hpValues).some(v => splitMulti(v).length >= 2);
        if (!hasMulti) {
          return `Pour le modèle "${m.name}", fournissez au moins un hyperparamètre avec ≥ 2 valeurs (ex: "64,128").`;
        }
      }
    }
    return null;
  };

  // Construit le payload attendu par l’API
  const buildPayload = () => {
    const models = selectedModels.map(m => {
      if (m.use_default_hyperparams) {
        return {
          model_id: m.model_id,
          use_default_hyperparams: true,
          hyperparameters: []
        };
      }
      // Manual: convertir hp_values -> [{hyperparam_id, selected_value}]
      const hpList = [];
      const catalog = hpByModelId[m.model_id] || [];
      const validIds = new Set(catalog.map(hp => hp.hyperparam_id));

      for (const [hpIdStr, rawVal] of Object.entries(m.hp_values || {})) {
        const hpId = Number(hpIdStr);
        if (!validIds.has(hpId)) continue;
        // on stocke tel quel (CSV autorisé) — le back pourra splitter si besoin
        const selected_value = note(rawVal);
        if (selected_value.length === 0) continue;
        hpList.push({
          hyperparam_id: hpId,
          selected_value
        });
      }

      return {
        model_id: m.model_id,
        use_default_hyperparams: false,
        hyperparameters: hpList
      };
    });

    return {
      dataset_id: ds.dataset_id,
      cross_validation: !!trainingConfig.cross_validation,
      cv_folds: trainingConfig.cross_validation ? Number(trainingConfig.cv_folds) : null,
      optimization_method: trainingConfig.optimization_method,
      n_iter_random: trainingConfig.optimization_method === 'random'
        ? Number(trainingConfig.n_iter_random || 10)
        : null,
      models
    };
  };

  const submitTrainingRequest = async () => {
    setError('');
    setSuccess('');
    const err = validateBeforeSubmit();
    if (err) {
      setError(err);
      return;
    }

    try {
      setLoading(true);
      const payload = buildPayload();
      const result = await trainingService.createTrainingRequest(payload);

      if (result?.status === 'ok') {
        setSuccess("Demande d'entraînement envoyée avec succès.");
        // Laisse 1–2s pour l’UX puis onNext(request_id)
        setTimeout(() => {
          onNext && onNext(result.request_id);
        }, 1200);
      } else {
        setError(result?.message || "Erreur lors de l'envoi de la demande.");
      }
    } catch (e) {
      console.error('Erreur lors de l’envoi de la demande:', e);
      setError("Erreur lors de l'envoi de la demande.");
    } finally {
      setLoading(false);
    }
  };



  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Sélection des Modèles</h1>
          <p className="text-gray-400 mt-1">Choisissez les modèles, configurez les hyperparamètres et l'entraînement</p>
          {ds?.name && (
            <div className="text-sm text-gray-500 mt-1">
              Dataset: <span className="text-gray-300">{ds.name}</span>
            </div>
          )}
        </div>
        <div className="flex space-x-3">
          <button
            onClick={onBack}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg transition-colors"
          >
            Retour
          </button>
          <button
            onClick={submitTrainingRequest}
            disabled={loading || selectedModels.length === 0}
            className="flex items-center px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white rounded-lg transition-colors"
          >
            <FaPaperPlane className="mr-2" />
            Envoyer la demande
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-900/30 border border-red-700 text-red-300 rounded-lg">
          {error}
        </div>
      )}
      {success && (
        <div className="p-4 bg-green-900/30 border border-green-700 text-green-300 rounded-lg">
          {success}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Modèles disponibles */}
        <div>
          <h2 className="text-xl font-semibold text-white mb-4">Modèles disponibles</h2>
          <div className="space-y-3">
            {loadingModels ? (
              <div className="flex items-center justify-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
                <span className="ml-3 text-gray-400">Chargement des modèles...</span>
              </div>
            ) : (
              (availableModels || []).map((model) => (
                <ModelCard
                  key={model.model_id}
                  model={model}
                  isSelected={selectedModels.some(m => m.model_id === model.model_id)}
                  onAdd={addModel}
                  onRemove={removeModel}
                />
              ))
            )}
          </div>
        </div>

        {/* Modèles sélectionnés */}
        <div>
          <h2 className="text-xl font-semibold text-white mb-4">
            Modèles sélectionnés ({selectedModels.length})
          </h2>
          <div className="space-y-3">
            {selectedModels.length === 0 ? (
              <div className="p-8 text-center text-gray-400">
                <FaBrain className="mx-auto text-4xl mb-3" />
                <p>Aucun modèle sélectionné</p>
              </div>
            ) : (
              selectedModels.map((model) => (
                <SelectedModelCard
                  key={model.model_id}
                  model={{ ...model, _optMethod: trainingConfig.optimization_method }}
                  hpCatalog={hpByModelId[model.model_id] || []}
                  onToggleDefault={toggleUseDefault}
                  onRemove={removeModel}
                  onChangeHPValue={changeHPValue}
                />
              ))
            )}
          </div>
        </div>
      </div>

      {/* Configuration de l'entraînement */}
      <div className="bg-gray-800/50 p-6 rounded-lg">
        <h2 className="text-xl font-semibold text-white mb-4">Configuration de l'entraînement</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-4">
            <div>
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={trainingConfig.cross_validation}
                  onChange={(e) => setTrainingConfig(prev => ({
                    ...prev,
                    cross_validation: e.target.checked
                  }))}
                  className="mr-2"
                />
                <span className="text-gray-300">Validation croisée</span>
              </label>
            </div>

            {trainingConfig.cross_validation && (
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Nombre de plis
                </label>
                <input
                  type="number"
                  min="2"
                  max="20"
                  value={trainingConfig.cv_folds}
                  onChange={(e) => setTrainingConfig(prev => ({
                    ...prev,
                    cv_folds: parseInt(e.target.value || '5', 10)
                  }))}
                  className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            )}
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Méthode d'optimisation
              </label>
              <select
                value={trainingConfig.optimization_method}
                onChange={(e) => setTrainingConfig(prev => ({
                  ...prev,
                  optimization_method: e.target.value
                }))}
                className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="none">Aucune optimisation</option>
                <option value="random">Recherche aléatoire</option>
                <option value="grid">Recherche en grille</option>
                <option value="bayesian">Optimisation bayésienne</option>
              </select>
            </div>

            {trainingConfig.optimization_method === 'random' && (
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Nombre d'itérations (random)
                </label>
                <input
                  type="number"
                  min="1"
                  max="100"
                  value={trainingConfig.n_iter_random}
                  onChange={(e) => setTrainingConfig(prev => ({
                    ...prev,
                    n_iter_random: parseInt(e.target.value || '10', 10)
                  }))}
                  className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ModelesPage;
