# app/services/__init__.py
"""
Services métier (orchestration de la logique applicative).
Expose les fonctions clés pour réutilisation dans routes & tasks.
"""

from .preprocessing_service import (
    stage_update_plan,
    get_plan_from_cache,
    clear_plan_from_cache,
    apply_plan_and_persist,
)

from .analysis_service import (
    compute_info_dataset,
    estimate_training_analysis_for_request_model,
)

from .training_service import (
    build_param_config_for_request_model,
    train_request_model,
)
