// src/api/requestModelService.js
import api from './http';

async function tryGet(url) {
  try {
    const { data } = await api.get(url);
    return { ok: true, data };
  } catch (e) {
    return { ok: false, error: e };
  }
}

export const requestModelService = {
  async getAvailableModels() {
    const { data } = await api.get('/requests/models');
    return data || [];
  },


async getHyperparameters(modelId, datasetId = null) {
    let url = `/requests/available-models/${modelId}/hyperparameters`;
    if (datasetId) {
      url += `?dataset_id=${datasetId}`;
    }
    const { data } = await api.get(url);
    return data;
  },

async detectTaskType(datasetId) {
    const { data } = await api.get(`/requests/dataset/${datasetId}/task-type`);
    return data;
  }
};