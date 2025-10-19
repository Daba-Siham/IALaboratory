# app/services/pricing_service.py
from app.config import COST_PER_SEC

def estimate_cost_from_request(request_analysis):
    if not request_analysis or not request_analysis.estimated_time_sec:
        return 0.0
    return round(request_analysis.estimated_time_sec * COST_PER_SEC, 2)  # arrondi à 2 décimales
