// src/components/admin/AdminRequestsPage.jsx
import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import {
  FaEye,
  FaCheck,
  FaTimes,
  FaDollarSign,
  FaSearch,
  FaTimesCircle,
  FaSync,
} from "react-icons/fa";
import { trainingService } from "../../api/trainingService";
import { adminService } from "../../api/adminService";

const AdminRequestsPage = () => {
  const [requests, setRequests] = useState([]);
  const [filteredRequests, setFilteredRequests] = useState([]);
  const [loading, setLoading] = useState(true);

  const [filter, setFilter] = useState("all");
  const [searchTerm, setSearchTerm] = useState("");
  const [dateFilter, setDateFilter] = useState(""); // YYYY-MM-DD
  const [message, setMessage] = useState(null);
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [paymentData, setPaymentData] = useState({
    requestId: null,
    amount: 0,
    currency: "MAD",
  });

  useEffect(() => {
    fetchRequests();
  }, []);

  useEffect(() => {
    applyFilters();
  }, [requests, filter, searchTerm, dateFilter]);

  const fetchRequests = async () => {
    try {
      setLoading(true);
      const data = await trainingService.listTrainingRequests();
      setRequests(data);
      setFilteredRequests(data);
    } catch (err) {
      console.error("Erreur fetch demandes:", err);
      setMessage({ type: "error", text: "Impossible de charger les demandes." });
    } finally {
      setLoading(false);
    }
  };

  const applyFilters = () => {
    let result = [...requests];

    if (filter !== "all") {
      result = result.filter((r) => r.status === filter);
    }

    if (dateFilter) {
      result = result.filter(
        (r) => r.created_at && r.created_at.startsWith(dateFilter)
      );
    }

    if (searchTerm) {
      const term = searchTerm.toLowerCase();
      result = result.filter(
        (r) =>
          `${r.user?.prenom} ${r.user?.nom}`.toLowerCase().includes(term) ||
          r.dataset?.name?.toLowerCase().includes(term) ||
          r.status?.toLowerCase().includes(term)
      );
    }

    setFilteredRequests(result);
  };

  const handleUpdateStatus = async (requestId, action) => {
    if (action === "request_payment") {
      try {
        const resp = await adminService.decideRequest(requestId, {
          action: "request_payment",
        });
        setPaymentData({
          
          requestId,
          amount: resp.amount_total || 0,
          currency: resp.currency || "MAD",
        });
        setShowPaymentModal(true);
      } catch (err) {
        console.error("Erreur pré-calcul frais:", err);
        setMessage({ type: "error", text: "Impossible de calculer le montant." });
      }
      return;
    }

    try {
      await adminService.decideRequest(requestId, { action });
      await fetchRequests();
      setMessage({
        type: "success",
        text: `Demande #${requestId} mise à jour (${action})`,
      });
    } catch (err) {
      console.error("Erreur update status:", err);
      setMessage({ type: "error", text: "Erreur lors de la mise à jour." });
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case "pending":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-yellow-900 text-yellow-100">
            En attente
          </span>
        );
      case "accepted":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-green-900 text-green-100">
            Acceptée
          </span>
        );
      case "rejected":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-red-900 text-red-100">
            Refusée
          </span>
        );
      case "payment_requested":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-blue-900 text-blue-100">
            Paiement requis
          </span>
        );
      case "completed":
      case "done":
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-purple-900 text-purple-100">
            Terminée
          </span>
        );
      default:
        return (
          <span className="px-2 py-1 text-xs rounded-full bg-gray-700 text-gray-200">
            Inconnu
          </span>
        );
    }
  };

  const resetFilters = () => {
    setFilter("all");
    setSearchTerm("");
    setDateFilter("");
  };

  const stats = requests.reduce((acc, r) => {
    acc[r.status] = (acc[r.status] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="p-8">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-3xl font-bold text-white">Gestion des demandes</h1>
        <div className="flex gap-3">
          <button
            onClick={fetchRequests}
            className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 px-4 py-2 rounded-lg text-white"
          >
            <FaSync /> Actualiser
          </button>
          <button
            onClick={resetFilters}
            className="flex items-center gap-2 bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded-lg text-white"
          >
            <FaTimesCircle /> Réinitialiser
          </button>
        </div>
      </div>

      {message && (
        <div
          className={`mb-6 p-3 rounded ${
            message.type === "success"
              ? "bg-green-900/30 border border-green-700 text-green-200"
              : "bg-red-900/30 border border-red-700 text-red-200"
          }`}
        >
          {message.text}
        </div>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-6 mb-8">
        {[
          { key: "pending", label: "En attente", color: "from-yellow-900 to-yellow-700" },
          { key: "accepted", label: "Acceptées", color: "from-green-900 to-green-700" },
          { key: "rejected", label: "Refusées", color: "from-red-900 to-red-700" },
          { key: "payment_requested", label: "Paiement requis", color: "from-blue-900 to-blue-700" }, 
        ].map((s) => (
          <div
            key={s.key}
            className={`bg-gradient-to-br ${s.color} rounded-xl p-1 hover:-translate-y-1 hover:shadow-lg transition`}
          >
            <div className="bg-dark-bg h-full rounded-lg p-6 text-center">
              <p className="text-2xl font-bold text-white">{stats[s.key] || 0}</p>
              <p className="text-gray-400 text-sm">{s.label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-4 mb-6">
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="px-3 py-2 bg-gray-800 text-white rounded-lg"
        >
          <option value="all">Tous les statuts</option>
          <option value="pending">En attente</option>
          <option value="accepted">Acceptée</option>
          <option value="rejected">Refusée</option>
          <option value="payment_requested">Paiement requis</option> 
        </select>
        <input
          type="date"
          value={dateFilter}
          onChange={(e) => setDateFilter(e.target.value)}
          className="px-3 py-2 bg-gray-800 text-white rounded-lg"
        />
        <div className="flex items-center bg-gray-800 rounded-lg flex-1 px-2">
          <FaSearch className="text-gray-400 mr-2" />
          <input
            type="text"
            placeholder="Rechercher..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full py-2 bg-gray-800 text-white outline-none"
          />
        </div>
      </div>

      {/* Table */}
      {loading ? (
        <div className="flex justify-center h-64 items-center text-white">
          Chargement...
        </div>
      ) : (
        <div className="overflow-x-auto bg-gray-900 rounded-lg shadow">
          <table className="min-w-full divide-y divide-gray-700">
            <thead className="bg-gray-800">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400">Utilisateur</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400">Dataset</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400">Statut</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400">Date</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-700">
              {filteredRequests.map((r) => (
                <tr key={r.request_id} className="hover:bg-gray-800">
                  <td className="px-6 py-4 text-sm text-white">
                    {r.user ? `${r.user.prenom} ${r.user.nom}` : "—"}
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-300">
                    {r.dataset?.name || "—"}
                  </td>
                  <td className="px-6 py-4">{getStatusBadge(r.status)}</td>
                  <td className="px-6 py-4 text-sm text-gray-300">
                    {r.created_at ? new Date(r.created_at).toLocaleDateString() : "—"}
                  </td>
                  <td className="px-6 py-4 flex space-x-2">
                    <Link
                      to={`/admin/requests/${r.request_id}`}
                      className="text-blue-400 hover:text-blue-300"
                    >
                      <FaEye />
                    </Link>
                    {r.status === "pending" && (
                      <>
                        <button
                          onClick={() => handleUpdateStatus(r.request_id, "accept")}
                          className="text-green-400 hover:text-green-300"
                        >
                          <FaCheck />
                        </button>
                        <button
                          onClick={() => handleUpdateStatus(r.request_id, "reject")}
                          className="text-red-400 hover:text-red-300"
                        >
                          <FaTimes />
                        </button>
                        <button
                          onClick={() => handleUpdateStatus(r.request_id, "request_payment")}
                          className="text-blue-400 hover:text-blue-300"
                        >
                          <FaDollarSign />
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Modal Paiement */}
      {showPaymentModal && (
        <div className="fixed inset-0 flex items-center justify-center bg-black bg-opacity-60">
          <div className="bg-gray-900 text-white p-6 rounded-lg shadow-lg w-96">
            <h2 className="text-lg font-bold mb-4">Confirmer le montant</h2>
            <p className="mb-4 text-sm text-gray-300">
              Montant total estimé pour cette demande :{" "}
              <span className="font-bold text-white">
                {paymentData.amount} {paymentData.currency}
              </span>
            </p>
            <label className="block mb-2">Modifier le montant si nécessaire</label>
            <input
              type="number"
              value={paymentData.amount}
              onChange={(e) => setPaymentData({ ...paymentData, amount: e.target.value })}
              className="w-full px-3 py-2 mb-4 bg-gray-800 rounded"
            />
            <div className="flex justify-end space-x-3">
              <button
                onClick={() => setShowPaymentModal(false)}
                className="px-4 py-2 bg-gray-600 rounded hover:bg-gray-500"
              >
                Annuler
              </button>
              <button
                onClick={async () => {
                  try {
                    await adminService.decideRequest(paymentData.requestId, {
                      action: "request_payment",
                      amount: paymentData.amount,
                      currency: paymentData.currency,
                    });
                    await fetchRequests();
                    setMessage({
                      type: "success",
                      text: `Paiement demandé: ${paymentData.amount} ${paymentData.currency}`,
                    });
                  } catch (err) {
                    console.error("Erreur demande frais:", err);
                    setMessage({
                      type: "error",
                      text: "Erreur lors de la demande de frais.",
                    });
                  }
                  setShowPaymentModal(false);
                }}
                className="px-4 py-2 bg-blue-600 rounded hover:bg-blue-500"
              >
                Confirmer
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminRequestsPage;
