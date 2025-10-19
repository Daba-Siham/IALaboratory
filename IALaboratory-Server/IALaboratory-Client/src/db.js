// src/db.js

// Table: User
export const users = [
  {
    user_id: 1,
    nom: 'Admin',
    prenom: 'User',
    telephone: '0123456789',
    email: 'admin@example.com',
    password: 'admin123',
    role: 'admin',
    created_at: '2023-01-01T10:00:00Z'
  },
  {
    user_id: 2,
    nom: 'Doe',
    prenom: 'John',
    telephone: '0612345678',
    email: 'user1@example.com',
    password: 'user1123',
    role: 'user',
    created_at: '2023-01-15T14:30:00Z'
  },
  {
    user_id: 3,
    nom: 'Smith',
    prenom: 'Jane',
    telephone: '0623456789',
    email: 'user2@example.com',
    password: 'user2123',
    role: 'user',
    created_at: '2023-02-10T09:15:00Z'
  },
  {
    user_id: 4,
    nom: 'Daba',
    prenom: 'Siham',
    telephone: '0604115980',
    email: 'dabasiham00@gmail.com',
    password: 'si1938daba',
    role: 'user',
    created_at: '2023-02-10T09:15:00Z'
  }
];

// Table: Model
export const models = [
  {
    model_id: 1,
    name: 'SLP',
    task_type: 'classification',
    description: 'Single Layer Perceptron pour la classification',
    default_params: {
      nbr_epochs: 50,
      batch_size: 32,
      nbr_neurons: 64,
      activation: 'relu',
      optimizer: 'adam',
      loss: 'binary_crossentropy'
    }
  },
  {
    model_id: 2,
    name: 'SLP',
    task_type: 'regression',
    description: 'Single Layer Perceptron pour la régression',
    default_params: {
      nbr_epochs: 50,
      batch_size: 32,
      nbr_neurons: 64,
      activation: 'relu',
      optimizer: 'adam',
      loss: 'mean_squared_error'
    }
  },
  {
    model_id: 3,
    name: 'MLP',
    task_type: 'classification',
    description: 'Multi Layer Perceptron pour la classification',
    default_params: {
      nbr_epochs: 100,
      batch_size: 32,
      n_layers: 2,
      nbr_neurons_per_layer: [64, 32],
      activation: 'relu',
      optimizer: 'adam',
      loss: 'categorical_crossentropy'
    }
  },
  {
    model_id: 4,
    name: 'MLP',
    task_type: 'regression',
    description: 'Multi Layer Perceptron pour la régression',
    default_params: {
      nbr_epochs: 100,
      batch_size: 32,
      n_layers: 2,
      nbr_neurons_per_layer: [64, 32],
      activation: 'relu',
      optimizer: 'adam',
      loss: 'mean_squared_error'
    }
  },
  {
    model_id: 5,
    name: 'CNN',
    task_type: 'classification',
    description: 'Convolutional Neural Network pour la classification',
    default_params: {
      nbr_epochs: 100,
      batch_size: 32,
      conv_layers: 2,
      filter_input: 32,
      kernel_sizes: [3, 3],
      pool_sizes: [2, 2],
      batch_norm: true,
      dense_layers: [128, 64],
      activation: 'relu',
      optimizer: 'adam',
      loss: 'categorical_crossentropy'
    }
  },
  {
    model_id: 6,
    name: 'CNN',
    task_type: 'regression',
    description: 'Convolutional Neural Network pour la régression',
    default_params: {
      nbr_epochs: 100,
      batch_size: 32,
      conv_layers: 2,
      filter_input: 32,
      kernel_sizes: [3, 3],
      pool_sizes: [2, 2],
      batch_norm: true,
      dense_layers: [128, 64],
      activation: 'relu',
      optimizer: 'adam',
      loss: 'mean_squared_error'
    }
  }
];

// Table: Hyperparameter
export const hyperparameters = [
  // SLP Classification
  { hyperparam_id: 1, model_id: 1, name: 'nbr_epochs', value: '20,50,100' },
  { hyperparam_id: 2, model_id: 1, name: 'batch_size', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 3, model_id: 1, name: 'nbr_neurons', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 4, model_id: 1, name: 'activation', value: 'relu,tanh,leaky_relu' },
  { hyperparam_id: 5, model_id: 1, name: 'optimizer', value: 'adam,sgd,rmsprop' },
  { hyperparam_id: 6, model_id: 1, name: 'loss', value: 'binary_crossentropy' },
  
  // SLP Regression
  { hyperparam_id: 7, model_id: 2, name: 'nbr_epochs', value: '20,50,100' },
  { hyperparam_id: 8, model_id: 2, name: 'batch_size', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 9, model_id: 2, name: 'nbr_neurons', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 10, model_id: 2, name: 'activation', value: 'relu,tanh,leaky_relu' },
  { hyperparam_id: 11, model_id: 2, name: 'optimizer', value: 'adam,sgd,rmsprop' },
  { hyperparam_id: 12, model_id: 2, name: 'loss', value: 'mean_squared_error,mean_absolute_error,huber,log_cosh' },
  { hyperparam_id: 13, model_id: 2, name: 'metrics', value: 'mae,mse,mape,cosine' },
  
  // MLP Classification
  { hyperparam_id: 14, model_id: 3, name: 'nbr_epochs', value: '20,50,100' },
  { hyperparam_id: 15, model_id: 3, name: 'batch_size', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 16, model_id: 3, name: 'n_layers', value: '1,2,3,4' },
  { hyperparam_id: 17, model_id: 3, name: 'nbr_neurons_per_layer', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 18, model_id: 3, name: 'activation', value: 'relu,tanh,leaky_relu' },
  { hyperparam_id: 19, model_id: 3, name: 'optimizer', value: 'adam,sgd,rmsprop' },
  { hyperparam_id: 20, model_id: 3, name: 'loss', value: 'categorical_crossentropy,sparse_categorical_crossentropy' },
  
  // MLP Regression
  { hyperparam_id: 21, model_id: 4, name: 'nbr_epochs', value: '20,50,100' },
  { hyperparam_id: 22, model_id: 4, name: 'batch_size', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 23, model_id: 4, name: 'n_layers', value: '1,2,3,4' },
  { hyperparam_id: 24, model_id: 4, name: 'nbr_neurons_per_layer', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 25, model_id: 4, name: 'activation', value: 'relu,tanh,leaky_relu' },
  { hyperparam_id: 26, model_id: 4, name: 'optimizer', value: 'adam,sgd,rmsprop' },
  { hyperparam_id: 27, model_id: 4, name: 'loss', value: 'mean_squared_error,mean_absolute_error,huber,log_cosh' },
  { hyperparam_id: 28, model_id: 4, name: 'metrics', value: 'mae,mse,mape,cosine' },
  
  // CNN Classification
  { hyperparam_id: 29, model_id: 5, name: 'nbr_epochs', value: '20,50,100' },
  { hyperparam_id: 30, model_id: 5, name: 'batch_size', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 31, model_id: 5, name: 'conv_layers', value: '1,2,3' },
  { hyperparam_id: 32, model_id: 5, name: 'filter_input', value: '16,32,64' },
  { hyperparam_id: 33, model_id: 5, name: 'kernel_sizes', value: '3,5,7' },
  { hyperparam_id: 34, model_id: 5, name: 'pool_sizes', value: '2,3' },
  { hyperparam_id: 35, model_id: 5, name: 'batch_norm', value: 'true,false' },
  { hyperparam_id: 36, model_id: 5, name: 'dense_layers', value: '64,128,256' },
  { hyperparam_id: 37, model_id: 5, name: 'activation', value: 'relu,tanh,leaky_relu' },
  { hyperparam_id: 38, model_id: 5, name: 'optimizer', value: 'adam,sgd,rmsprop' },
  { hyperparam_id: 39, model_id: 5, name: 'loss', value: 'categorical_crossentropy,sparse_categorical_crossentropy' },
  
  // CNN Regression
  { hyperparam_id: 40, model_id: 6, name: 'nbr_epochs', value: '20,50,100' },
  { hyperparam_id: 41, model_id: 6, name: 'batch_size', value: '4,8,16,32,64,128,256,512' },
  { hyperparam_id: 42, model_id: 6, name: 'conv_layers', value: '1,2,3' },
  { hyperparam_id: 43, model_id: 6, name: 'filter_input', value: '16,32,64' },
  { hyperparam_id: 44, model_id: 6, name: 'kernel_sizes', value: '3,5,7' },
  { hyperparam_id: 45, model_id: 6, name: 'pool_sizes', value: '2,3' },
  { hyperparam_id: 46, model_id: 6, name: 'batch_norm', value: 'true,false' },
  { hyperparam_id: 47, model_id: 6, name: 'dense_layers', value: '64,128,256' },
  { hyperparam_id: 48, model_id: 6, name: 'activation', value: 'relu,tanh,leaky_relu' },
  { hyperparam_id: 49, model_id: 6, name: 'optimizer', value: 'adam,sgd,rmsprop' },
  { hyperparam_id: 50, model_id: 6, name: 'loss', value: 'mean_squared_error,mean_absolute_error,huber,log_cosh' },
  { hyperparam_id: 51, model_id: 6, name: 'metrics', value: 'mae,mse,mape,cosine' }
];

// Table: Dataset
export const datasets = [
  {
    dataset_id: 1,
    user_id: 2,
    name: 'Iris Dataset',
    file_path: '/datasets/user1/iris.csv',
    status: 'uploaded',
    created_at: '2023-03-15T10:30:00Z'
  },
  {
    dataset_id: 2,
    user_id: 2,
    name: 'Boston Housing',
    file_path: '/datasets/user1/boston_housing.csv',
    status: 'preprocessed',
    created_at: '2023-04-10T14:20:00Z'
  },
  {
    dataset_id: 3,
    user_id: 3,
    name: 'MNIST Digits',
    file_path: '/datasets/user2/mnist.csv',
    status: 'uploaded',
    created_at: '2023-05-05T09:45:00Z'
  }
];

// Table: Preprocessing
export const preprocessing = [
  {
    preprocess_id: 1,
    dataset_id: 2,
    remove_columns: ['chas'],
    convert_numeric: true,
    handle_nulls: 'mean',
    encoding: 'label',
    outlier_method: 'zscore',
    outlier_columns: ['crim', 'zn'],
    oversampling: 'smote',
    output_file_path: '/datasets/user1/boston_housing_preprocessed.csv',
    applied_at: '2023-04-12T11:15:00Z'
  }
];

// Table: RequestModels (table intermédiaire entre demande et modèle)
export const requestModels = [
  {
    request_model_id: 1,
    request_id: 1,
    model_id: 1,  // SLP Classification
    use_default_hyperparams: true  // L'utilisateur utilise les hyperparamètres par défaut
  },
  {
    request_model_id: 2,
    request_id: 1,
    model_id: 3,  // MLP Classification
    use_default_hyperparams: false  // L'utilisateur a personnalisé les hyperparamètres
  },
  {
    request_model_id: 3,
    request_id: 2,
    model_id: 4,  // MLP Regression
    use_default_hyperparams: false
  },
  {
    request_model_id: 4,
    request_id: 2,
    model_id: 6,  // CNN Regression
    use_default_hyperparams: true
  },
  {
    request_model_id: 5,
    request_id: 3,
    model_id: 2,  // SLP Regression
    use_default_hyperparams: false
  },
  {
    request_model_id: 6,
    request_id: 3,
    model_id: 5,  // CNN Classification
    use_default_hyperparams: false
  }
];

// Table: RequestHyperparameters (hyperparamètres choisis par l'utilisateur pour chaque modèle)
export const requestHyperparameters = [
  // Pour la demande 1, modèle 3 (MLP Classification) - hyperparamètres personnalisés
  {
    request_hyperparam_id: 1,
    request_model_id: 2,
    hyperparam_id: 14,  // nbr_epochs
    selected_value: '100'
  },
  {
    request_hyperparam_id: 2,
    request_model_id: 2,
    hyperparam_id: 15,  // batch_size
    selected_value: '64'
  },
  {
    request_hyperparam_id: 3,
    request_model_id: 2,
    hyperparam_id: 16,  // n_layers
    selected_value: '3'
  },
  {
    request_hyperparam_id: 4,
    request_model_id: 2,
    hyperparam_id: 17,  // nbr_neurons_per_layer
    selected_value: '128,64,32'
  },
  {
    request_hyperparam_id: 5,
    request_model_id: 2,
    hyperparam_id: 18,  // activation
    selected_value: 'relu'
  },
  {
    request_hyperparam_id: 6,
    request_model_id: 2,
    hyperparam_id: 19,  // optimizer
    selected_value: 'adam'
  },
  {
    request_hyperparam_id: 7,
    request_model_id: 2,
    hyperparam_id: 20,  // loss
    selected_value: 'categorical_crossentropy'
  },
  
  // Pour la demande 2, modèle 4 (MLP Regression) - hyperparamètres personnalisés
  {
    request_hyperparam_id: 8,
    request_model_id: 3,
    hyperparam_id: 21,  // nbr_epochs
    selected_value: '50'
  },
  {
    request_hyperparam_id: 9,
    request_model_id: 3,
    hyperparam_id: 22,  // batch_size
    selected_value: '32'
  },
  {
    request_hyperparam_id: 10,
    request_model_id: 3,
    hyperparam_id: 23,  // n_layers
    selected_value: '2'
  },
  {
    request_hyperparam_id: 11,
    request_model_id: 3,
    hyperparam_id: 24,  // nbr_neurons_per_layer
    selected_value: '64,32'
  },
  {
    request_hyperparam_id: 12,
    request_model_id: 3,
    hyperparam_id: 25,  // activation
    selected_value: 'tanh'
  },
  {
    request_hyperparam_id: 13,
    request_model_id: 3,
    hyperparam_id: 26,  // optimizer
    selected_value: 'sgd'
  },
  {
    request_hyperparam_id: 14,
    request_model_id: 3,
    hyperparam_id: 27,  // loss
    selected_value: 'mean_squared_error'
  },
  
  // Pour la demande 3, modèle 2 (SLP Regression) - hyperparamètres personnalisés avec optimisation
  {
    request_hyperparam_id: 15,
    request_model_id: 5,
    hyperparam_id: 7,  // nbr_epochs
    selected_value: '20,50,100'  // Plusieurs valeurs pour l'optimisation
  },
  {
    request_hyperparam_id: 16,
    request_model_id: 5,
    hyperparam_id: 8,  // batch_size
    selected_value: '32'
  },
  {
    request_hyperparam_id: 17,
    request_model_id: 5,
    hyperparam_id: 9,  // nbr_neurons
    selected_value: '64'
  },
  {
    request_hyperparam_id: 18,
    request_model_id: 5,
    hyperparam_id: 10,  // activation
    selected_value: 'relu'
  },
  {
    request_hyperparam_id: 19,
    request_model_id: 5,
    hyperparam_id: 11,  // optimizer
    selected_value: 'adam'
  },
  {
    request_hyperparam_id: 20,
    request_model_id: 5,
    hyperparam_id: 12,  // loss
    selected_value: 'mean_squared_error'
  },
  
  // Pour la demande 3, modèle 5 (CNN Classification) - hyperparamètres personnalisés avec optimisation
  {
    request_hyperparam_id: 21,
    request_model_id: 6,
    hyperparam_id: 29,  // nbr_epochs
    selected_value: '50'
  },
  {
    request_hyperparam_id: 22,
    request_model_id: 6,
    hyperparam_id: 30,  // batch_size
    selected_value: '32,64'  // Plusieurs valeurs pour l'optimisation
  },
  {
    request_hyperparam_id: 23,
    request_model_id: 6,
    hyperparam_id: 31,  // conv_layers
    selected_value: '2'
  },
  {
    request_hyperparam_id: 24,
    request_model_id: 6,
    hyperparam_id: 32,  // filter_input
    selected_value: '32'
  },
  {
    request_hyperparam_id: 25,
    request_model_id: 6,
    hyperparam_id: 33,  // kernel_sizes
    selected_value: '3,5'
  },
  {
    request_hyperparam_id: 26,
    request_model_id: 6,
    hyperparam_id: 34,  // pool_sizes
    selected_value: '2'
  },
  {
    request_hyperparam_id: 27,
    request_model_id: 6,
    hyperparam_id: 35,  // batch_norm
    selected_value: 'true'
  },
  {
    request_hyperparam_id: 28,
    request_model_id: 6,
    hyperparam_id: 36,  // dense_layers
    selected_value: '128,64'
  },
  {
    request_hyperparam_id: 29,
    request_model_id: 6,
    hyperparam_id: 37,  // activation
    selected_value: 'relu'
  },
  {
    request_hyperparam_id: 30,
    request_model_id: 6,
    hyperparam_id: 38,  // optimizer
    selected_value: 'adam'
  },
  {
    request_hyperparam_id: 31,
    request_model_id: 6,
    hyperparam_id: 39,  // loss
    selected_value: 'categorical_crossentropy'
  }
];

// Mise à jour de la table TrainingRequest (suppression de model_id et hyperparam_id)
export const trainingRequests = [
  {
    request_id: 1,
    user_id: 2,
    dataset_id: 1,
    cross_validation: true,
    optimization: false,
    status: 'pending',
    created_at: '2023-06-01T10:00:00Z'
  },
  {
    request_id: 2,
    user_id: 2,
    dataset_id: 2,
    cross_validation: false,
    optimization: true,
    status: 'accepted',
    created_at: '2023-06-05T14:30:00Z'
  },
  {
    request_id: 3,
    user_id: 3,
    dataset_id: 3,
    cross_validation: true,
    optimization: true,
    status: 'payment_required',
    created_at: '2023-06-10T09:15:00Z'
  },
  {
    request_id: 4,
    user_id: 2, // John Doe
    dataset_id: 1,
    cross_validation: true,
    optimization: false,
    status: 'termine', // IMPORTANT: doit être 'termine'
    created_at: '2023-07-03T09:15:00Z'
  }
];
// Table: Payment
export const payments = [
  {
    payment_id: 1,
    request_id: 3,
    amount: 75.00,
    status: 'pending',
    created_at: '2023-06-12T11:20:00Z'
  }
];

// Table: TrainingResult
export const trainingResults = [
  {
    result_id: 1,
    request_id: 2,
    metrics: {
      accuracy: 0.92,
      loss: 0.18,
      f1_score: 0.91
    },
    trained_model_path: '/models/user1/mlp_regression_boston_housing.h5',
    created_at: '2023-06-08T16:45:00Z'
  },
  {
    result_id: 2,
    request_id: 4, // DOIT correspondre au request_id ci-dessus
    metrics: {
      accuracy: 0.95,
      loss: 0.12,
      f1_score: 0.94
    },
    trained_model_path: '/models/user2/model_4.h5',
    created_at: '2023-07-03T11:30:00Z'
  }
];

// Table: Notification
export const notifications = [
  {
    notification_id: 1,
    user_id: 2,
    request_id: 2,
    type: 'request_accepted',
    message: 'Votre demande d\'entraînement a été acceptée et est en cours de traitement.',
    is_read: true,
    created_at: '2023-06-06T08:30:00Z'
  },
  {
    notification_id: 2,
    user_id: 2,
    request_id: 2,
    type: 'training_completed',
    message: 'L\'entraînement de votre modèle est terminé. Vous pouvez maintenant télécharger les résultats.',
    is_read: true,
    created_at: '2023-06-08T17:00:00Z'
  },
  {
    notification_id: 3,
    user_id: 3,
    request_id: 3,
    type: 'payment_required',
    message: 'Un paiement de 75.00€ est requis pour traiter votre demande d\'entraînement.',
    is_read: false,
    created_at: '2023-06-12T11:25:00Z'
  }
];

export const db = {
  // Fonctions pour les utilisateurs
  findUserByEmail: (email) => {
    return users.find(user => user.email === email);
  },
  
  findUserById: (id) => {
    return users.find(user => user.user_id === id);
  },
  
  authenticateUser: (email, password) => {
    const user = users.find(u => u.email === email);
    if (!user) return null;
    if (user.password === password) return user;
    return null;
  },
  
  emailExists: (email) => {
    return users.some(u => u.email === email);
  },
  
  createUser: (userData) => {
    const newUser = {
      user_id: users.length + 1,
      ...userData,
      created_at: new Date().toISOString()
    };
    users.push(newUser);
    return newUser;
  },
  
  generateUsername: (nom, prenom) => {
    return `${prenom.toLowerCase()}.${nom.toLowerCase()}`.replace(/\s/g, '');
  },
  
  // Fonctions pour les modèles
  getModels: () => {
    return models;
  },
  
  getModelById: (id) => {
    return models.find(model => model.model_id === id);
  },
  
  getModelsByTaskType: (taskType) => {
    return models.filter(model => model.task_type === taskType);
  },
  
  // Fonctions pour les hyperparamètres
  getHyperparametersByModelId: (modelId) => {
    return hyperparameters.filter(hyper => hyper.model_id === modelId);
  },
  
  // Fonctions pour les datasets
  getDatasetsByUserId: (userId) => {
    return datasets.filter(dataset => dataset.user_id === userId);
  },
  
  getDatasetById: (id) => {
    return datasets.find(dataset => dataset.dataset_id === id);
  },
  
  // Fonctions pour les demandes d'entraînement
  getTrainingRequests: () => {
    return trainingRequests;
  },
  
  getTrainingRequestById: (id) => {
    return trainingRequests.find(request => request.request_id === id);
  },
  
  getTrainingRequestsByUserId: (userId) => {
    return trainingRequests.filter(request => request.user_id === userId);
  },
  
  createTrainingRequest: (requestData) => {
    const newRequest = {
      request_id: trainingRequests.length + 1,
      ...requestData,
      status: 'pending',
      created_at: new Date().toISOString()
    };
    trainingRequests.push(newRequest);
    return newRequest;
  },
  
  updateTrainingRequest: (id, updatedData) => {
    const index = trainingRequests.findIndex(request => request.request_id === id);
    if (index !== -1) {
      trainingRequests[index] = { ...trainingRequests[index], ...updatedData };
      return trainingRequests[index];
    }
    return null;
  },
  
  // Fonctions pour les résultats d'entraînement
  getTrainingResultsByRequestId: (requestId) => {
    return trainingResults.filter(result => result.request_id === requestId);
  },
  
  createTrainingResult: (resultData) => {
    const newResult = {
      result_id: trainingResults.length + 1,
      ...resultData,
      created_at: new Date().toISOString()
    };
    trainingResults.push(newResult);
    return newResult;
  },
  
  // Fonctions pour les paiements
  getPaymentsByRequestId: (requestId) => {
    return payments.filter(payment => payment.request_id === requestId);
  },
  
  createPayment: (paymentData) => {
    const newPayment = {
      payment_id: payments.length + 1,
      ...paymentData,
      status: 'pending',
      created_at: new Date().toISOString()
    };
    payments.push(newPayment);
    return newPayment;
  },
  
  updatePayment: (id, updatedData) => {
    const index = payments.findIndex(payment => payment.payment_id === id);
    if (index !== -1) {
      payments[index] = { ...payments[index], ...updatedData };
      return payments[index];
    }
    return null;
  },
  
  // Fonctions pour les notifications
  getNotificationsByUserId: (userId) => {
    return notifications.filter(notification => notification.user_id === userId);
  },
  
  getUnreadNotificationsByUserId: (userId) => {
    return notifications.filter(notification => 
      notification.user_id === userId && !notification.is_read
    );
  },
  
  createNotification: (notificationData) => {
    const newNotification = {
      notification_id: notifications.length + 1,
      ...notificationData,
      is_read: false,
      created_at: new Date().toISOString()
    };
    notifications.push(newNotification);
    return newNotification;
  },
  
  markNotificationAsRead: (id) => {
    const index = notifications.findIndex(notification => notification.notification_id === id);
    if (index !== -1) {
      notifications[index].is_read = true;
      return notifications[index];
    }
    return null;
  },
  
  // Nouvelles fonctions pour RequestModels
  getRequestModels: () => {
    return requestModels;
  },
  
  getRequestModelsByRequestId: (requestId) => {
    return requestModels.filter(rm => rm.request_id === requestId);
  },
  
  addRequestModel: (requestData) => {
    const newRequestModel = {
      request_model_id: requestModels.length + 1,
      ...requestData
    };
    requestModels.push(newRequestModel);
    return newRequestModel;
  },
  
  // Nouvelles fonctions pour RequestHyperparameters
  getRequestHyperparameters: () => {
    return requestHyperparameters;
  },
  
  getRequestHyperparametersByRequestModelId: (requestModelId) => {
    return requestHyperparameters.filter(rh => rh.request_model_id === requestModelId);
  },
  
  addRequestHyperparameter: (hyperparamData) => {
    const newRequestHyperparam = {
      request_hyperparam_id: requestHyperparameters.length + 1,
      ...hyperparamData
    };
    requestHyperparameters.push(newRequestHyperparam);
    return newRequestHyperparam;
  },
  
  // Fonction pour obtenir les détails complets d'une demande avec ses modèles et hyperparamètres
  getDetailedRequestById: (requestId) => {
    const request = trainingRequests.find(r => r.request_id === requestId);
    if (!request) return null;
    
    const user = db.findUserById(request.user_id);
    const dataset = db.getDatasetById(request.dataset_id);
    const requestModelsList = db.getRequestModelsByRequestId(requestId);
    
    // Pour chaque modèle dans la demande, récupérer les détails et les hyperparamètres
    const detailedModels = requestModelsList.map(rm => {
      const model = db.getModelById(rm.model_id);
      const hyperparams = rm.use_default_hyperparams 
        ? []  // Si on utilise les défauts, pas besoin de récupérer les hyperparamètres personnalisés
        : db.getRequestHyperparametersByRequestModelId(rm.request_model_id);
      
      // Pour les hyperparamètres personnalisés, ajouter les détails
      const detailedHyperparams = hyperparams.map(rh => {
        const hyperparam = hyperparameters.find(h => h.hyperparam_id === rh.hyperparam_id);
        return {
          ...rh,
          hyperparam_name: hyperparam ? hyperparam.name : 'Inconnu',
          possible_values: hyperparam ? hyperparam.value : ''
        };
      });
      
      return {
        ...rm,
        model,
        hyperparameters: detailedHyperparams
      };
    });
    
    return {
      ...request,
      user,
      dataset,
      models: detailedModels
    };
  },
  
  // Fonction pour ajouter des données de test
  addTestData: () => {
    // Ajouter des notifications pour l'utilisateur 2
    notifications.push(
      {
        notification_id: 4,
        user_id: 2,
        request_id: null,
        type: 'info',
        message: 'Bienvenue sur la plateforme ! Vous pouvez maintenant soumettre vos demandes d\'entraînement.',
        is_read: false,
        created_at: '2023-07-01T10:00:00Z'
      },
      {
        notification_id: 5,
        user_id: 2,
        request_id: null,
        type: 'info',
        message: 'Nouveaux modèles disponibles : CNN pour la classification et la régression.',
        is_read: true,
        created_at: '2023-07-02T14:30:00Z'
      }
    );
    
    // Ajouter une demande d'entraînement pour l'utilisateur 2
    trainingRequests.push(
      {
        request_id: 4,
        user_id: 2,
        dataset_id: 1,
        cross_validation: true,
        optimization: false,
        status: 'pending',
        created_at: '2023-07-03T09:15:00Z'
      }
    );
    
    // Ajouter les modèles associés à cette demande
    requestModels.push(
      {
        request_model_id: 7,
        request_id: 4,
        model_id: 1,  // SLP Classification
        use_default_hyperparams: true
      },
      {
        request_model_id: 8,
        request_id: 4,
        model_id: 3,  // MLP Classification
        use_default_hyperparams: false
      }
    );
    
    // Ajouter des hyperparamètres personnalisés pour le modèle MLP
    requestHyperparameters.push(
      {
        request_hyperparam_id: 32,
        request_model_id: 8,
        hyperparam_id: 14,  // nbr_epochs
        selected_value: '100'
      },
      {
        request_hyperparam_id: 33,
        request_model_id: 8,
        hyperparam_id: 15,  // batch_size
        selected_value: '32'
      },
      {
        request_hyperparam_id: 34,
        request_model_id: 8,
        hyperparam_id: 16,  // n_layers
        selected_value: '2'
      },
      {
        request_hyperparam_id: 35,
        request_model_id: 8,
        hyperparam_id: 17,  // nbr_neurons_per_layer
        selected_value: '64,32'
      },
      {
        request_hyperparam_id: 36,
        request_model_id: 8,
        hyperparam_id: 18,  // activation
        selected_value: 'relu'
      },
      {
        request_hyperparam_id: 37,
        request_model_id: 8,
        hyperparam_id: 19,  // optimizer
        selected_value: 'adam'
      },
      {
        request_hyperparam_id: 38,
        request_model_id: 8,
        hyperparam_id: 20,  // loss
        selected_value: 'categorical_crossentropy'
      }
    );
  }
};

// Appeler la fonction pour ajouter les données de test
db.addTestData();

// Export des données pour référence
export const dbData = {
  users,
  models,
  hyperparameters,
  datasets,
  preprocessing,
  trainingRequests,
  trainingResults,
  payments,
  notifications,
  requestModels,
  requestHyperparameters
};

db.users = users;
db.models = models;
db.hyperparameters = hyperparameters;
db.datasets = datasets;
db.preprocessing = preprocessing;
db.trainingRequests = trainingRequests;
db.trainingResults = trainingResults;
db.payments = payments;
db.notifications = notifications;
db.requestModels = requestModels;
db.requestHyperparameters = requestHyperparameters;