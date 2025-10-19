import React, { useState, useEffect } from "react";
import {
  FaBell,
  FaCheck,
  FaTimes,
  FaTrash,
  FaEye,
  FaChartBar,
  FaClipboardList,
  FaCheckCircle,
  FaTimesCircle,
  FaExclamationTriangle,
  FaCreditCard,
  FaSync,
} from "react-icons/fa";
import { notificationService } from "../../api/notificationService";
import { trainingService } from "../../api/trainingService";
import NotificationDetailModal from "./NotificationDetailModal";

const NotificationsPage = ({ setCurrentPage, setSelectedForEntrainement }) => {
  const [notifications, setNotifications] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [filter, setFilter] = useState("all");
  const [requestFilter, setRequestFilter] = useState("all");
  const [searchTerm, setSearchTerm] = useState("");
  const [dateFilter, setDateFilter] = useState("all");

  const [activeTab, setActiveTab] = useState("notifications");
  const [selectedNotification, setSelectedNotification] = useState(null);
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [refreshLoading, setRefreshLoading] = useState(false);
  

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError("");
      const notificationsData = await notificationService.getMyNotifications();
      setNotifications(
        Array.isArray(notificationsData)
          ? notificationsData
          : notificationsData.items || []
      );

      const requestsData = await trainingService.listTrainingRequests(true);
      setRequests(
        Array.isArray(requestsData)
          ? requestsData
          : requestsData.items || []
      );
    } catch (err) {
      console.error(err);
      setError("Erreur lors du chargement des données");
    } finally {
      setLoading(false);
      setRefreshLoading(false);
    }
  };
  const handleRefresh = () => {
    setRefreshLoading(true);
    fetchData();
  };

  const markAsRead = async (id) => {
    try {
      await notificationService.markNotificationAsRead(id);
      setNotifications((prev) =>
        prev.map((n) =>
          n.notification_id === id ? { ...n, is_read: true } : n
        )
      );
    } catch (e) {
      console.error(e);
    }
  };

  const markAsReadOnce = (notif) => {
    if (!notif.is_read) {
      markAsRead(notif.notification_id);
    }
  };

  // const markAllAsRead = async () => {
  //   const unread = filteredNotifications.filter((n) => !n.is_read);
  //   await Promise.all(unread.map((n) => markAsRead(n.notification_id)));
  // };

  const getNotificationIcon = (type) => {
    switch (type) {
      case "request_accepted":
        return <FaCheckCircle className="text-green-500" />;
      case "request_rejected":
        return <FaTimesCircle className="text-red-500" />;
      case "training_completed":
        return <FaChartBar className="text-green-400" />;
      case "training_failed":
        return <FaExclamationTriangle className="text-red-400" />;
      case "payment_required":
        return <FaCreditCard className="text-yellow-500" />;
      default:
        return <FaBell className="text-blue-500" />;
    }
  };

  const getRequestStatusBadge = (status) => {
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

  // --- Filtres notifications
  const filteredNotifications = notifications.filter((n) => {
    if (filter === "unread" && n.is_read) return false;
    if (filter === "read" && !n.is_read) return false;

    if (searchTerm) {
      const s = searchTerm.toLowerCase();
      if (
        !(n.request?.dataset?.name || "").toLowerCase().includes(s) &&
        !(n.message || "").toLowerCase().includes(s)
      )
        return false;
    }

    if (dateFilter !== "all") {
      const created = new Date(n.created_at);
      const now = new Date();
      if (dateFilter === "today") {
        if (created.toDateString() !== now.toDateString()) return false;
      }
      if (dateFilter === "week") {
        const weekAgo = new Date();
        weekAgo.setDate(now.getDate() - 7);
        if (created < weekAgo) return false;
      }
      if (dateFilter === "month") {
        const monthAgo = new Date();
        monthAgo.setMonth(now.getMonth() - 1);
        if (created < monthAgo) return false;
      }
    }
    return true;
  });

  const filteredRequests = requests.filter((r) => {
    if (requestFilter !== "all" && r.status !== requestFilter) return false;
    return true;
  });
  // Quand on ouvre une notification
  const openNotificationDetail = async (notif) => {
    setSelectedNotification(notif);

    if (notif.request_id) {
      try {
        const req = await trainingService.getTrainingRequestDetail(notif.request_id);
        setSelectedRequest(req);
      } catch (e) {
        console.error("Erreur fetch détail request:", e);
        setSelectedRequest(null);
      }
    } else {
      setSelectedRequest(null);
    }
  };
  // Quand on ouvre une demande (onglet "Mes Demandes")
  const openRequestDetail = async (req) => {
    try {
      const detail = await trainingService.getTrainingRequestDetail(req.request_id);
      setSelectedRequest(detail);
    } catch (e) {
      console.error("Erreur fetch détail request:", e);
      setSelectedRequest(null);
    }
  };

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  if (loading) {
    return <div className="text-center text-gray-400">Chargement...</div>;
  }


  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-white">
        Notifications & Demandes
      </h1>
      {/* Bouton d'actualisation ajouté ici */}
        <button
          onClick={handleRefresh}
          disabled={refreshLoading}
          className={`flex items-center px-4 py-2 rounded-lg ${
            refreshLoading
              ? "bg-gray-600 cursor-not-allowed"
              : "bg-blue-600 hover:bg-blue-700"
          } text-white transition-colors`}
        >
          <FaSync className={`mr-2 ${refreshLoading ? "animate-spin" : ""}`} />
          Actualiser
        </button>

      {/* Onglets */}
      <div className="flex border-b border-gray-700">
        <button
          className={`py-2 px-4 ${
            activeTab === "notifications"
              ? "text-blue-500 border-b-2 border-blue-500"
              : "text-gray-400"
          }`}
          onClick={() => setActiveTab("notifications")}
        >
          <FaBell className="inline mr-2" /> Notifications
        </button>
        <button
          className={`py-2 px-4 ${
            activeTab === "requests"
              ? "text-blue-500 border-b-2 border-blue-500"
              : "text-gray-400"
          }`}
          onClick={() => setActiveTab("requests")}
        >
          <FaClipboardList className="inline mr-2" /> Mes Demandes
        </button>
      </div>

      {/* === Notifications === */}
      {activeTab === "notifications" && (
        <>
          {/* Filtres */}
          <div className="flex flex-wrap gap-3 mt-4">
            <select
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              className="px-3 py-2 bg-gray-700 text-white rounded"
            >
              <option value="all">Toutes</option>
              <option value="unread">Non lues</option>
              <option value="read">Lues</option>
            </select>
            <input
              type="text"
              placeholder="Rechercher..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="px-3 py-2 bg-gray-700 text-white rounded w-64"
            />
            <select
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
              className="px-3 py-2 bg-gray-700 text-white rounded"
            >
              <option value="all">Toutes dates</option>
              <option value="today">Aujourd’hui</option>
              <option value="week">Cette semaine</option>
              <option value="month">Ce mois-ci</option>
            </select>
            {/* {unreadCount > 0 && (
              <button
                onClick={markAllAsRead}
                className="px-4 py-2 bg-blue-600 text-white rounded"
              >
                <FaCheck className="inline mr-2" /> Tout marquer comme lu
              </button>
            )} */}
          </div>

          {/* Liste Notifications */}
          <div className="max-h-96 overflow-y-auto space-y-3 mt-4">
            {filteredNotifications.map((n) => (
              <div
                key={n.notification_id}
                className={`p-4 rounded-lg shadow border ${
                  n.is_read
                    ? "bg-gray-800 border-gray-700"
                    : "bg-gray-900/40 border-blue-700"
                }`}
              >
                <div className="flex justify-between">
                  <div className="flex gap-3">
                    <div className="text-2xl">{getNotificationIcon(n.type)}</div>
                    <div>
                      <h3 className="font-semibold text-white">
                        {n.type === "request_accepted" && "Demande acceptée"}
                        {n.type === "request_rejected" && "Demande rejetée"}
                        {n.type === "training_completed" &&
                          "Entraînement terminé"}
                        {n.type === "training_failed" &&
                          "Entraînement échoué"}
                        {n.type === "payment_required" && "Paiement requis"}
                        {![
                          "request_accepted",
                          "request_rejected",
                          "training_completed",
                          "training_failed",
                          "payment_required",
                        ].includes(n.type) && "Notification"}
                      </h3>
                      {/* ✅ Message de l’admin */}
                      {n.message && (
                        <p className="text-sm text-gray-300">{n.message}</p>
                      )}
                      {/* ✅ Dataset */}
                      {n.dataset && (
                        <p className="text-sm text-gray-400">
                          Dataset : {n.request?.dataset?.name || "Inconnu"}
                        </p>
                      )}
                      {/* ✅ Admin */}
                      {n.admin_user && (
                        <p className="text-sm text-gray-400">
                          Admin : {n.admin_user ? `${n.admin_user.prenom} ${n.admin_user.nom}` : "Inconnu"}
                        </p>
                      )}
                      <p className="text-xs text-gray-500">
                        {new Date(n.created_at).toLocaleString("fr-FR")}
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-col gap-2">
                    {/* Bouton détails dans Notifications */}
                    <button
                      onClick={() => {
                        markAsReadOnce(n);
                        openNotificationDetail(n);
                      }}
                      className="bg-gray-700 p-2 rounded text-white"
                    >
                      <FaEye />
                    </button>

                    {/* Bouton voir résultats si training_completed */}
                    {n.type === "training_completed" && (
                      <button
                        onClick={() => {
                          setSelectedForEntrainement(n.request_id);
                          setCurrentPage("entrainement");
                        }}
                        className="bg-green-700 p-2 rounded text-white"
                      >
                        <FaChartBar />
                      </button>
                    )}

                    {/* Bouton payer si paiement requis */}
                    {n.type === "payment_required" && (
                      <button
                        onClick={() => setCurrentPage("invoices")}
                        className="bg-yellow-600 p-2 rounded text-white"
                      >
                        <FaCreditCard />
                      </button>
                    )}

                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Stats */}
          <div className="bg-gray-800 p-4 rounded mt-4 grid grid-cols-3 gap-4">
            <div className="text-center">
              <div className="text-xl text-white">{notifications.length}</div>
              <div className="text-gray-400">Total</div>
            </div>
            <div className="text-center">
              <div className="text-xl text-blue-500">{unreadCount}</div>
              <div className="text-gray-400">Non lues</div>
            </div>
            <div className="text-center">
              <div className="text-xl text-green-500">
                {notifications.length - unreadCount}
              </div>
              <div className="text-gray-400">Lues</div>
            </div>
          </div>
        </>
      )}

      {/* === Demandes === */}
      {activeTab === "requests" && (
        <>
          <div className="flex items-center justify-between mt-4">
            <select
              value={requestFilter}
              onChange={(e) => setRequestFilter(e.target.value)}
              className="px-3 py-2 bg-gray-700 text-white rounded"
            >
              <option value="all">Toutes</option>
              <option value="pending">En attente</option>
              <option value="accepted">Acceptées</option>
              <option value="rejected">Refusées</option>
              <option value="payment_required">Paiement requis</option>
              <option value="done">Terminées</option>
            </select>
          </div>

          <div className="max-h-96 overflow-y-auto mt-4 border border-gray-700 rounded">
            <table className="min-w-full text-sm text-gray-300">
              <thead className="bg-gray-800 text-gray-400">
                <tr>
                  <th className="px-4 py-2 text-left">Dataset</th>
                  <th className="px-4 py-2 text-left">Modèles</th>
                  <th className="px-4 py-2 text-left">Statut</th>
                  <th className="px-4 py-2 text-left">Date</th>
                  <th className="px-4 py-2 text-left">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredRequests.map((r) => (
                  <tr
                    key={r.request_id}
                    className="border-t border-gray-700 hover:bg-gray-800/50"
                  >
                    <td className="px-4 py-2">{r.dataset?.name || "Inconnu"}</td>
                    <td className="px-4 py-2">
                      {(r.models || []).map((m) => m.name).join(", ")}
                    </td>
                    <td className="px-4 py-2">
                      {getRequestStatusBadge(r.status)}
                    </td>
                    <td className="px-4 py-2">
                      {new Date(r.created_at).toLocaleDateString("fr-FR")}
                    </td>
                    <td className="px-4 py-2 flex gap-2">
                      {/* Bouton détails dans Mes Demandes */}
                      <button
                        onClick={() => openRequestDetail(r)}
                        className="bg-gray-700 p-2 rounded text-white"
                      >
                        <FaEye />
                      </button>
                      {/* Voir résultats si done */}
                      {r.status === "completed" && (
                        <button
                          onClick={() => {
                            setSelectedForEntrainement(r.request_id);
                            setCurrentPage("entrainement");
                          }}
                          className="bg-purple-700 p-2 rounded text-white"
                        >
                          <FaChartBar />
                        </button>
                      )}
                      {/* Payer si payment_required */}
                      {r.status === "payment_required" && (
                        <button
                          onClick={() => alert("Rediriger vers paiement")}
                          className="bg-yellow-600 p-2 rounded text-white"
                        >
                          <FaCreditCard />
                        </button>
                      )}
                      {/* Supprimer */}
                      <button
                        onClick={() => alert("Supprimer la demande")}
                        className="bg-red-700 p-2 rounded text-white"
                      >
                        <FaTrash />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {(selectedNotification || selectedRequest) && (
        <NotificationDetailModal
          notification={selectedNotification}
          request={selectedRequest}
          onClose={() => {
            setSelectedNotification(null);
            setSelectedRequest(null);
          }}
          setSelectedForEntrainement={setSelectedForEntrainement} // ✅ ajout
          setCurrentPage={setCurrentPage} // ✅ ajout
        />
      )}
    </div>
  );
};

export default NotificationsPage;
