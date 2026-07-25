# Step 8: ML model wrappers — RandomForest, XGBoost, and Ensemble predictor
import os
import pickle
import logging
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, classification_report
from xgboost import XGBClassifier

logger = logging.getLogger(__name__)

MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
os.makedirs(MODELS_DIR, exist_ok=True)


class RandomForestPredictor:
    """Random Forest classifier for stock direction prediction."""

    def __init__(self):
        self.model = RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        )
        self.name = "random_forest"

    def train(self, X: np.ndarray, y: np.ndarray) -> dict:
        """Train the model and return metrics."""
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        self.model.fit(X_train, y_train)
        y_pred = self.model.predict(X_test)

        accuracy = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, zero_division=0)

        return {
            "model": self.name,
            "accuracy": round(accuracy, 4),
            "f1_score": round(f1, 4),
            "train_size": len(X_train),
            "test_size": len(X_test),
        }

    def predict(self, X: np.ndarray) -> tuple[str, float]:
        """Predict BUY/SELL signal with confidence."""
        prediction = self.model.predict(X[-1:])[0]
        proba = self.model.predict_proba(X[-1:])[0]

        signal = "BUY" if prediction == 1 else "SELL"
        confidence = max(proba) * 100

        return signal, confidence

    def save(self, ticker: str):
        """Save model to disk."""
        path = os.path.join(MODELS_DIR, f"{ticker}_rf.pkl")
        with open(path, "wb") as f:
            pickle.dump(self.model, f)

    def load(self, ticker: str) -> bool:
        """Load model from disk. Returns True if successful."""
        path = os.path.join(MODELS_DIR, f"{ticker}_rf.pkl")
        if os.path.exists(path):
            with open(path, "rb") as f:
                self.model = pickle.load(f)
            return True
        return False


class XGBoostPredictor:
    """XGBoost classifier for stock direction prediction."""

    def __init__(self):
        self.model = XGBClassifier(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            use_label_encoder=False,
            eval_metric="logloss",
            verbosity=0,
        )
        self.name = "xgboost"

    def train(self, X: np.ndarray, y: np.ndarray) -> dict:
        """Train the model and return metrics."""
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        self.model.fit(X_train, y_train)
        y_pred = self.model.predict(X_test)

        accuracy = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, zero_division=0)

        return {
            "model": self.name,
            "accuracy": round(accuracy, 4),
            "f1_score": round(f1, 4),
            "train_size": len(X_train),
            "test_size": len(X_test),
        }

    def predict(self, X: np.ndarray) -> tuple[str, float]:
        """Predict BUY/SELL signal with confidence."""
        prediction = self.model.predict(X[-1:])[0]
        proba = self.model.predict_proba(X[-1:])[0]

        signal = "BUY" if prediction == 1 else "SELL"
        confidence = max(proba) * 100

        return signal, confidence

    def save(self, ticker: str):
        """Save model to disk."""
        path = os.path.join(MODELS_DIR, f"{ticker}_xgb.pkl")
        with open(path, "wb") as f:
            pickle.dump(self.model, f)

    def load(self, ticker: str) -> bool:
        """Load model from disk. Returns True if successful."""
        path = os.path.join(MODELS_DIR, f"{ticker}_xgb.pkl")
        if os.path.exists(path):
            with open(path, "rb") as f:
                self.model = pickle.load(f)
            return True
        return False


class EnsemblePredictor:
    """
    Ensemble of RandomForest + XGBoost using soft voting.
    Combines predictions from both models for more robust signals.
    """

    def __init__(self):
        self.rf = RandomForestPredictor()
        self.xgb = XGBoostPredictor()
        self.name = "ensemble"

    def train(self, X: np.ndarray, y: np.ndarray) -> dict:
        """Train both models and return combined metrics."""
        rf_metrics = self.rf.train(X, y)
        xgb_metrics = self.xgb.train(X, y)

        # Combined accuracy (average of both models)
        return {
            "model": "ensemble",
            "rf_accuracy": rf_metrics["accuracy"],
            "rf_f1": rf_metrics["f1_score"],
            "xgb_accuracy": xgb_metrics["accuracy"],
            "xgb_f1": xgb_metrics["f1_score"],
            "avg_accuracy": round(
                (rf_metrics["accuracy"] + xgb_metrics["accuracy"]) / 2, 4
            ),
            "avg_f1": round(
                (rf_metrics["f1_score"] + xgb_metrics["f1_score"]) / 2, 4
            ),
        }

    def predict(self, X: np.ndarray) -> tuple[str, float]:
        """
        Ensemble prediction using soft voting.
        If both models agree → high confidence.
        If models disagree → HOLD with lower confidence.
        """
        rf_signal, rf_conf = self.rf.predict(X)
        xgb_signal, xgb_conf = self.xgb.predict(X)

        if rf_signal == xgb_signal:
            # Both agree — high confidence
            avg_confidence = (rf_conf + xgb_conf) / 2
            return rf_signal, min(avg_confidence * 1.1, 100)  # Boost confidence
        else:
            # Models disagree — return HOLD
            avg_confidence = (rf_conf + xgb_conf) / 2
            return "HOLD", avg_confidence * 0.8  # Reduce confidence

    def save(self, ticker: str):
        """Save both models to disk."""
        self.rf.save(ticker)
        self.xgb.save(ticker)

    def load(self, ticker: str) -> bool:
        """Load both models from disk."""
        rf_loaded = self.rf.load(ticker)
        xgb_loaded = self.xgb.load(ticker)
        return rf_loaded and xgb_loaded
