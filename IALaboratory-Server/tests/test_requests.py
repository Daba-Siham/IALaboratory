# tests/test_requests.py
import io
import pandas as pd

def test_create_training_request_flow(client, register_and_login, make_csv_bytes, auth_header):
    access, _ = register_and_login()

    # 1) upload dataset
    df = pd.DataFrame({"x1": [1, 2, 3, 4], "x2": [0.1, 0.2, 0.3, 0.4], "y": [0, 1, 0, 1]})
    data = {
        "file": (io.BytesIO(make_csv_bytes(df)), "tiny.csv"),
        "target_col": (None, "y"),
        # ajoute d'autres champs si nécessaires (name, description…)
    }
    r = client.post("/datasets/upload", content_type="multipart/form-data", data=data, headers=auth_header(access))
    assert r.status_code in (200, 201), r.data
    payload = r.get_json()
    dataset_id = payload["dataset_id"]

    # 2) optionnel: stage + apply preprocess plan
    plan = {
        "remove_columns": [],
        "convert_numeric": True,
        "handle_nulls": "mean",
        "encoding": "onehot",
        "outlier_method": "none",
        "oversampling": None,
    }
    r = client.post(f"/datasets/{dataset_id}/preprocess/stage", json=plan, headers=auth_header(access))
    assert r.status_code in (200, 201)

    r = client.post(f"/datasets/{dataset_id}/preprocess/apply", json={}, headers=auth_header(access))
    assert r.status_code in (200, 201)

    # 3) create training request
    req = {
        "dataset_id": dataset_id,
        "task_type": "classification",
        "model_name": "MLP",     # doit correspondre à dl.registry
        "use_cv": False,
        "optimization_method": "none",
        "hyperparameters": {},   # optionnel
    }
    r = client.post("/requests", json=req, headers=auth_header(access))
    assert r.status_code in (200, 201), r.data
    training_request = r.get_json()
    assert "request_id" in training_request
