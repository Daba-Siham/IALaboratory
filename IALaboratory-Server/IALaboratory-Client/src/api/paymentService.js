import api from "./http";

export const createCheckout = async (request_id, amount, currency = "EUR") => {
  const { data } = await api.post("/payments/checkout", { request_id, amount, currency });
  return data; // { checkout_url, client_secret, provider_payment_id, ... }
};

export const getPaymentStatus = async (payment_id) => {
  const { data } = await api.get(`/payments/${payment_id}`);
  return data; // { status, status_detail, ... }
};

export const getInvoice = async (invoice_id) => {
  const { data } = await api.get(`/invoices/${invoice_id}`);
  return data;
};

export const upsertBillingProfile = async (payload) => {
  // payload = { company_name, full_name, address, country, city, zip, vat_number }
  const { data } = await api.post("/billing/profiles", payload);
  return data;
};
