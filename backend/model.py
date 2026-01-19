import os
import json
from dataclasses import dataclass
from typing import Dict, List, Tuple, Any

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier


DISEASES = ["diabetes", "heart", "kidney", "liver"]


COMMON_FEATURES_NUM = ["age", "height_cm", "weight_kg", "bmi"]
COMMON_FEATURES_CAT = ["gender"]


DISEASE_FEATURES: Dict[str, Dict[str, List[str]]] = {
    "diabetes": {
        "num": [
            *COMMON_FEATURES_NUM,
            "glucose",
            "blood_pressure",
            "insulin",
            "skin_thickness",
            "pregnancies",
        ],
        "cat": [*COMMON_FEATURES_CAT],
    },
    "heart": {
        "num": [
            *COMMON_FEATURES_NUM,
            "resting_bp",
            "cholesterol",
            "max_heart_rate",
            "oldpeak",
        ],
        "cat": [
            *COMMON_FEATURES_CAT,
            "chest_pain_type",
            "fasting_bs",
            "resting_ecg",
            "exercise_angina",
            "st_slope",
        ],
    },
    "kidney": {
        "num": [
            *COMMON_FEATURES_NUM,
            "blood_urea",
            "serum_creatinine",
            "hemoglobin",
            "sodium",
            "potassium",
        ],
        "cat": [
            *COMMON_FEATURES_CAT,
            "hypertension",
            "diabetes_mellitus",
        ],
    },
    "liver": {
        "num": [
            *COMMON_FEATURES_NUM,
            "total_bilirubin",
            "direct_bilirubin",
            "alkaline_phosphatase",
            "alamine_aminotransferase",
            "aspartate_aminotransferase",
            "total_proteins",
            "albumin",
            "ag_ratio",
        ],
        "cat": [*COMMON_FEATURES_CAT],
    },
}


DATASET_PATHS = {
    "diabetes": os.path.join("datasets", "diabetes.csv"),
    "heart": os.path.join("datasets", "heart.csv"),
    "kidney": os.path.join("datasets", "kidney.csv"),
    "liver": os.path.join("datasets", "liver.csv"),
}


MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")


@dataclass
class ModelArtifact:
    disease: str
    model_name: str
    pipeline: Pipeline
    feature_names: List[str]
    top_features: List[str]


def _ensure_dirs() -> None:
    os.makedirs(MODEL_DIR, exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), "datasets"), exist_ok=True)


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _risk_level(prob_pos: float) -> str:
    conf = prob_pos * 100.0
    if conf < 30.0:
        return "Low"
    if conf <= 70.0:
        return "Medium"
    return "High"


def _recommendation(disease: str, risk: str) -> str:
    base = {
        "diabetes": {
            "Low": "Maintain a balanced diet and regular physical activity.",
            "Medium": "Reduce refined carbs, exercise regularly, and monitor blood glucose.",
            "High": "Consult a doctor soon, follow a low-sugar diet, exercise, and monitor glucose daily.",
        },
        "heart": {
            "Low": "Continue heart-healthy habits: exercise, balanced diet, and regular checkups.",
            "Medium": "Limit salt and saturated fats, increase aerobic activity, and monitor blood pressure.",
            "High": "Seek medical guidance promptly; manage BP/cholesterol and avoid smoking.",
        },
        "kidney": {
            "Low": "Stay hydrated, keep blood pressure under control, and avoid unnecessary NSAIDs.",
            "Medium": "Limit sodium, monitor kidney labs, and control diabetes/blood pressure.",
            "High": "Consult a nephrologist; strict BP/diabetes control and dietary adjustments are recommended.",
        },
        "liver": {
            "Low": "Maintain healthy weight and avoid excessive alcohol.",
            "Medium": "Reduce alcohol, improve diet, and consider liver function testing with a clinician.",
            "High": "Consult a doctor soon; avoid alcohol and review medications and liver tests.",
        },
    }
    return base.get(disease, {}).get(risk, "Follow healthy lifestyle practices and consult a clinician if concerned.")


def _make_preprocessor(num_cols: List[str], cat_cols: List[str]) -> ColumnTransformer:
    num_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    cat_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", num_pipe, num_cols),
            ("cat", cat_pipe, cat_cols),
        ]
    )


def _synthetic_dataset(disease: str, n: int = 1400, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    spec = DISEASE_FEATURES[disease]
    num_cols = spec["num"]
    cat_cols = spec["cat"]

    age = rng.integers(18, 86, size=n)
    height = rng.normal(168, 10, size=n).clip(140, 200)
    weight = rng.normal(74, 16, size=n).clip(40, 140)
    bmi = (weight / ((height / 100.0) ** 2)).clip(14, 45)

    df = pd.DataFrame({
        "age": age,
        "height_cm": height,
        "weight_kg": weight,
        "bmi": bmi,
    })

    genders = rng.choice(["Male", "Female"], size=n, p=[0.52, 0.48])
    df["gender"] = genders

    def add_noise(scale: float = 1.0) -> np.ndarray:
        return rng.normal(0, scale, size=n)

    if disease == "diabetes":
        df["glucose"] = (90 + 1.1 * bmi + 0.35 * age + add_noise(12)).clip(60, 250)
        df["blood_pressure"] = (70 + 0.25 * age + add_noise(10)).clip(40, 140)
        df["insulin"] = (80 + 0.6 * df["glucose"] + add_noise(35)).clip(10, 900)
        df["skin_thickness"] = (15 + 0.35 * bmi + add_noise(6)).clip(5, 60)
        df["pregnancies"] = rng.integers(0, 11, size=n)
        z = (
            -11.0
            + 0.05 * df["glucose"]
            + 0.06 * df["bmi"]
            + 0.02 * df["age"]
            + 0.01 * df["insulin"]
            + 0.02 * df["pregnancies"]
        )

    elif disease == "heart":
        df["resting_bp"] = (110 + 0.35 * age + add_noise(14)).clip(80, 200)
        df["cholesterol"] = (160 + 0.8 * age + 0.7 * bmi + add_noise(30)).clip(100, 420)
        df["max_heart_rate"] = (205 - 0.75 * age + add_noise(10)).clip(60, 210)
        df["oldpeak"] = (0.5 + 0.02 * age + add_noise(0.8)).clip(0, 7)
        df["chest_pain_type"] = rng.choice(["TA", "ATA", "NAP", "ASY"], size=n, p=[0.05, 0.25, 0.35, 0.35])
        df["fasting_bs"] = rng.choice(["0", "1"], size=n, p=[0.7, 0.3])
        df["resting_ecg"] = rng.choice(["Normal", "ST", "LVH"], size=n, p=[0.55, 0.25, 0.2])
        df["exercise_angina"] = rng.choice(["N", "Y"], size=n, p=[0.7, 0.3])
        df["st_slope"] = rng.choice(["Up", "Flat", "Down"], size=n, p=[0.45, 0.45, 0.1])
        z = (
            -7.5
            + 0.03 * df["age"]
            + 0.02 * df["cholesterol"]
            + 0.02 * df["resting_bp"]
            + 0.9 * (df["exercise_angina"] == "Y").astype(float)
            + 0.6 * (df["chest_pain_type"] == "ASY").astype(float)
            + 0.25 * df["oldpeak"]
            - 0.02 * df["max_heart_rate"]
        )

    elif disease == "kidney":
        df["blood_urea"] = (18 + 0.3 * age + 0.25 * bmi + add_noise(8)).clip(5, 160)
        df["serum_creatinine"] = (0.7 + 0.01 * age + 0.02 * bmi + add_noise(0.25)).clip(0.3, 8)
        df["hemoglobin"] = (14.5 - 0.015 * age - 0.03 * bmi + add_noise(1.2)).clip(6, 18)
        df["sodium"] = (140 + add_noise(3)).clip(125, 155)
        df["potassium"] = (4.2 + add_noise(0.35)).clip(2.6, 6.8)
        df["hypertension"] = rng.choice(["no", "yes"], size=n, p=[0.65, 0.35])
        df["diabetes_mellitus"] = rng.choice(["no", "yes"], size=n, p=[0.72, 0.28])
        z = (
            -6.8
            + 0.03 * df["age"]
            + 0.06 * df["blood_urea"]
            + 0.8 * df["serum_creatinine"]
            - 0.25 * df["hemoglobin"]
            + 0.7 * (df["hypertension"] == "yes").astype(float)
            + 0.6 * (df["diabetes_mellitus"] == "yes").astype(float)
        )

    else:
        df["total_bilirubin"] = (0.8 + 0.015 * age + add_noise(0.4)).clip(0.1, 15)
        df["direct_bilirubin"] = (0.2 + 0.35 * df["total_bilirubin"] + add_noise(0.2)).clip(0.0, 10)
        df["alkaline_phosphatase"] = (80 + 0.9 * age + add_noise(35)).clip(40, 450)
        df["alamine_aminotransferase"] = (25 + 0.15 * age + 0.25 * bmi + add_noise(18)).clip(5, 600)
        df["aspartate_aminotransferase"] = (22 + 0.12 * age + 0.22 * bmi + add_noise(16)).clip(5, 700)
        df["total_proteins"] = (6.8 - 0.006 * age + add_noise(0.4)).clip(4.0, 9.0)
        df["albumin"] = (4.1 - 0.007 * age + add_noise(0.3)).clip(2.0, 5.5)
        df["ag_ratio"] = (1.1 + add_noise(0.25)).clip(0.3, 2.5)
        z = (
            -6.2
            + 0.22 * df["total_bilirubin"]
            + 0.15 * df["direct_bilirubin"]
            + 0.006 * df["alkaline_phosphatase"]
            + 0.004 * df["alamine_aminotransferase"]
            + 0.004 * df["aspartate_aminotransferase"]
            - 0.35 * df["albumin"]
        )

    p = _sigmoid(z)
    y = (rng.random(n) < p).astype(int)

    df["target"] = y

    for c in [*num_cols, *cat_cols]:
        if c not in df.columns:
            df[c] = np.nan

    feature_cols = [*num_cols, *cat_cols]
    miss_mask = rng.random((df.shape[0], len(feature_cols))) < 0.03
    df.loc[:, feature_cols] = df.loc[:, feature_cols].mask(miss_mask)

    cols = [*num_cols, *cat_cols, "target"]
    df = df[cols]
    return df


def load_dataset(disease: str) -> pd.DataFrame:
    _ensure_dirs()

    rel = DATASET_PATHS[disease]
    abs_path = os.path.join(os.path.dirname(__file__), rel)
    if os.path.exists(abs_path):
        df = pd.read_csv(abs_path)
        if "target" not in df.columns:
            raise ValueError(f"Dataset for {disease} must include a 'target' column")

        df["target"] = pd.to_numeric(df["target"], errors="coerce")
        df = df.dropna(subset=["target"]).copy()
        df["target"] = df["target"].astype(int)
        df.to_csv(abs_path, index=False)
        return df

    df = _synthetic_dataset(disease)
    df.to_csv(abs_path, index=False)
    return df


def _build_models(random_state: int = 42) -> Dict[str, Any]:
    return {
        "Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced"),
        "Random Forest": RandomForestClassifier(
            n_estimators=400,
            random_state=random_state,
            class_weight="balanced",
        ),
        "SVM": SVC(kernel="rbf", probability=True, class_weight="balanced"),
        "Decision Tree": DecisionTreeClassifier(
            random_state=random_state,
            class_weight="balanced",
            max_depth=6,
        ),
        "KNN": KNeighborsClassifier(n_neighbors=13),
    }


def _get_feature_names(preprocessor: ColumnTransformer, num_cols: List[str], cat_cols: List[str]) -> List[str]:
    feature_names: List[str] = []
    feature_names.extend(num_cols)

    if len(cat_cols) > 0:
        ohe = preprocessor.named_transformers_["cat"].named_steps["onehot"]
        ohe_names = ohe.get_feature_names_out(cat_cols).tolist()
        feature_names.extend(ohe_names)

    return feature_names


def _top_features_for_pipeline(
    pipeline: Pipeline,
    X: pd.DataFrame,
    y: pd.Series,
    feature_names: List[str],
    top_k: int = 5,
) -> List[str]:
    clf = pipeline.named_steps["clf"]

    def to_top(importances: np.ndarray) -> List[str]:
        importances = np.nan_to_num(importances, nan=0.0)
        idx = np.argsort(np.abs(importances))[::-1][:top_k]
        return [feature_names[i] for i in idx]

    if hasattr(clf, "feature_importances_"):
        return to_top(getattr(clf, "feature_importances_"))

    if hasattr(clf, "coef_"):
        coef = getattr(clf, "coef_")
        if coef.ndim == 2:
            coef = coef[0]
        return to_top(np.asarray(coef))

    try:
        res = permutation_importance(
            pipeline,
            X,
            y,
            n_repeats=10,
            random_state=42,
            scoring="accuracy",
        )
        return to_top(res.importances_mean)
    except Exception:
        return feature_names[: min(top_k, len(feature_names))]


def train_best_model_for_disease(disease: str) -> ModelArtifact:
    if disease not in DISEASES:
        raise ValueError(f"Unsupported disease: {disease}")

    df = load_dataset(disease)
    df = df.dropna(subset=["target"]).copy()
    spec = DISEASE_FEATURES[disease]
    num_cols = spec["num"]
    cat_cols = spec["cat"]

    X = df[[*num_cols, *cat_cols]].copy()
    y = pd.to_numeric(df["target"], errors="coerce").dropna().astype(int).copy()

    if len(y) != len(X):
        valid_idx = y.index
        X = X.loc[valid_idx].copy()
        y = y.loc[valid_idx].copy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = _make_preprocessor(num_cols, cat_cols)
    models = _build_models()

    best_name = None
    best_pipeline = None
    best_acc = -1.0

    for name, clf in models.items():
        pipe = Pipeline(steps=[("prep", preprocessor), ("clf", clf)])
        pipe.fit(X_train, y_train)
        pred = pipe.predict(X_test)
        acc = float(accuracy_score(y_test, pred))
        if acc > best_acc:
            best_acc = acc
            best_name = name
            best_pipeline = pipe

    if best_pipeline is None or best_name is None:
        raise RuntimeError(f"Failed to train models for {disease}")

    feature_names = _get_feature_names(best_pipeline.named_steps["prep"], num_cols, cat_cols)
    top_feats = _top_features_for_pipeline(best_pipeline, X_test, y_test, feature_names, top_k=5)

    artifact = ModelArtifact(
        disease=disease,
        model_name=best_name,
        pipeline=best_pipeline,
        feature_names=feature_names,
        top_features=top_feats,
    )
    return artifact


def artifact_path(disease: str) -> str:
    return os.path.join(MODEL_DIR, f"{disease}_best_model.joblib")


def save_artifact(artifact: ModelArtifact) -> None:
    payload = {
        "disease": artifact.disease,
        "model_name": artifact.model_name,
        "pipeline": artifact.pipeline,
        "feature_names": artifact.feature_names,
        "top_features": artifact.top_features,
    }
    joblib.dump(payload, artifact_path(artifact.disease))


def load_or_train_artifact(disease: str) -> ModelArtifact:
    _ensure_dirs()

    path = artifact_path(disease)
    if os.path.exists(path):
        payload = joblib.load(path)
        return ModelArtifact(
            disease=payload["disease"],
            model_name=payload["model_name"],
            pipeline=payload["pipeline"],
            feature_names=payload["feature_names"],
            top_features=payload["top_features"],
        )

    artifact = train_best_model_for_disease(disease)
    save_artifact(artifact)
    return artifact


def predict(disease: str, features: Dict[str, Any]) -> Dict[str, Any]:
    artifact = load_or_train_artifact(disease)

    spec = DISEASE_FEATURES[disease]
    cols = [*spec["num"], *spec["cat"]]

    row = {}
    for c in cols:
        row[c] = features.get(c, None)

    X = pd.DataFrame([row], columns=cols)

    pipe = artifact.pipeline
    clf = pipe.named_steps["clf"]

    prob_pos: float
    if hasattr(pipe, "predict_proba"):
        proba = pipe.predict_proba(X)
        prob_pos = float(proba[0, 1])
    elif hasattr(clf, "decision_function"):
        score = pipe.decision_function(X)
        prob_pos = float(_sigmoid(np.asarray(score)).ravel()[0])
    else:
        pred = int(pipe.predict(X)[0])
        prob_pos = float(pred)

    prediction = "Positive" if prob_pos >= 0.5 else "Negative"
    confidence = round(prob_pos * 100.0, 2)
    risk = _risk_level(prob_pos)

    response = {
        "prediction": prediction,
        "confidence": confidence,
        "risk_level": risk,
        "best_model": artifact.model_name,
        "important_features": artifact.top_features,
        "recommendation": _recommendation(disease, risk),
    }
    return response


def warmup_all_models() -> None:
    for d in DISEASES:
        load_or_train_artifact(d)


if __name__ == "__main__":
    warmup_all_models()
    meta = {}
    for d in DISEASES:
        art = load_or_train_artifact(d)
        meta[d] = {
            "best_model": art.model_name,
            "top_features": art.top_features,
            "artifact": artifact_path(d),
        }
    print(json.dumps(meta, indent=2))
