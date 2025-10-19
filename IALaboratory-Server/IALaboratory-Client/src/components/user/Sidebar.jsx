import React from 'react'
import { 
  LayoutDashboard, 
  Database, 
  Settings, 
  Cpu, 
  Zap, 
  Bell, 
  User,
  ChevronRight
} from 'lucide-react'

const Sidebar = ({ currentPage, setCurrentPage }) => {
  const menuItems = [
    { id: 'dashboard', label: 'Tableau de Bord', icon: LayoutDashboard },
    { id: 'donnees', label: 'Données', icon: Database },
    { id: 'pretrainement', label: 'Prétraitement', icon: Settings },
    { id: 'modeles', label: 'Modèles', icon: Cpu },
    { 
      id: 'entrainement', 
      label: 'Entraînement & Résultats', 
      icon: Zap,
      hasSubmenu: true 
    },
    { id: 'notifications', label: 'Notifications', icon: Bell },
    { id: 'profil', label: 'Profil & Paramètres', icon: User }
  ]

  return (
    <aside className="w-64 bg-dark-sidebar border-r border-gray-700 min-h-screen flex flex-col">
      <div className="p-4 flex-grow">
        <nav className="space-y-2">
          {menuItems.map((item) => {
            const Icon = item.icon
            const isActive = currentPage === item.id
            
            return (
              <button
                key={item.id}
                onClick={() => setCurrentPage(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-left transition-colors ${
                  isActive 
                    ? 'bg-purple-primary text-white' 
                    : 'text-gray-300 hover:bg-gray-700 hover:text-white'
                }`}
              >
                <div className="flex items-center space-x-3">
                  <Icon className="w-5 h-5" />
                  <span className="text-sm">{item.label}</span>
                </div>
                {item.hasSubmenu && (
                  <ChevronRight className="w-4 h-4" />
                )}
              </button>
            )
          })}
        </nav>
      </div>
      <div className="p-4 border-t border-gray-700">
        <div className="text-xs text-gray-500">
          <div>Powered by</div>
          <div className="text-purple-primary">AI Laboratory</div>
        </div>
      </div>
    </aside>
  )
}

export default Sidebar