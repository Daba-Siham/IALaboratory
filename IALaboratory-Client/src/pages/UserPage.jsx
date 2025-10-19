// src/pages/UserPage.jsx
import React, { useState } from 'react'
import Navbar from "../components/user/Navbar";
import Sidebar from '../components/user/Sidebar'
import Dashboard from '../components/user/Dashboard'
import DonneesPage from '../components/user/DonneesPage'
import PretraitementPage from '../components/user/PretraitementPage'
import ModelesPage from '../components/user/ModelesPage'
import EntrainementPage from '../components/user/EntrainementPage'
import NotificationsPage from '../components/user/NotificationsPage'
import ProfilPage from '../components/user/ProfilPage'
import UserInvoicesPage from '../components/user/UserInvoicesPage'


function UserPage() {
  const [currentPage, setCurrentPage] = useState('dashboard')

  // ➜ nouveau: dataset choisi depuis la page Données
  const [selectedForPreprocess, setSelectedForPreprocess] = useState(null)
  const [pretraitementSource, setPretraitementSource] = useState('raw')
  // modèles (nouveau)
  const [selectedForModels, setSelectedForModels] = useState(null)
  const [selectedForEntrainement, setSelectedForEntrainement] = useState(null)

  

  // quand DonneesPage dit "ouvrir prétraitement pour ce dataset"
  const openPretraitementFor = (dataset, source = 'raw') => { // <-- change signature
    setSelectedForPreprocess(dataset || null)
    setPretraitementSource(source || 'raw')                    // <-- mémorise raw/cleaned
    setCurrentPage('pretrainement')
  }
    // appelé depuis DonneesPage (“Valider & Passer aux Modèles”)
  const goModelsFromData = (dataset) => {
    setSelectedForModels(dataset || null)
    // persistance soft pour le fallback:
    if (dataset) localStorage.setItem('selectedDataset', JSON.stringify(dataset))
    setCurrentPage('modeles')
  }

  // appelé depuis PretraitementPage (“Passer aux Modèles”)
  const goModelsFromPreprocess = (dataset) => {
    setSelectedForModels(dataset || null)
    if (dataset) localStorage.setItem('selectedDataset', JSON.stringify(dataset))
    setCurrentPage('modeles')
  }

  return (
    <div className="min-h-screen bg-dark-bg text-white flex flex-col">
      <Navbar 
        setCurrentPage={setCurrentPage} 
        setSelectedForEntrainement={setSelectedForEntrainement} 
      />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar currentPage={currentPage} setCurrentPage={setCurrentPage} />
        <main className="flex-1 overflow-auto p-6">
          {currentPage === 'dashboard' && <Dashboard />}

          {currentPage === 'donnees' && (
            <DonneesPage
              setCurrentPage={setCurrentPage}
              onOpenPretraitement={openPretraitementFor}   // ➜ passe le handler
              onGoModels={goModelsFromData}
            />
          )}

          {currentPage === 'pretrainement' && (
            <PretraitementPage
              selectedDataset={selectedForPreprocess}
              selectedDatasetId={selectedForPreprocess?.dataset_id}
              selectedSource={pretraitementSource}       // <-- PASSAGE DE LA SOURCE
              onBack={() => setCurrentPage('donnees')}
              onNext={goModelsFromPreprocess}
              // onNext={() => setCurrentPage('modeles')}
            />
          )}

          {currentPage === 'modeles' && (
            <ModelesPage
              selectedDataset={selectedForModels}
              onBack={() => setCurrentPage('donnees')}
              onNext={(requestId) => {
                // tu peux router vers une page “suivi de la demande” si tu en as une
                console.log('request sent:', requestId)
              }}
            />
          )}
          {currentPage === 'entrainement' && (
            <EntrainementPage
              requestId={selectedForEntrainement}
              setCurrentPage={setCurrentPage}
            />
          )}
          {/* {currentPage === 'notifications' && <NotificationsPage setCurrentPage={setCurrentPage} />} */}
          {currentPage === 'notifications' && (
            <NotificationsPage 
              setCurrentPage={setCurrentPage}
              setSelectedForEntrainement={setSelectedForEntrainement}
            />
          )}
          {currentPage === 'profil' && <ProfilPage setCurrentPage={setCurrentPage} />}
          {currentPage === 'invoices' && <UserInvoicesPage />}
          
        </main>
      </div>
    </div>
  )
}
export default UserPage;
