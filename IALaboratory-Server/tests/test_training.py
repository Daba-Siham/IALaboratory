# tests/test_training.py
import io
import pandas as pd

def _upload_small_dataset(client, token):
    df = pd.DataFrame({"x1": [1, 2, 3, 4, 5],
                       "x2": [0.1, 0.2, 0.3, 0.4, 0.5],
                       "y":  [0, 1, 0, 1, 0]})
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    data = {"file": (io.BytesIO(csv_bytes), "tiny.csv"), "target_col": (None, "y")}
    r = client.post("/datasets/upload", content_type="multipart/form-data", data=data,
                    headers={"Authorization": f"Bearer {token}"})
    assert r.status_code in (200, 201), r.data
    return r.get_json()["dataset_id"]

def test_start_training_sync(client, register_and_login):
    access, _ = register_and_login()
    dataset_id = _upload_small_dataset(client, access)

    # crée une request
    req = {
        "dataset_id": dataset_id,
        "task_type": "classification",
        "model_name": "SLP",
        "use_cv": False,
        "optimization_method": "none",
        "hyperparameters": {},
    }
    r = client.post("/requests", json=req, headers={"Authorization": f"Bearer {access}"})
    assert r.status_code in (200, 201), r.data
    request_id = r.get_json()["request_id"]

    # lance l'entraînement (en mode TASKS_EAGER, ton service doit exécuter inline)
    r = client.post(f"/training/{request_id}/start", headers={"Authorization": f"Bearer {access}"})
    assert r.status_code in (200, 202), r.data
    data = r.get_json()
    assert data.get("status") in ("queued", "running", "done")

    # récupère le résultat
    r = client.get(f"/training/{request_id}/result", headers={"Authorization": f"Bearer {access}"})
    assert r.status_code == 200, r.data
    result = r.get_json()
    assert "metrics" in result
    assert "model_path" in result  # doit pointer vers storage/models/<...>.h5
