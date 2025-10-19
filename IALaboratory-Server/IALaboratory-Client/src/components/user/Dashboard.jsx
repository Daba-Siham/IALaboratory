import React, { useState } from 'react'
import { 
  Brain, 
  Network, 
  Image, 
  GitBranch, 
  Zap, 
  ChevronRight,
  Lightbulb
} from 'lucide-react'

const Dashboard = () => {
  const [hoveredModel, setHoveredModel] = useState(null)
  
  const models = [
    {
      id: 'slp',
      name: 'SLP',
      title: 'Single Layer Perceptron',
      icon: Brain,
      description: 'Réseau neuronal simple avec une seule couche de calcul',
      details: 'Idéal pour les problèmes de classification linéaire simples. Facile à implémenter et rapide à entraîner.',
      color: 'from-blue-500 to-blue-700'
    },
    {
      id: 'mlp',
      name: 'MLP',
      title: 'Multi-Layer Perceptron',
      icon: Network,
      description: 'Réseau profond avec plusieurs couches cachées',
      details: 'Parfait pour les problèmes complexes non linéaires. Capable d\'apprendre des représentations abstraites des données.',
      color: 'from-purple-500 to-purple-700'
    },
    {
      id: 'cnn',
      name: 'CNN',
      title: 'Convolutional Neural Network',
      icon: Image,
      description: 'Capte automatiquement des relations complexes dans les données tabulaires',
      details: 'Réseau de neurones utilisant des couches de convolution pour identifier des motifs et interactions entre variables dans les données tabulaires.',
      color: 'from-green-500 to-green-700'
    },
    {
      id: 'rnn',
      name: 'RNN',
      title: 'Recurrent Neural Network',
      icon: GitBranch,
      description: 'Adapté aux données séquentielles',
      details: 'Conçu pour traiter des séquences de données comme le texte, le son ou les séries temporelles.',
      color: 'from-yellow-500 to-yellow-700'
    },
    {
      id: 'lstm',
      name: 'LSTM & GRU',
      title: 'Long Short-Term Memory',
      icon: Zap,
      description: 'Réseaux avancés pour séquences longues',
      details: 'Résout le problème de disparition de gradient dans les RNN traditionnels. Idéal pour les séquences très longues.',
      color: 'from-red-500 to-red-700'
    }
  ]

  return (
    <div className="space-y-8">
      {/* Section d'introduction */}
      <div className="bg-gradient-to-r from-purple-900/30 to-blue-900/30 rounded-xl p-6 border border-gray-700">
        <div className="flex items-start space-x-4">
          <div className="p-3 bg-purple-primary/20 rounded-lg">
            <Lightbulb className="w-8 h-8 text-purple-primary" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-white mb-3">
              Bienvenue sur IA Laboratory
            </h1>
            <p className="text-gray-300 mb-4 leading-relaxed">
              Le deep learning est une technologie puissante inspirée du cerveau humain, qui permet d'apprendre automatiquement à partir de grandes quantités de données.
              Ce projet vous offre la possibilité de générer facilement plusieurs modèles standards de deep learning.
            </p>
            
          </div>
        </div>
      </div>
      
      {/* Grille des modèles */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {models.map((model) => {
          const Icon = model.icon
          const isHovered = hoveredModel === model.id
          
          return (
            <div 
              key={model.id}
              className={`bg-gradient-to-br ${model.color} rounded-xl p-1 transition-all duration-300 transform hover:-translate-y-1 hover:shadow-lg`}
              onMouseEnter={() => setHoveredModel(model.id)}
              onMouseLeave={() => setHoveredModel(null)}
            >
              <div className="bg-dark-bg h-full rounded-lg p-5 flex flex-col">
                <div className="flex items-center mb-4">
                  <div className="p-2 bg-gray-800 rounded-lg mr-3">
                    <Icon className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <h3 className="text-xl font-bold text-white">{model.name}</h3>
                    <p className="text-gray-400 text-sm">{model.title}</p>
                  </div>
                </div>
                
                <div className="flex-1">
                  <p className="text-gray-300 mb-3">{model.description}</p>
                  
                  {/* Détails affichés au survol */}
                  <div className={`overflow-hidden transition-all duration-300 ${isHovered ? 'max-h-40 opacity-100' : 'max-h-0 opacity-0'}`}>
                    <div className="pt-3 border-t border-gray-700">
                      <p className="text-gray-300 text-sm">{model.details}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
      
      {/* Section d'information */}
      <div className="bg-dark-card rounded-xl p-6 border border-gray-700">
        <h2 className="text-xl font-bold text-white mb-4">Comment ça fonctionne ?</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 bg-gray-800/50 rounded-lg">
            <div className="text-purple-primary font-bold text-lg mb-2">1. Sélection</div>
            <p className="text-gray-400 text-sm">Choisissez le modèle qui correspond à votre type de données et à votre problème</p>
          </div>
          <div className="p-4 bg-gray-800/50 rounded-lg">
            <div className="text-purple-primary font-bold text-lg mb-2">2. Configuration</div>
            <p className="text-gray-400 text-sm">Personnalisez les paramètres du modèle selon vos besoins spécifiques</p>
          </div>
          <div className="p-4 bg-gray-800/50 rounded-lg">
            <div className="text-purple-primary font-bold text-lg mb-2">3. Entraînement</div>
            <p className="text-gray-400 text-sm">Lancez l'entraînement et visualisez les résultats en temps réel</p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Dashboard