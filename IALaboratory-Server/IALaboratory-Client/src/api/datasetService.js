import api from "./http";

function clean(obj) {
  const out = {};
  for (const [k, v] of Object.entries(obj || {})) {
    if (v === undefined || v === null) continue;
    if (typeof v === "string" && v.trim() === "") continue;
    if (Array.isArray(v) && v.length === 0) continue;
    if (typeof v === "boolean") { if (v) out[k] = v; continue; }
    out[k] = v;
  }
  return out;
}

export const datasetService = {
  listMine: async () => {
    const { data } = await api.get("/datasets/mine");
    return data.items || [];
  },

  uploadDataset: async (formData) => {
    const { data } = await api.post("/datasets/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  getInfo: async (datasetId, source = "raw", opts = {}) => {
    const params = { source, ...(opts.fresh ? { fresh: 1 } : {}) };
    const { data } = await api.get(`/datasets/${datasetId}/info`, { params });
    return data;
  },

  preview: async (datasetId, rows = 20, source = "raw") => {
    const { data } = await api.get(`/datasets/${datasetId}/preview`, { params: { rows, source } });
    return data;
  },

  setTarget: async (datasetId, target_col) => {
    const { data } = await api.post(`/datasets/${datasetId}/target`, { target_col });
    return data;
  },
  stagePreprocessing(datasetId, plan) {
    return api.post(`/datasets/${datasetId}/preprocess/stage`, clean(plan)).then(r => r.data);
  },
  commitPreprocessing(datasetId) {
    return api.post(`/datasets/${datasetId}/preprocess/commit`).then(r => r.data);
  },
  downloadCleanedDataset(datasetId) {
    return api.get(`/datasets/${datasetId}/download-cleaned`, { responseType: "blob" }).then(r => r.data);
  },
  async deleteDataset(datasetId) {
    const res = await api.delete(`/datasets/${datasetId}`);
    return res.data;
  }
  
};
