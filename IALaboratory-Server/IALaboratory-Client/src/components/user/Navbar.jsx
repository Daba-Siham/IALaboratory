// src/components/user/Navbar.jsx
import React, { useState, useEffect, useRef } from "react"
import { Sun, Globe, Bell, LogOut, ChevronDown } from "lucide-react"
import axios from "axios"
import { authService } from "../../api/authService"
import NotificationDetailModal from "./NotificationDetailModal";
import { useNavigate } from "react-router-dom";

const API_BASE = "http://localhost:5000/api"

const Navbar = ({ setCurrentPage, setSelectedForEntrainement }) => {
  const [user, setUser] = useState(null)
  const [notifications, setNotifications] = useState([])
  const [showNotifications, setShowNotifications] = useState(false)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const [showLanguageMenu, setShowLanguageMenu] = useState(false)
  const [language, setLanguage] = useState("fr")

  const notificationsRef = useRef(null)
  const userMenuRef = useRef(null)
  const languageMenuRef = useRef(null)
  const [selectedNotification, setSelectedNotification] = useState(null)
  const [selectedRequest, setSelectedRequest] = useState(null)
  const [showDetailModal, setShowDetailModal] = useState(false)
  
  const navigate = useNavigate();

  const handleLogout = async () => {
    await authService.logout();
    navigate("/login");
  };

  // Charger user connecté
  useEffect(() => {
    const fetchUser = async () => {
      try {
        const me = await authService.me()
        setUser(me)
      } catch (err) {
        console.error("Erreur fetch user:", err)
      }
    }
    fetchUser()
  }, [])

  // Charger notifications depuis backend
  useEffect(() => {
    const fetchUnreadNotifications = async () => {
      try {
        const token = localStorage.getItem("token")
        const res = await axios.get(`${API_BASE}/notifications/unread`, {
          headers: { Authorization: `Bearer ${token}` },
        })
        setNotifications(res.data || [])
      } catch (err) {
        console.error("Erreur fetch unread notifications:", err)
      }
    }
    fetchUnreadNotifications()
    const interval = setInterval(fetchUnreadNotifications, 20000)
    return () => clearInterval(interval)
  }, [])

  // Fermer menus quand clic à l’extérieur
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (notificationsRef.current && !notificationsRef.current.contains(event.target)) {
        setShowNotifications(false)
      }
      if (userMenuRef.current && !userMenuRef.current.contains(event.target)) {
        setShowUserMenu(false)
      }
      if (languageMenuRef.current && !languageMenuRef.current.contains(event.target)) {
        setShowLanguageMenu(false)
      }
    }
    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [])

  const unreadCount = notifications.filter((n) => !n.is_read).length


  const changeLanguage = (lang) => {
    setLanguage(lang)
    setShowLanguageMenu(false)
  }

  const toggleDarkMode = () => {
    const isDark = document.documentElement.classList.contains("dark")
    if (isDark) {
      document.documentElement.classList.remove("dark")
      localStorage.setItem("darkMode", "false")
    } else {
      document.documentElement.classList.add("dark")
      localStorage.setItem("darkMode", "true")
    }
  }
  const handleOpenNotification = async (notif) => {
    try {
      setShowNotifications(false)
      // Récupérer les détails de la requête associée (si elle existe)
      if (notif.request_id && notif.request_id !== null) {
        const token = localStorage.getItem("token")
        const res = await axios.get(`${API_BASE}/requests/${notif.request_id}`, {
          headers: { Authorization: `Bearer ${token}` },
        })
        setSelectedRequest(res.data)
      } else {
        setSelectedRequest(null)
      }
      // Stocker la notif sélectionnée et afficher le modal
      setSelectedNotification(notif)
      setShowDetailModal(true)

      // Marquer comme lue dans le backend
      await axios.post(`${API_BASE}/notifications/${notif.notification_id}/read`, {}, {
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      })

      // Retirer la notif de la liste locale
      setNotifications(prev => prev.filter(n => n.notification_id !== notif.notification_id))

    } catch (err) {
      console.error("Erreur ouverture notification:", err)
    }
  }


  return (
    <>
    <nav className="bg-dark-sidebar border-b border-gray-700 px-6 py-3 sticky top-0 z-50">
      <div className="flex items-center justify-between">
        {/* Logo */}
        <div className="flex items-center space-x-2">
          <div className="w-8 h-8 bg-purple-primary rounded-lg flex items-center justify-center">
            <span className="text-white font-bold text-sm">IA</span>
          </div>
          <span className="text-white font-semibold text-lg">IA Laboratory</span>
        </div>

        {/* Menu droite */}
        <div className="flex items-center space-x-4">
          {/* Dark mode */}
          <button onClick={toggleDarkMode} className="p-2 text-gray-400 hover:text-white">
            <Sun className="w-5 h-5" />
          </button>

          {/* Langue */}
          <div className="relative" ref={languageMenuRef}>
            <button
              onClick={() => setShowLanguageMenu(!showLanguageMenu)}
              className="flex items-center space-x-1 text-gray-400 hover:text-white"
            >
              <Globe className="w-5 h-5" />
              <span className="text-sm">{language.toUpperCase()}</span>
              <ChevronDown className="w-4 h-4" />
            </button>
            {showLanguageMenu && (
              <div className="absolute right-0 mt-2 w-48 bg-gray-800 border border-gray-700 rounded-lg shadow-lg z-50">
                {["fr", "en", "es"].map((lang) => (
                  <button
                    key={lang}
                    onClick={() => changeLanguage(lang)}
                    className="block w-full text-left px-4 py-2 text-white hover:bg-gray-700"
                  >
                    {lang === "fr" ? "Français" : lang === "en" ? "English" : "Español"}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Notifications */}
          <div className="relative" ref={notificationsRef}>
            <button
              onClick={() => setShowNotifications(!showNotifications)}
              className="p-2 text-gray-400 hover:text-white relative"
            >
              <Bell className="w-5 h-5" />
              {unreadCount > 0 && (
                <span className="absolute top-0 right-0 w-5 h-5 bg-red-500 rounded-full text-xs flex items-center justify-center text-white">
                  {unreadCount}
                </span>
              )}
            </button>
            {showNotifications && (
              <div className="absolute right-0 mt-2 w-80 bg-gray-800 border border-gray-700 rounded-lg shadow-lg z-50">
                <div className="p-3 border-b border-gray-700 flex justify-between items-center">
                  <h3 className="text-white font-medium">Notifications</h3>
                </div>
                <div className="max-h-96 overflow-y-auto">
                  {notifications.length === 0 ? (
                    <p className="p-4 text-gray-400 text-center">Aucune notification</p>
                  ) : (
                    notifications.map((n) => (
                      <div
                        key={n.notification_id}
                        className="p-3 border-b border-gray-700 hover:bg-gray-750 cursor-pointer"
                        onClick={() => handleOpenNotification(n)}
                      >
                        <p className="text-sm text-white">{n.message}</p>
                        <p className="text-xs text-gray-500 mt-1">
                          {new Date(n.created_at).toLocaleString()}
                        </p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>

          {/* User */}
          <div className="relative" ref={userMenuRef}>
            <button onClick={() => setShowUserMenu(!showUserMenu)} className="flex items-center space-x-2">
              <div className="w-8 h-8 bg-teal-500 rounded-full flex items-center justify-center">
                <span className="text-white text-sm font-semibold">{user?.prenom?.[0] || "U"}</span>
              </div>
              <span className="text-white text-sm hidden md:block">
                {user?.prenom} {user?.nom}
              </span>
              <ChevronDown className="w-4 h-4 text-gray-400" />
            </button>
            {showUserMenu && (
              <div className="absolute right-0 mt-2 w-56 bg-gray-800 border border-gray-700 rounded-lg shadow-lg z-50">
                <div className="p-3 border-b border-gray-700">
                  <p className="text-white font-medium">{user?.email}</p>
                  <p className="text-gray-400 text-sm">Utilisateur</p>
                </div>
                <div className="py-1">
                  <button
                    onClick={() => {
                      setCurrentPage("profil")
                      setShowUserMenu(false)
                    }}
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
                    <LogOut className="w-4 h-4 mr-2" /> Déconnexion
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
      {showDetailModal && (
      <NotificationDetailModal
        notification={selectedNotification}
        request={selectedRequest}
        onClose={() => setShowDetailModal(false)}
        setSelectedForEntrainement={setSelectedForEntrainement}
        setCurrentPage={setCurrentPage}
      />
    )}
    </>
  )

}

export default Navbar
