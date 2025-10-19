// src/components/user/PretraitementPage.jsx
import React, { useState, useEffect, useMemo } from "react";
import {
  FaTrash, FaExchangeAlt, FaExclamationTriangle, FaCode,
  FaFilter, FaPlus, FaDownload, FaCheck, FaTimes
} from "react-icons/fa";
import { useParams, useNavigate } from "react-router-dom";
import { datasetService } from "../../api/datasetService";

const Chip = ({ children }) => (
  <span className="inline-block px-2 py-0.5 rounded bg-gray-700/70 text-gray-200 text-xs mr-1 mb-1">
    {children}
  </span>
);

const SectionCard = ({ title, icon: Icon, tag, children }) => (
  <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5 hover:border-gray-700 transition-colors">
    <div className="flex items-center justify-between mb-4">
      <div className="flex items-center gap-3">
        <span className="w-9 h-9 rounded-full bg-indigo-500/15 text-indigo-400 grid place-items-center">
          <Icon size={16} />
        </span>
        <h3 className="text-white font-semibold">{title}</h3>
      </div>
      {tag}
    </div>
    {children}
  </div>
);

// Parse robuste de columns_overview
function getColumnNamesFromOverview(columns_overview) {
  if (!columns_overview) return [];
  if (typeof columns_overview === "string") {
    try { return getColumnNamesFromOverview(JSON.parse(columns_overview)); }
    catch { return []; }
  }
  if (Array.isArray(columns_overview)) return columns_overview.map(c => c?.name).filter(Boolean);
  if (typeof columns_overview === "object") return Object.keys(columns_overview);
  return [];
}

const PretraitementPage = ({ selectedDataset, selectedDatasetId, selectedSource = "raw", onBack, onNext }) => {
  const { datasetId } = useParams();
  const dsId = Number(selectedDatasetId || selectedDataset?.dataset_id || datasetId || 0);
  const navigate = useNavigate();

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [datasetMeta, setDatasetMeta] = useState(null); // name, n_rows, n_columns…
  const [columns, setColumns] = useState([]);
  const [numericColumns, setNumericColumns] = useState([]);
  const [appliedSteps, setAppliedSteps] = useState([]);
  const [convertCols, setConvertCols] = useState([]);
  const loadedRef = React.useRef(false);

  const [plan, setPlan] = useState({
    remove_columns: [],
    convert_numeric: [],
    handle_nulls: "",
    encoding: "",
    outlier_method: "",
    outlier_columns: [],
    oversampling: "",
  });

  // recharge le meta + colonnes depuis le back (post-commit)
  const refreshInfo = async () => {
    try {
      // après un commit, on recharge logiquement le "cleaned" (si dispo), sinon raw
      let info;
      try {
        info = await datasetService.getInfo(dsId, "cleaned");
      } catch {
        info = await datasetService.getInfo(dsId, "raw", { fresh: true });
      }
      setDatasetMeta(info);
      const cols = getColumnNamesFromOverview(info?.columns_overview);
      setColumns(cols);
      setNumericColumns(info?.numeric_stats ? Object.keys(info.numeric_stats) : []);
    } catch (e) {
      console.error(e);
    }
  };


  useEffect(() => {
    if (loadedRef.current) return;   
    loadedRef.current = true;
    console.log("[Pretraitement] dsId=", dsId, "selectedSource=", selectedSource);
    const token =
      localStorage.getItem("token") ||
      localStorage.getItem("access_token") ||
      sessionStorage.getItem("token");

    if (!token) { setError("Veuillez vous reconnecter."); return; }
    if (!dsId)  { setError("Aucun dataset sélectionné."); return; }

    (async () => {
      try {
       // on part de la source demandée (raw | cleaned)
        const initialSrc = (selectedSource === "cleaned") ? "cleaned" : "raw";
        const info = await datasetService.getInfo(dsId, initialSrc, { fresh: initialSrc === "raw" });
        setDatasetMeta(info);
        const cols = getColumnNamesFromOverview(info?.columns_overview);
        setColumns(cols);
        setNumericColumns(info?.numeric_stats ? Object.keys(info.numeric_stats) : []);

        // BONUS : si on arrive depuis "Nettoyé", synchroniser le plan de suppression
        if (initialSrc === "cleaned") {
          // Récupère aussi le RAW pour déduire les colonnes qui ont été supprimées
          const rawInfo = await datasetService.getInfo(dsId, "raw");
          const rawCols = getColumnNamesFromOverview(rawInfo?.columns_overview);
          const cleanedCols = cols;
          const removed = rawCols.filter(c => !cleanedCols.includes(c));
          if (removed.length) {
            setPlan(p => ({ ...p, remove_columns: Array.from(new Set([...(p.remove_columns||[]), ...removed])) }));
          }
        }
      } catch (e) {
        console.error(e);
        setError("Impossible de charger les informations du dataset.");
      }
    })();
  }, [dsId, selectedSource]);

  const stage = async (stepLabel, partialPayload, applyNow = true) => {
    try {
      setLoading(true);
      setError("");

      // on fusionne localement pour l’UI…
      const nextLocalPlan = { ...plan, ...partialPayload };
      setPlan(nextLocalPlan);

      // …mais on n’envoie au backend que le *diff* nettoyé
      const payload = cleanStagePayload(partialPayload);

      // Rien à envoyer ? on ne tape pas l’API
      if (Object.keys(payload).length === 0) {
        setSuccess(`Rien à envoyer pour "${stepLabel}"`);
        setTimeout(() => setSuccess(""), 1500);
        return;
      }
      await datasetService.stagePreprocessing(dsId, payload);

      // if (applyNow) {
      //   await datasetService.commitPreprocessing(dsId);
      //   // Ajustements optimistes locaux :
      //   if (payload.remove_columns?.length) {
      //     setColumns(prev => prev.filter(c => !payload.remove_columns.includes(c)));
      //     setNumericColumns(prev => prev.filter(c => !payload.remove_columns.includes(c)));
      //   }
      //   if (payload.convert_numeric?.length) {
      //     // on ajoute ces colonnes dans la liste num si absentes
      //     setNumericColumns(prev => Array.from(new Set([...prev, ...payload.convert_numeric])));
      //   }
      //   // recharge côté serveur pour être 100% synchro
      //   await refreshInfo();
      //   try {
      //     const prev = await datasetService.preview(dsId, 20, "cleaned");
      //     // si tu as un state pour l’aperçu, mets-le à jour ici
      //   } catch (e) { console.error(e); }
      // }

      setAppliedSteps(prev => (prev.includes(stepLabel) ? prev : [...prev, stepLabel]));
      setSuccess(`Étape "${stepLabel}" préparée`);
      setTimeout(() => setSuccess(""), 2500);
    } catch (e) {
      console.error(e);
      // remonter un message backend s’il existe
      const msg = e?.response?.data?.message || e?.response?.data?.error || e.message;
      setError(`Erreur lors de l'étape "${stepLabel}" : ${msg}`);
    } finally {
      setLoading(false);
    }
  };
  
  const downloadCleaned = async () => {
    try {
      setLoading(true);
      setError("");
      const blob = await datasetService.downloadCleanedDataset(dsId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `dataset_${dsId}_cleaned.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      setSuccess("Fichier téléchargé.");
      setTimeout(() => setSuccess(""), 2500);
    } catch (e) {
      console.error(e);
      setError("Erreur lors du téléchargement du fichier.");
    } finally {
      setLoading(false);
    }
  };

  const summary = useMemo(
    () => [
      plan.remove_columns?.length ? { k: "Suppression de colonnes", v: plan.remove_columns } : null,
      plan.convert_numeric?.length ? { k: "Conversion numérique", v: plan.convert_numeric } : null,
      plan.handle_nulls ? { k: "Valeurs nulles", v: [plan.handle_nulls] } : null,
      plan.encoding ? { k: "Encodage", v: [plan.encoding] } : null,
      plan.outlier_method
        ? { k: "Outliers", v: plan.outlier_method === "none" ? ["none"] : [plan.outlier_method, ...(plan.outlier_columns || [])] }
        : null,
      plan.oversampling ? { k: "Équilibrage", v: [plan.oversampling] } : null,
    ].filter(Boolean),
    [plan]
  );

  function cleanStagePayload(obj) {
    const out = {};
    for (const [k, v] of Object.entries(obj || {})) {
      if (v === undefined || v === null) continue;
      if (typeof v === "string" && v.trim() === "") continue; // pas d'empty string
      if (Array.isArray(v) && v.length === 0) continue;       // pas de liste vide
      // booleans: on n’envoie que true (false = pas d’option)
      if (typeof v === "boolean") { if (v) out[k] = v; continue; }
      out[k] = v;
    }
    return out;
  };
  const isPlanEmpty = (p = {}) => {
    const keys = ["remove_columns","convert_numeric","convert_numeric_columns","handle_nulls","encoding","outlier_method","outlier_columns","oversampling","fill_constant"];
    for (const k of keys) {
      const v = p?.[k];
      if (v === undefined || v === null) continue;
      if (typeof v === "string" && v.trim() === "") continue;
      if (Array.isArray(v) && v.length === 0) continue;
      return false;
    }
    return true;
  };

  const commitAll = async () => {
    try {
      setLoading(true); setError("");
      const payload = {};
      if (plan.remove_columns?.length) payload.remove_columns = plan.remove_columns;
      if (plan.convert_numeric?.length) payload.convert_numeric_columns = plan.convert_numeric;
      if (plan.handle_nulls) {
        payload.handle_nulls = plan.handle_nulls;
        if (plan.handle_nulls === "constant" && plan.fill_constant !== null && plan.fill_constant !== undefined) {
          payload.fill_constant = plan.fill_constant;
        }
      }
      if (plan.encoding) payload.encoding = plan.encoding;
      if (plan.outlier_method) {
        payload.outlier_method = plan.outlier_method;
        payload.outlier_columns = (plan.outlier_method !== "none") ? (plan.outlier_columns || []) : [];
      }
      if (plan.oversampling) payload.oversampling = plan.oversampling;

      if (Object.keys(payload).length) {
        await datasetService.stagePreprocessing(dsId, payload);
      }
      await datasetService.commitPreprocessing(dsId);

      setSuccess("Toutes les modifications ont été appliquées.");
      await refreshInfo(); // re-charger 'cleaned'
      setTimeout(() => setSuccess(""), 3000);
    } catch (e) {
      const msg = e?.response?.data?.message || e?.response?.data?.error || e.message;
      setError(`Erreur lors de l'application des modifications : ${msg}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Prétraitement des Données</h1>
          <p className="text-gray-400 mt-1">Appliquez des transformations à votre dataset</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => (onBack ? onBack() : navigate(-1))}
            className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg"
          >
            Retour
          </button>
          <button
              onClick={() => {
                const minimal = {
                  dataset_id: dsId,
                  name: datasetMeta?.name || `Dataset #${dsId}`,
                  source: "cleaned", // ou selectedSource si tu veux refléter l’onglet courant
                };
                // persistance douce pour F5 / refresh
                localStorage.setItem('selectedDataset', JSON.stringify(minimal));
                onNext?.(minimal);
              }}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg"
          >
            Passer aux Modèles
          </button>
        </div>
      </div>

      {/* Bandeau dataset */}
      <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
        <div className="flex flex-wrap items-center gap-4">
          <div className="text-white font-medium">
            {datasetMeta?.name || `Dataset #${dsId}`}
          </div>
          <div className="h-4 w-px bg-gray-700" />
          <div className="text-gray-400 text-sm">
            {datasetMeta?.n_rows?.toLocaleString?.() ?? "—"} lignes •{" "}
            {datasetMeta?.n_columns ?? "—"} colonnes
          </div>
        </div>
      </div>

      {/* Alerts */}
      {error && (
        <div className="p-3 bg-red-900/30 border border-red-700 text-red-300 rounded-lg flex items-center">
          <FaTimes className="mr-2" />
          {error}
        </div>
      )}
      {success && (
        <div className="p-3 bg-green-900/30 border border-green-700 text-green-300 rounded-lg flex items-center">
          <FaCheck className="mr-2" />
          {success}
        </div>
      )}

      {/* Layout principal : cartes à gauche, résumé sticky à droite */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 space-y-6">
          {/* Suppression */}
          <SectionCard
            title="Suppression de colonnes"
            icon={FaTrash}
            tag={
              appliedSteps.includes("remove_columns") && (
                <span className="text-green-400 text-sm flex items-center">
                  <FaCheck className="mr-1" /> Préparé
                </span>
              )
            }
          >
            <div className="space-y-3">
              <label className="text-sm text-gray-300">
                Colonnes à supprimer <span className="text-gray-500">(Ctrl/Cmd + clic pour multi-sélection)</span>
              </label>
              <select
                multiple
                size={8}
                className="w-full p-3 bg-gray-800 border border-gray-700 rounded-lg text-gray-100 focus:outline-none focus:ring-2 focus:ring-red-500/40"
                value={plan.remove_columns}
                onChange={(e) => {
                  const sel = Array.from(e.target.selectedOptions).map(o => o.value);
                  setPlan(p => ({ ...p, remove_columns: sel }));
                }}
              >
                {columns.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
              <button
                onClick={() => stage("remove_columns", { remove_columns: plan.remove_columns })}
                disabled={loading || !plan.remove_columns?.length}
                className="w-full bg-red-600 hover:bg-red-700 disabled:bg-gray-700 text-white font-medium py-2 rounded-lg"
              >
                Appliquer la suppression
              </button>
            </div>
          </SectionCard>

          {/* Conversion numérique */}
            <SectionCard
              title="Conversion numérique"
              icon={FaExchangeAlt}
              tag={
                plan.convert_numeric?.length
                  ? <span className="text-emerald-400 text-sm">{plan.convert_numeric.length} colonne(s)</span>
                  : <span className="text-gray-400 text-sm">Aucune sélection</span>
              }
            >
              <div className="space-y-3">
                <label className="text-sm text-gray-300">Colonnes à convertir en numérique</label>
                <select
                  multiple
                  size={8}
                  className="w-full p-3 bg-gray-800 border border-gray-700 rounded text-gray-100"
                  value={convertCols}
                  onChange={(e) => {
                    const sel = Array.from(e.target.selectedOptions).map(o => o.value);
                    setConvertCols(sel);
                    setPlan(p => ({ ...p, convert_numeric: sel })); // on garde dans le plan pour le résumé
                  }}
                >
                  {columns.map(c => (
                    <option key={c} value={c}>
                      {c}
                      {/* si tu as le dtype (ex: via info.columns_overview), tu peux l'ajouter ici */}
                    </option>
                  ))}
                </select>

                <p className="text-xs text-gray-400">
                  Astuce : les valeurs “ 12.5 ” (espaces) seront converties avec <em>coerce</em> côté back ; pensez à traiter les valeurs nulles ensuite.
                </p>

                <button
                  onClick={() => stage("convert_numeric", { convert_numeric_columns: convertCols })}
                  disabled={loading || convertCols.length === 0}
                  className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 text-white py-2 rounded"
                >
                  Appliquer la conversion
                </button>
              </div>
            </SectionCard>

          {/* Valeurs nulles */}
          <SectionCard
            title="Gestion des valeurs nulles"
            icon={FaExclamationTriangle}
            tag={
              appliedSteps.includes("handle_nulls") && (
                <span className="text-green-400 text-sm flex items-center">
                  <FaCheck className="mr-1" /> Préparé
                </span>
              )
            }
          >
            <div className="space-y-3">
              <select
                className="w-full p-3 bg-gray-800 border border-gray-700 rounded-lg text-gray-100 focus:outline-none focus:ring-2 focus:ring-yellow-500/40"
                value={plan.handle_nulls}
                onChange={(e) => setPlan(p => ({ ...p, handle_nulls: e.target.value }))}
              >
                <option value="">-- Sélectionner une méthode --</option>
                <option value="mean">Moyenne</option>
                <option value="median">Médiane</option>
                <option value="mode">Mode</option>
                <option value="drop_rows">Supprimer les lignes</option>
                <option value="none">Aucun traitement</option>
                <option value="constant">Remplir par une constante</option>
              </select>
              {plan.handle_nulls === "constant" && (
                <input
                  type="number"
                  step="any"
                  className="w-full p-3 bg-gray-800 border border-gray-700 rounded text-gray-100"
                  placeholder="Valeur constante (ex: 0)"
                  value={plan.fill_constant ?? ""}
                  onChange={(e) =>
                    setPlan(p => ({ ...p, fill_constant: e.target.value === "" ? null : Number(e.target.value) }))
                  }
                />
                )}
              <button
                onClick={() => stage("handle_nulls", {
                  handle_nulls: plan.handle_nulls,
                  ...(plan.handle_nulls === "constant" ? { fill_constant: plan.fill_constant } : {})
                })}
                disabled={
                  loading ||
                  !plan.handle_nulls ||
                  (plan.handle_nulls === "constant" && (plan.fill_constant === null || plan.fill_constant === undefined || Number.isNaN(plan.fill_constant)))
                }
                className="w-full bg-yellow-600 hover:bg-yellow-700 disabled:bg-gray-700 text-white py-2 rounded"
              >
                Appliquer le traitement
              </button>
            </div>
          </SectionCard>

          {/* Encodage */}
          <SectionCard
            title="Encodage"
            icon={FaCode}
            tag={
              appliedSteps.includes("encoding") && (
                <span className="text-green-400 text-sm flex items-center">
                  <FaCheck className="mr-1" /> Préparé
                </span>
              )
            }
          >
            <div className="space-y-3">
              <select
                className="w-full p-3 bg-gray-800 border border-gray-700 rounded-lg text-gray-100 focus:outline-none focus:ring-2 focus:ring-purple-500/40"
                value={plan.encoding}
                onChange={(e) => setPlan(p => ({ ...p, encoding: e.target.value }))}
              >
                <option value="">-- Sélectionner un encodage --</option>
                <option value="label">Label Encoding</option>
                <option value="onehot">One-Hot Encoding</option>
                <option value="none">Aucun encodage</option>
              </select>
              <button
                onClick={() => stage("encoding", { encoding: plan.encoding })}
                disabled={loading || !plan.encoding}
                className="w-full bg-purple-600 hover:bg-purple-700 disabled:bg-gray-700 text-white font-medium py-2 rounded-lg"
              >
                Appliquer l'encodage
              </button>
            </div>
          </SectionCard>

          {/* Outliers */}
          <SectionCard
            title="Détection des outliers"
            icon={FaFilter}
            tag={
              appliedSteps.includes("outlier_method") && (
                <span className="text-green-400 text-sm flex items-center">
                  <FaCheck className="mr-1" /> Préparé
                </span>
              )
            }
          >
            <div className="space-y-3">
              <select
                className="w-full p-3 bg-gray-800 border border-gray-700 rounded-lg text-gray-100 focus:outline-none focus:ring-2 focus:ring-orange-500/40"
                value={plan.outlier_method}
                onChange={(e) =>
                  setPlan(p => ({
                    ...p,
                    outlier_method: e.target.value,
                    outlier_columns: e.target.value === "none" ? [] : p.outlier_columns,
                  }))
                }
              >
                <option value="">-- Sélectionner une méthode --</option>
                <option value="zscore">Z-Score</option>
                <option value="iqr">IQR</option>
                <option value="minmax">Min-Max</option>
                <option value="none">Aucune détection</option>
              </select>

              {plan.outlier_method && plan.outlier_method !== "none" && (
                <>
                  <label className="text-sm text-gray-300">Colonnes à analyser (numériques)</label>
                  <select
                    multiple
                    size={8}
                    className="w-full p-3 bg-gray-800 border border-gray-700 rounded-lg text-gray-100 focus:outline-none"
                    value={plan.outlier_columns}
                    onChange={(e) => {
                      const sel = Array.from(e.target.selectedOptions).map(o => o.value);
                      setPlan(p => ({ ...p, outlier_columns: sel }));
                    }}
                  >
                    {(numericColumns.length ? numericColumns : columns).map(c => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </>
              )}

              <button
                onClick={() =>
                  stage("outlier_method", {
                    outlier_method: plan.outlier_method,
                    outlier_columns:
                      plan.outlier_method && plan.outlier_method !== "none"
                        ? plan.outlier_columns
                        : [],
                  })
                }
                disabled={
                  loading ||
                  !plan.outlier_method ||
                  (plan.outlier_method !== "none" && plan.outlier_columns.length === 0)
                }
                className="w-full bg-orange-600 hover:bg-orange-700 disabled:bg-gray-700 text-white font-medium py-2 rounded-lg"
              >
                Appliquer la détection
              </button>
            </div>
          </SectionCard>

          {/* Équilibrage */}
          <SectionCard
            title="Équilibrage des classes"
            icon={FaPlus}
            tag={
              appliedSteps.includes("oversampling") && (
                <span className="text-green-400 text-sm flex items-center">
                  <FaCheck className="mr-1" /> Préparé
                </span>
              )
            }
          >
            <div className="space-y-3">
              <select
                className="w-full p-3 bg-gray-800 border border-gray-700 rounded-lg text-gray-100 focus:outline-none focus:ring-2 focus:ring-emerald-500/40"
                value={plan.oversampling}
                onChange={(e) => setPlan(p => ({ ...p, oversampling: e.target.value }))}
              >
                <option value="">-- Sélectionner une méthode --</option>
                <option value="random">Random Oversampling</option>
                <option value="smote">SMOTE</option>
                <option value="adasyn">ADASYN</option>
                <option value="none">Aucun équilibrage</option>
              </select>
              <button
                onClick={() => stage("oversampling", { oversampling: plan.oversampling })}
                disabled={loading || !plan.oversampling}
                className="w-full bg-emerald-600 hover:bg-emerald-500 disabled:bg-gray-700 text-white font-medium py-2 rounded-lg"
              >
                Appliquer l'équilibrage
              </button>
            </div>
          </SectionCard>
        </div>

        {/* Résumé sticky */}
        <div className="xl:col-span-1">
          <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5 xl:sticky xl:top-4">
            <h3 className="text-white font-semibold mb-2">Résumé des étapes</h3>
            {summary.length === 0 ? (
              <p className="text-gray-400 text-sm">Aucune étape préparée pour le moment.</p>
            ) : (
              <div className="space-y-3">
                {summary.map(({ k, v }) => (
                  <div key={k} className="bg-gray-800/40 rounded-lg p-3">
                    <div className="text-gray-300 text-sm mb-1">{k}</div>
                    <div className="flex flex-wrap">
                      {v.map((x, i) => <Chip key={`${k}-${i}`}>{x}</Chip>)}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Barre d’actions collante */}
      <div className="sticky bottom-4">
        <div className="bg-gray-900/80 backdrop-blur border border-gray-800 rounded-xl p-4 flex flex-wrap gap-3 justify-end">
          <button
            onClick={commitAll}
            disabled={loading || isPlanEmpty(plan)} 
            className="flex items-center bg-indigo-600 hover:bg-indigo-500 disabled:bg-gray-700 text-white px-5 py-2 rounded-lg"
          >
            <FaCheck className="mr-2" />
            Appliquer toutes les modifications
          </button>
          <button
            onClick={downloadCleaned}
            disabled={loading}
            className="flex items-center bg-emerald-600 hover:bg-emerald-500 disabled:bg-gray-700 text-white px-5 py-2 rounded-lg"
          >
            <FaDownload className="mr-2" />
            Télécharger les données nettoyées
          </button>
        </div>
      </div>
    </div>
  );
};

export default PretraitementPage;
