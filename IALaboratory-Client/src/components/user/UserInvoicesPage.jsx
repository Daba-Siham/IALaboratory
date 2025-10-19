// import React, { useEffect, useState } from "react"
// import axios from "axios"

// const API_BASE = "http://localhost:5000/api"

// export default function UserInvoicesPage() {
//   const [invoices, setInvoices] = useState([])
//   const token = localStorage.getItem("token")

//   useEffect(() => {
//     loadInvoices()
//   }, [])

//   const loadInvoices = async () => {
//     const res = await axios.get(`${API_BASE}/me/invoices`, {
//       headers: { Authorization: `Bearer ${token}` }
//     })
//     setInvoices(res.data)
//   }

//   const handlePay = async (invoiceId) => {
//     const res = await axios.post(`${API_BASE}/payments/checkout`,
//       { invoice_id: invoiceId },
//       { headers: { Authorization: `Bearer ${token}` } }
//     )
//     window.location.href = res.data.checkout_url // redirige vers PSP
//   }

//   return (
//     <div className="p-6">
//       <h1 className="text-xl font-bold mb-4">Mes Factures</h1>
//       <table className="w-full border">
//         <thead><tr><th>ID</th><th>Montant</th><th>Statut</th><th>Action</th></tr></thead>
//         <tbody>
//           {invoices.map(inv => (
//             <tr key={inv.invoice_id}>
//               <td>{inv.invoice_id}</td>
//               <td>{inv.amount_total} {inv.currency}</td>
//               <td>{inv.status}</td>
//               <td>
//                 {inv.status === "open" && (
//                   <button onClick={() => handlePay(inv.invoice_id)} className="bg-green-600 text-white px-3 py-1 rounded">
//                     Payer
//                   </button>
//                 )}
//               </td>
//             </tr>
//           ))}
//         </tbody>
//       </table>
//     </div>
//   )
// }


// src/components/user/UserInvoicesPage.jsx
import React, { useEffect, useState } from "react";
import { FaCreditCard, FaSync } from "react-icons/fa";

import { invoiceService } from "../../api/invoiceService";

const UserInvoicesPage = () => {
  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchInvoices = async () => {
    try {
      setLoading(true);
      const data = await invoiceService.getMyInvoices();
      setInvoices(data || []);
    } catch (e) {
      console.error(e);
      setError("Erreur lors du chargement des factures");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvoices();
  }, []);

  const handlePay = async (invoiceId) => {
    try {
      await invoiceService.payInvoice(invoiceId);
      alert("Paiement effectué !");
      fetchInvoices();
    } catch (e) {
      console.error(e);
      alert("Erreur lors du paiement");
    }
  };

  if (loading) return <p>Chargement…</p>;
  if (error) return <p className="text-red-400">{error}</p>;

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Mes Factures</h1>
      <button
        onClick={fetchInvoices}
        className="mb-4 flex items-center gap-2 bg-blue-600 px-3 py-2 rounded"
      >
        <FaSync /> Actualiser
      </button>
      <table className="w-full text-sm text-left border-collapse">
        <thead className="bg-gray-800 text-gray-300">
          <tr>
            <th className="px-4 py-2">#</th>
            <th className="px-4 py-2">Montant</th>
            <th className="px-4 py-2">Devise</th>
            <th className="px-4 py-2">Statut</th>
            <th className="px-4 py-2">Action</th>
          </tr>
        </thead>
        <tbody>
          {invoices.map((inv) => (
            <tr key={inv.invoice_id} className="border-t border-gray-700">
              <td className="px-4 py-2">{inv.invoice_id}</td>
              <td className="px-4 py-2">{inv.amount_total}</td>
              <td className="px-4 py-2">{inv.currency}</td>
              <td className="px-4 py-2">{inv.status}</td>
              <td className="px-4 py-2">
                {inv.status === "open" && (
                  <button
                    onClick={() => handlePay(inv.invoice_id)}
                    className="bg-yellow-600 px-3 py-1 rounded text-white"
                  >
                    <FaCreditCard /> Payer
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default UserInvoicesPage;
