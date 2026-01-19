from flask import Flask, request, jsonify
from flask_cors import CORS

from model import DISEASES, predict, warmup_all_models

import os


app = Flask(__name__)
CORS(app)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/predict")
def predict_route():
    payload = request.get_json(silent=True) or {}
    disease = (payload.get("disease") or "").strip().lower()
    features = payload.get("features") or {}

    if disease not in DISEASES:
        return (
            jsonify(
                {
                    "error": "Invalid disease",
                    "supported": DISEASES,
                }
            ),
            400,
        )

    try:
        result = predict(disease, features)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    warmup_all_models()
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)
