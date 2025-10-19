import api from "./http";

export const listModels = async () => {
  const { data } = await api.get("/models");
  return data; // [{model_id, name, task_type, default_params, ...}]
};

export const getModelHyperparams = async (model_id) => {
  const { data } = await api.get(`/models/${model_id}/hyperparameters`);
  return data; // [{hyperparam_id, name, values/...}]
};
