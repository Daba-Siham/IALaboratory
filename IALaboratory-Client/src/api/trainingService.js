import api from "./http";

export const createTrainingRequest = async (payload) => {
  // payload = { dataset_id, cross_validation, cv_folds, optimization_method, n_iter_random, models: [...] }
  const { data } = await api.post("/requests", payload);
  return data; // { request_id, status, ... }
};
const listTrainingRequests = async (mine = false) => {
  const { data } = await api.get("/requests", { params: { mine } });
  return data;
};

export const getTrainingRequest = async (request_id) => {
  const { data } = await api.get(`/requests/${request_id}`);
  return data; // { request_id, models, ... }
};

export const attachRequestModel = async (request_id, model_id, use_default_hyperparams) => {
  const { data } = await api.post(`/requests/${request_id}/models`, {
    model_id, use_default_hyperparams
  });
  return data; // { request_model_id, ... }
};

export const setRequestHyperparams = async (request_model_id, hyperparams) => {
  // hyperparams = [{ hyperparam_id, selected_value }, ...]
  const { data } = await api.post(`/requests/models/${request_model_id}/hyperparameters`, {
    hyperparams
  });
  return data;
};

export const startTraining = async (request_id) => {
  const { data } = await api.post(`/training/requests/${request_id}/run`);
  return data; // { status: 'done', result_ids: [...] }
};


export const getTrainingStatus = async (request_id) => {
  // Le backend ne fournit pas de status séparé, on utilise le résultat
  return await getTrainingResult(request_id);
};

export const getTrainingResult = async (request_id) => {
  const { data } = await api.get(`/training/${request_id}/result`);
  return data; // { result_id, metrics, model_path, trained_model_path }
};

export const getTrainingResults = async (request_id) => {
  const { data } = await api.get(`/training/requests/${request_id}/results`);
  return data; // [{ request_model_id, model_id, results: [...] }]
};

export const getAnalysis = async (request_model_id) => {
  const { data } = await api.get(`/training/models/${request_model_id}/analyses`);
  return data; // requestAnalyses
};

export const downloadModel = async (result_id) => {
  const response = await api.get(`/training/download?result_id=${result_id}`, {
    responseType: 'blob'
  });
  return response.data;
};

export const downloadModelUrl = (result_id) =>
  `${import.meta.env.VITE_API_URL || "http://localhost:5000/api"}/training/download?result_id=${encodeURIComponent(result_id)}`;

export const deleteRequest = async (request_id) => {
  const { data } = await api.delete(`/requests/${request_id}`);
  return data; // { status: "ok" }
};

export const getTrainingRequestDetail = async (request_id) => {
  const resReq = await api.get(`/requests/${request_id}`);
  const req = resReq.data;

  if (!req || !req.request_id) return null;

  // enrichir chaque modèle
  for (let m of req.models) {
    try {
      const resHyp = await api.get(`/requests/models/${m.request_model_id}/hyperparameters`);
      m.hyperparameters = resHyp.data || [];
    } catch {
      m.hyperparameters = [];
    }

    try {
      const resAnalyses = await api.get(`/training/models/${m.request_model_id}/analyses`);
      m.analyses = resAnalyses.data?.analyses || resAnalyses.data || [];
    } catch {
      m.analyses = [];
    }
  }

  return req;
};



export const trainingService = {
  createTrainingRequest,
  listTrainingRequests,
  getTrainingRequest, 
  attachRequestModel,
  setRequestHyperparams,
  startTraining,
  getTrainingStatus,
  getTrainingResult,
  getTrainingResults,
  getAnalysis,
  downloadModel,
  downloadModelUrl,
  deleteRequest,
  getTrainingRequestDetail,
};