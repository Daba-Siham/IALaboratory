import http from "./http";

export const invoiceService = {
  getMyInvoices: async () => {
    const res = await http.get("/payments/invoices"); // <-- adapter au backend
    return res.data;
  },
  getInvoice: async (invoiceId) => {
    const res = await http.get(`/payments/invoices/${invoiceId}`);
    return res.data;
  },
  payInvoice: async (invoiceId) => {
    const res = await http.post(`/users/payments/${invoiceId}/pay`); 
    return res.data;
  },
};
