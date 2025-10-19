import { datasetService } from "../../api/datasetService";
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

// petite ligne (label, valeur)
const StatLine = ({ label, value }) => (
  <div className="flex justify-between py-1 text-sm">
    <span className="text-gray-400">{label}</span>
    <span className="text-gray-200">{value}</span>
  </div>
);

const DonneesPage = ({ setCurrentPage, onOpenPretraitement, onGoModels }) => {
  const [datasets, setDatasets] = useState([]);
  const [selected, setSelected] = useState(null);

  const [info, setInfo] = useState(null);
  const [preview, setPreview] = useState({ columns: [], rows: [] });

  const [availableColumns, setAvailableColumns] = useState([]);
  const [target, setTarget] = useState("");

  const [loading, setLoading] = useState(true);
  const [savingTarget, setSavingTarget] = useState(false);
  const [error, setError] = useState("");
  const [viewSource, setViewSource] = useState("raw");
  const [confirmDelete, setConfirmDelete] = useState(false);


  // Utilitaire pour récupérer la liste de noms de colonne selon le format reçu
  const getColumnNames = (columns_overview) => {
    if (!columns_overview) return [];
    if (Array.isArray(columns_overview)) {
      // [{name, dtype, ...}, ...]
      return columns_overview.map((c) => c?.name).filter(Boolean);
    }
    if (typeof columns_overview === "object") {
      // { col: "dtype", ... }
      return Object.keys(columns_overview);
    }
    return [];
  };

  // Charge mes datasets au montage
  useEffect(() => {
    const run = async () => {
      setLoading(true);
      setError("");

      // 1) Vérifie la présence du token avant tout appel
      const token =
        localStorage.getItem("token") ||
        localStorage.getItem("access_token") ||
        sessionStorage.getItem("token");

      if (!token) {
        setLoading(false);
        setDatasets([]);
        setSelected(null);
        setInfo(null);
        setPreview({ columns: [], rows: [] });
        setTarget("");
        setError("Vous n’êtes pas connecté. Merci de vous authentifier.");
        // Si tu veux forcer une redirection :
        // navigate("/login");  // selon ton routeur
        return;
      }

      try {
        const items = await datasetService.listMine();
        setDatasets(items);
        if (items.length) {
          await selectDataset(items[0]);
        } else {
          setSelected(null);
          setInfo(null);
          setPreview({ columns: [], rows: [] });
          setTarget("");
        }
      } catch (e) {
        // 2) Gestion fine du 401
        const status = e?.response?.status;
        if (status === 401) {
          setError("Session expirée ou non authentifié(e). Connectez-vous.");
          // Optionnel : navigate("/login");
        } else {
          setError("Erreur lors du chargement des datasets");
        }
      } finally {
        setLoading(false);
      }
    };

    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);


  // Sélection d’un dataset → charge info + preview
  const selectDataset = async (ds) => {
    setSelected(ds);
    setViewSource("raw");
    setInfo(null);
    setPreview({ columns: [], rows: [] });
    setTarget(ds?.target_col || "");
    setError("");

    try {
      const raw = await datasetService.getInfo(ds.dataset_id, "raw");
      // le back renvoie directement un objet info (pas {info: {...}})
      setInfo(raw);
      setAvailableColumns(getColumnNames(raw.columns_overview));

      const pv = await datasetService.preview(ds.dataset_id, 20, "raw");
      setPreview(pv);
    } catch (e) {
      console.error(e);
      setError("Impossible de charger les informations du dataset");
    }
  };

  // Upload fichier
  const onUpload = async (ev) => {
    const file = ev.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("name", file.name);
    setError("");
    setLoading(true);
    try {
      const res = await datasetService.uploadDataset(fd);
      if (res?.dataset_id) {
        const items = await datasetService.listMine();
        setDatasets(items);
        const created =
          items.find((d) => d.dataset_id === res.dataset_id) || items[0];
        if (created) await selectDataset(created);
      }
    } catch {
      setError("Échec de l’upload du fichier");
    } finally {
      setLoading(false);
      ev.target.value = "";
    }
  };

  // Enregistrer colonne cible
  const saveTarget = async () => {
    if (!selected || !target) return;
    setSavingTarget(true);
    setError("");
    try {
      await datasetService.setTarget(selected.dataset_id, target);
      setSelected((s) => ({ ...s, target_col: target }));
    } catch {
      setError("Impossible d’enregistrer la colonne cible");
    } finally {
      setSavingTarget(false);
    }
  };

  const goModels = () => {
    if (!selected) {
      setError("Veuillez sélectionner un dataset");
      return;
    }
    if (!target) {
      setError("Veuillez choisir une colonne cible");
      return;
    }

    const minimal = {
      dataset_id: selected.dataset_id,
      name: selected.name,
      source: viewSource, // "raw" | "cleaned"
    };
    localStorage.setItem("selectedDataset", JSON.stringify(minimal));
    onGoModels?.(minimal);
  };


  // Colonnes détectées (sert aussi de fallback si info manquante)
  const allColumns = info?.columns_overview
    ? getColumnNames(info.columns_overview)
    : preview.columns || [];

  // Tri des valeurs manquantes (top 5)
  const topMissing =
    info?.missing_values
      ? Object.entries(info.missing_values)
          .sort((a, b) => b[1] - a[1])
          .slice(0, 5)
      : [];


  const goPretraitement = () => {
    if (!selected) {
      setError("Veuillez sélectionner un dataset");
      return;
    }
    onOpenPretraitement?.(selected, viewSource);
    setCurrentPage?.("pretrainement");
  };

  const loadSource = async (source) => {
    if (!selected) return;
    setViewSource(source);
    setError("");
    try {
      const inf = await datasetService.getInfo(selected.dataset_id, source);
      setInfo(inf);
      setAvailableColumns(getColumnNames(inf.columns_overview));
      const pv = await datasetService.preview(selected.dataset_id, 20, source);
      setPreview(pv);
    } catch (e) {
      console.error(e);
      if (source === "cleaned") {
        setError("Aucun fichier nettoyé disponible pour ce dataset.");
        // reviens au RAW si échec
        setViewSource("raw");
        const inf = await datasetService.getInfo(selected.dataset_id, "raw");
        setInfo(inf);
        setAvailableColumns(getColumnNames(inf.columns_overview));
        const pv = await datasetService.preview(selected.dataset_id, 20, "raw");
        setPreview(pv);
      } else {
        setError("Impossible de charger les informations du dataset");
      }
    }
  };
  



  return (
    <div className="space-y-6 overflow-x-hidden">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Gestion des Données</h1>
          <p className="text-gray-400 mt-1">
            Sélectionnez ou importez un jeu de données
          </p>
        </div>
        <label className="inline-flex items-center gap-3 bg-indigo-600 hover:bg-indigo-500 px-4 py-2 rounded-lg cursor-pointer">
          <span className="text-white text-sm">Importer un fichier</span>
          <input type="file" accept=".csv" className="hidden" onChange={onUpload} />
        </label>
      </div>

      {error && (
        <div className="bg-red-900/30 border border-red-700 text-red-300 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {/* Ligne 1 : sélection + stats */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Carte gauche : sélection & infos de base */}
        <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5 overflow-x-hidden">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <span className="text-indigo-400">📦</span> Gestion des Données
          </h2>

          <div className="mt-4">
            <label className="text-sm text-gray-400">Mes datasets</label>
            <select
              className="mt-1 w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-gray-200"
              value={selected?.dataset_id || ""}
              onChange={(e) => {
                const ds = datasets.find(
                  (d) => d.dataset_id === Number(e.target.value)
                );
                if (ds) selectDataset(ds);
              }}
            >
              {!datasets.length && <option value="">— Aucun —</option>}
              {datasets.map((d) => (
                <option key={d.dataset_id} value={d.dataset_id}>
                  {d.name} • {d.created_at?.slice(0, 10)} {d.cleaned_available ? "• ✅ nettoyé" : ""}
                </option>
              ))}
            </select>
          </div>

          <div className="mt-6 rounded-lg border border-gray-800 bg-gray-800/40 p-6 flex flex-col items-center justify-center">
            {loading ? (
              <p className="text-gray-400">Chargement…</p>
            ) : selected ? (
              <>
                <div className="w-14 h-14 rounded-full bg-emerald-600/20 flex items-center justify-center mb-3">
                  <span className="text-emerald-400 text-2xl">✓</span>
                </div>
                <p className="text-emerald-300 font-medium">Fichier sélectionné</p>
                <p className="text-gray-400 text-sm mt-1">{selected.name}</p>
              </>
            ) : (
              <p className="text-gray-400">Aucun dataset sélectionné</p>
            )}
          </div>

          {selected && (
            <div className="mt-4 flex items-center gap-2">
              <div className="inline-flex rounded-lg overflow-hidden border border-gray-700">
                <button
                  className={`px-3 py-1 text-sm ${viewSource === "raw" ? "bg-indigo-600 text-white" : "bg-gray-800 text-gray-300"}`}
                  onClick={() => loadSource("raw")}
                >
                  Brut
                </button>
                <button
                  className={`px-3 py-1 text-sm ${viewSource === "cleaned" ? "bg-indigo-600 text-white" : "bg-gray-800 text-gray-300"}`}
                  onClick={() => loadSource("cleaned")}
                  disabled={!selected.cleaned_available}
                  title={selected.cleaned_available ? "" : "Nettoyé indisponible"}
                >
                  Nettoyé
                </button>
              </div>

              {selected.cleaned_available && (
                <button
                  className="ml-2 px-3 py-1.5 text-sm rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white"
                  onClick={async () => {
                    try {
                      const blob = await datasetService.downloadCleaned(selected.dataset_id);
                      const url = window.URL.createObjectURL(blob);
                      const a = document.createElement("a");
                      a.href = url;
                      a.download = selected.cleaned_name || `${selected.name.replace(/\.[^.]+$/, "")}_cleaned.csv`;
                      document.body.appendChild(a);
                      a.click();
                      a.remove();
                      window.URL.revokeObjectURL(url);
                    } catch (e) {
                      console.error(e);
                      setError("Erreur lors du téléchargement du fichier nettoyé.");
                    }
                  }}
                >
                  Télécharger Nettoyé
                </button>
              )}
            </div>
          )}


          {/* Infos de base du fichier (pas d'IDs) */}
          {info && (
            <div className="mt-6">
              <h3 className="text-white font-medium mb-2">Informations sur le fichier</h3>
              <div className="rounded-lg border border-gray-800 bg-gray-800/40 p-4">
                <StatLine label="Lignes" value={info.n_rows} />
                <StatLine label="Colonnes" value={info.n_columns} />
                {"memory_usage_mb" in info && (
                  <StatLine label="Mémoire (MB)" value={info.memory_usage_mb} />
                )}
                {"duplicated_rows" in info && (
                  <StatLine label="Lignes dupliquées" value={info.duplicated_rows} />
                )}
                {"created_at" in info && info.created_at && (
                  <StatLine
                    label="Analysé le"
                    value={new Date(info.created_at).toLocaleString()}
                  />
                  )}
                  {"updated_at" in info && info.updated_at && (
                    <StatLine
                      label="Mis à jour le"
                      value={new Date(info.updated_at).toLocaleString()}
                    />
                  )}
                  {info?.columns_overview && (
                    <div className="mt-6">
                      <h3 className="text-white font-medium mb-2">Aperçu des colonnes</h3>
                      <div className="rounded-lg border border-gray-800 bg-gray-800/40 p-4 text-sm overflow-auto max-h-64">
                        {Array.isArray(info.columns_overview) ? (
                          <table className="w-full table-auto text-xs">
                            <thead>
                              <tr className="text-gray-300">
                                <th className="px-2 py-1 text-left">Nom</th>
                                <th className="px-2 py-1 text-left">Type</th>
                              </tr>
                            </thead>
                            <tbody>
                              {info.columns_overview.map((c, i) => (
                                <tr key={i} className="border-t border-gray-700">
                                  <td className="px-2 py-1">{c.name}</td>
                                  <td className="px-2 py-1">{c.dtype}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        ) : (
                          <ul className="space-y-1">
                            {Object.entries(info.columns_overview).map(([col, dtype]) => (
                              <li key={col} className="flex justify-between">
                                <span>{col}</span>
                                <span className="text-gray-400">{dtype}</span>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    </div>
)}


              </div>
            </div>
          )}

          <div className="mt-6 flex gap-3">
            <button
              onClick={goModels}
              className="bg-indigo-600 hover:bg-indigo-500 px-4 py-2 rounded-lg text-white"
              disabled={!selected}
            >
              Valider & Passer aux Modèles
            </button>
            <button
              onClick={() => setConfirmDelete(true)}
              className="bg-red-600 hover:bg-red-500 px-4 py-2 rounded-lg text-white"
              disabled={!selected}
            >
              Supprimer
            </button>

            <button
              onClick={goPretraitement}
              className="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded-lg text-white"
              disabled={!selected}
            >
              Prétraitement
            </button>
          </div>
        </div>

        {/* Carte droite : stats + cible (sans IDs) */}
        <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5 max-h-[620px] overflow-auto">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <span className="text-purple-400">📈</span> Statistiques du Jeu de Données
          </h2>

          {/* Colonne cible */}
          <div className="mt-5">
            <label className="text-sm text-gray-400">Colonne cible</label>
            <div className="flex gap-3 mt-1">
              <select
                className="flex-1 w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-gray-200"
                value={target}
                onChange={(e) => setTarget(e.target.value)}
              >
                <option value="">Choisir une colonne…</option>
                {availableColumns.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <button
                onClick={saveTarget}
                disabled={!selected || !target || savingTarget}
                className="px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white disabled:opacity-50"
              >
                {savingTarget ? "Enregistrement…" : "Enregistrer"}
              </button>
            </div>
            {selected?.target_col && (
              <p className="text-xs text-gray-400 mt-2">
                Actuelle : <span className="text-gray-200">{selected.target_col}</span>
              </p>
            )}
          </div>

          {/* Valeurs manquantes */}
          {info?.missing_values && (
            <div className="mt-6">
              <h3 className="text-white font-medium mb-2">Valeurs manquantes (top 5)</h3>
              <div className="rounded-lg border border-gray-800 bg-gray-800/40 p-4 text-sm">
                {topMissing.map(([col, n]) => (
                  <StatLine key={col} label={col} value={n} />
                ))}
                {!Object.values(info.missing_values).some((v) => v > 0) && (
                  <p className="text-gray-400">Aucune valeur manquante.</p>
                )}
              </div>
            </div>
          )}

          {/* Stats numériques */}
          {info?.numeric_stats && Object.keys(info.numeric_stats).length > 0 ? (
            <div className="mt-6">
              <h3 className="text-white font-medium mb-2">Statistiques numériques</h3>
              <div className="space-y-3">
                {Object.entries(info.numeric_stats).map(([col, stats]) => (
                  <div
                    key={col}
                    className="rounded-lg border border-gray-800 bg-gray-800/40 p-4"
                  >
                    <div className="text-gray-200 font-medium mb-2">{col}</div>
                    <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2 text-xs text-gray-300">
                      {Object.entries(stats).map(([k, v]) => (
                        <div key={k} className="bg-gray-900/40 rounded px-2 py-1">
                          <div className="text-gray-400">{k}</div>
                          <div className="text-gray-200">
                            {typeof v === "number" ? Number(v).toLocaleString() : v}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-gray-400 mt-2">Aucune statistique numérique disponible.</p>
          )}

          {/* Variables catégorielles */}
          {info?.categorical_distribution && Object.keys(info.categorical_distribution).length > 0 ? (
              <div className="mt-6">
                <h3 className="text-white font-medium mb-2">
                  Répartition des variables catégorielles
                </h3>
                <div className="space-y-3">
                  {Object.entries(info.categorical_distribution).map(
                    ([col, dist]) => (
                      <div
                        key={col}
                        className="rounded-lg border border-gray-800 bg-gray-800/40 p-4"
                      >
                        <div className="text-gray-200 font-medium mb-2">{col}</div>
                        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 text-sm">
                          {Object.entries(dist).map(([cat, pct]) => (
                            <div
                              key={cat}
                              className="flex justify-between bg-gray-900/40 rounded px-2 py-1"
                            >
                              <span className="text-gray-300 truncate mr-2">{cat}</span>
                              <span className="text-gray-200">{Number(pct).toFixed(1)}%</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )
                  )}
                </div>
              </div>
            ) : (
              <p className="text-gray-400 mt-2">Aucune variable catégorielle pertinente (≤ 20 modalités) détectée.</p>
            )}
        </div>
      </div>
{/* Ligne 2 : aperçu du dataset avec scroll local */}
<div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
  <h2 className="text-lg font-semibold text-white flex items-center gap-2">
    <span className="text-teal-400">👀</span> Aperçu du Jeu de Données
  </h2>
  {!preview?.rows?.length ? (
    <p className="text-gray-400 mt-3">Les premières lignes apparaîtront ici.</p>
  ) : (
    <div className="mt-4 rounded-lg border border-gray-800 bg-gray-900/40 overflow-hidden">
      {/* Conteneur principal avec hauteur calculée */}
      <div 
        className="overflow-y-auto" // Uniquement défilement vertical ici
        style={{ 
          maxHeight: 'calc(100vh - 250px)', // Ajustez selon votre navbar
          scrollbarWidth: 'thin',
          scrollbarColor: '#4B5563 #1F2937'
        }}
      >
        {/* Conteneur pour le défilement horizontal */}
        <div className="overflow-x-auto">
          {/* Tableau avec largeur naturelle */}
          <table className="w-max table-auto text-sm whitespace-nowrap">
            <thead className="sticky top-0 bg-gray-900 z-10">
              <tr>
                {preview.columns.map((col) => (
                  <th
                    key={col}
                    className="text-left px-3 py-2 border-b border-gray-800 text-gray-300 min-w-[120px]"
                  >
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {preview.rows.map((r, i) => (
                <tr key={i} className={i % 2 === 0 ? "bg-gray-900/20" : "bg-gray-900/5"}>
                  {preview.columns.map((col) => (
                    <td
                      key={col}
                      className="px-3 py-2 border-b border-gray-800 text-gray-200 align-top min-w-[120px] max-w-[240px] truncate"
                      title={String(r[col] ?? "")}
                    >
                      {String(r[col] ?? "")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )}
  {confirmDelete && (
  <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
    <div className="bg-gray-800 rounded-xl p-6 w-full max-w-md border border-gray-700">
      <h2 className="text-lg font-semibold text-white">Confirmation</h2>
      <p className="text-gray-300 mt-2">
        Voulez-vous vraiment supprimer le dataset <b>{selected?.name}</b> ?
      </p>

      <div className="mt-6 flex justify-end gap-3">
        <button
          className="px-4 py-2 rounded-lg bg-gray-600 hover:bg-gray-500 text-white"
          onClick={() => setConfirmDelete(false)}
        >
          Annuler
        </button>
        <button
          className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-500 text-white"
          onClick={async () => {
            try {
              await datasetService.deleteDataset(selected.dataset_id);
              const items = await datasetService.listMine();
              setDatasets(items);
              if (items.length) {
                await selectDataset(items[0]);
              } else {
                setSelected(null);
                setInfo(null);
                setPreview({ columns: [], rows: [] });
                setTarget("");
              }
            } catch (e) {
              console.error(e);
              setError("Impossible de supprimer le dataset");
            } finally {
              setConfirmDelete(false);
            }
          }}
        >
          Supprimer
        </button>
      </div>
    </div>
  </div>
)}

</div>
    </div>
  );
};

export default DonneesPage;
