"""Train only on consented, verified field observations, with held-out fields and future dates."""

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

if __package__:
    from .features import FEATURES
else:
    from features import FEATURES


def train(csv, cutoff, output):
    data = pd.read_csv(csv)
    data = data[(data.verified == True) & (data.consent == True)].dropna(
        subset=["field", "day", "target"]
    )
    data["day"] = pd.to_datetime(data["day"], errors="raise")
    post = data.day >= pd.Timestamp(cutoff)
    test = data[post]
    fit = data[~post & ~data.field.isin(test.field)]
    if (
        min(len(fit), len(test)) < 20
        or min(fit.field.nunique(), test.field.nunique()) < 2
    ):
        raise ValueError(
            "Mustaqil dalalar va vaqt bo‘yicha ajratilgan tasdiqlangan kuzatuvlar yetarli emas."
        )
    if set(fit.target) != {0, 1} or set(test.target) != {0, 1}:
        raise ValueError(
            "Har ikkala guruhda tasdiqlangan ijobiy va salbiy label kerak."
        )
    model = make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True),
        StandardScaler(),
        LogisticRegression(max_iter=1000),
    )
    model.fit(fit[FEATURES], fit.target)
    pred = model.predict(test[FEATURES])
    prob = model.predict_proba(test[FEATURES])[:, 1]
    report = dict(
        features=FEATURES,
        cutoff=str(cutoff),
        train_fields=int(fit.field.nunique()),
        test_fields=int(test.field.nunique()),
        dataset_sha256=hashlib.sha256(csv.read_bytes()).hexdigest(),
        report=classification_report(
            test.target, pred, output_dict=True, zero_division=0
        ),
        confusion=confusion_matrix(test.target, pred).tolist(),
        roc_auc=roc_auc_score(test.target, prob),
        average_precision=average_precision_score(test.target, prob),
        brier=brier_score_loss(test.target, prob),
    )
    output.mkdir(parents=True, exist_ok=False)
    joblib.dump(model, output / "baseline.joblib")
    (output / "evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv", type=Path)
    p.add_argument("cutoff", type=date.fromisoformat)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    train(a.csv, a.cutoff, a.output)
