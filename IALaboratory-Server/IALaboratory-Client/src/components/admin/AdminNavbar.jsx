// src/components/admin/AdminNavbar.jsx
import React, { useState, useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  FaSignOutAlt,
  FaBell,
  FaSun,
  FaGlobe,
  FaChevronDown,
} from "react-icons/fa";
import { useAuth } from "../../context/AuthContext";
import { trainingService } from "../../api/trainingService";

const AdminNavbar = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [showNotifications, setShowNotifications] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showLanguageMenu, setShowLanguageMenu] = useState(false);
  const [language, setLanguage] = useState("fr");
  const [notifications, setNotifications] = useState([]);

  // Références pour fermer quand clic en dehors
  const notificationsRef = useRef(null);
  const userMenuRef = useRef(null);
  const languageMenuRef = useRef(null);

  // Charger les demandes comme notifications
  useEffect(() => {
    const fetchNotifications = async () => {
      try {
        const data = await trainingService.listTrainingRequests();
        const requests = (data || []).map((request) => {
          return {
            ...request,
            user: request.user
              ? `${request.user.prenom} ${request.user.nom}`
              : "Utilisateur inconnu",
            read: request.status !== "pending", // en attente = non lue
          };
        });
        setNotifications(requests);
      } catch (err) {
        console.error("Erreur fetch demandes:", err);
      }
    };

    fetchNotifications();

    // Actualiser toutes les 20s (polling)
    const interval = setInterval(fetchNotifications, 20000);
    return () => clearInterval(interval);
  }, []);

  // Fermer menus quand clic à l'extérieur
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (
        notificationsRef.current &&
        !notificationsRef.current.contains(event.target)
      ) {
        setShowNotifications(false);
      }
      if (userMenuRef.current && !userMenuRef.current.contains(event.target)) {
        setShowUserMenu(false);
      }
      if (
        languageMenuRef.current &&
        !languageMenuRef.current.contains(event.target)
      ) {
        setShowLanguageMenu(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  const unreadCount = notifications.filter((n) => !n.read).length;

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const toggleDarkMode = () => {
    console.log("Toggle dark mode");
  };

  const changeLanguage = (lang) => {
    setLanguage(lang);
    setShowLanguageMenu(false);
  };

  const viewRequest = (requestId) => {
    setNotifications((prev) =>
      prev.map((n) =>
        n.request_id === requestId ? { ...n, read: true } : n
      )
    );
    setShowNotifications(false);
    navigate(`/admin/requests/${requestId}`);
  };

  const viewAllRequests = () => {
    setShowNotifications(false);
    navigate("/admin/requests");
  };

  const goToProfile = () => {
    setShowUserMenu(false);
    navigate("/admin/profile");
  };

  return (
    <nav className="bg-dark-sidebar border-b border-gray-700 px-6 py-3 sticky top-0 z-50">
      <div className="flex items-center justify-end">

        <div className="flex items-center space-x-4">
          {/* Dark Mode */}
          <button
            onClick={toggleDarkMode}
            className="p-2 text-gray-400 hover:text-white"
            title="Basculer le mode sombre"
          >
            <FaSun className="w-5 h-5" />
          </button>

          {/* Langues */}
          <div className="relative" ref={languageMenuRef}>
            <button
              onClick={() => setShowLanguageMenu(!showLanguageMenu)}
              className="flex items-center space-x-1 text-gray-400 hover:text-white"
            >
              <FaGlobe className="w-5 h-5" />
              <span className="text-sm">{language.toUpperCase()}</span>
              <FaChevronDown className="w-4 h-4" />
            </button>

            {showLanguageMenu && (
              <div className="absolute right-0 mt-2 w-48 bg-gray-800 border border-gray-700 rounded-lg shadow-lg z-50">
                <button
                  onClick={() => changeLanguage("fr")}
                  className="block w-full text-left px-4 py-2 text-white hover:bg-gray-700"
                >
                  Français
                </button>
                <button
                  onClick={() => changeLanguage("en")}
                  className="block w-full text-left px-4 py-2 text-white hover:bg-gray-700"
                >
                  English
                </button>
                <button
                  onClick={() => changeLanguage("es")}
                  className="block w-full text-left px-4 py-2 text-white hover:bg-gray-700"
                >
                  Español
                </button>
              </div>
            )}
          </div>

          {/* Notifications */}
          <div className="relative" ref={notificationsRef}>
            <button
              onClick={() => setShowNotifications(!showNotifications)}
              className="p-2 text-gray-400 hover:text-white relative"
            >
              <FaBell className="w-5 h-5" />
              {unreadCount > 0 && (
                <span className="absolute top-0 right-0 w-5 h-5 bg-red-500 rounded-full text-xs flex items-center justify-center text-white">
                  {unreadCount}
                </span>
              )}
            </button>

            {showNotifications && (
              <div className="absolute right-0 mt-2 w-96 bg-gray-800 border border-gray-700 rounded-lg shadow-lg z-50">
                <div className="p-3 border-b border-gray-700 flex justify-between items-center">
                  <h3 className="text-white font-medium">Demandes en attente</h3>
                  <button
                    onClick={viewAllRequests}
                    className="text-xs text-purple-400 hover:text-purple-300"
                  >
                    Voir toutes
                  </button>
                </div>

                <div className="max-h-96 overflow-y-auto">
                  {notifications.length === 0 ? (
                    <p className="p-4 text-gray-400 text-center">
                      Aucune demande
                    </p>
                  ) : (
                    notifications
                      .filter((n) => n.status === "pending")
                      .map((notification) => (
                        <div
                          key={notification.request_id}
                          className={`p-3 border-b border-gray-700 hover:bg-gray-750 cursor-pointer ${
                            !notification.read ? "bg-gray-750" : ""
                          }`}
                          onClick={() => viewRequest(notification.request_id)}
                        >
                          <div className="flex justify-between">
                            <div>
                              <p
                                className={`text-sm ${
                                  !notification.read
                                    ? "text-white"
                                    : "text-gray-400"
                                }`}
                              >
                                Nouvelle demande de {notification.user}
                              </p>
                              <p className="text-xs text-gray-500 mt-1">
                                {notification.created_at
                                  ? new Date(
                                      notification.created_at
                                    ).toLocaleString()
                                  : "Date inconnue"}
                              </p>
                            </div>
                            {!notification.read && (
                              <span className="w-2 h-2 bg-purple-500 rounded-full"></span>
                            )}
                          </div>
                        </div>
                      ))
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Menu utilisateur */}
          <div className="relative" ref={userMenuRef}>
            <button
              onClick={() => setShowUserMenu(!showUserMenu)}
              className="flex items-center space-x-2"
            >
              <div className="w-8 h-8 bg-teal-500 rounded-full flex items-center justify-center">
                <span className="text-white text-sm font-semibold">
                  {user?.nom?.charAt(0) || "A"}
                </span>
              </div>
              <span className="text-white text-sm hidden md:block">
                {user?.prenom} {user?.nom}
              </span>
              <FaChevronDown className="w-4 h-4 text-gray-400" />
            </button>

            {showUserMenu && (
              <div className="absolute right-0 mt-2 w-56 bg-gray-800 border border-gray-700 rounded-lg shadow-lg z-50">
                <div className="p-3 border-b border-gray-700">
                  <p className="text-white font-medium">
                    {user?.email || "admin@example.com"}
                  </p>
                  <p className="text-gray-400 text-sm">Administrateur</p>
                </div>

                <div className="py-1">
                  <button
                    onClick={goToProfile}
                    className="block w-full text-left px-4 py-2 text-white hover:bg-gray-700"
                  >
                    Mon profil
                  </button>
                </div>

                <div className="py-1 border-t border-gray-700">
                  <button
                    onClick={handleLogout}
                    className="block w-full text-left px-4 py-2 text-red-400 hover:bg-gray-700 flex items-center"
                  >
                    <FaSignOutAlt className="w-4 h-4 mr-2" />
                    Déconnexion
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
};

export default AdminNavbar;
