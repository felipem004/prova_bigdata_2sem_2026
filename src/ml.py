"""
Estágio ml — Machine Learning com scikit-learn.

Treina um DecisionTreeClassifier para prever conversão (purchase),
usando as features price, price_ratio e user_bucket.

Configuração fixada para reprodutibilidade:
  - features: price, price_ratio, user_bucket (nesta ordem)
  - rótulo:   converteu
  - split:    test_size=0.3, random_state=42, shuffle=True
  - modelo:   DecisionTreeClassifier(random_state=42)
  - métrica:  acurácia no conjunto de teste, round(x, 4)

Saída: ml_metrics.json — {"accuracy": <float>}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score


FEATURES = ["price", "price_ratio", "user_bucket"]
LABEL    = "converteu"


def train_and_evaluate(input_path: Path) -> float:
    """Treina o modelo e retorna a acurácia no conjunto de teste."""
    df = pd.read_parquet(input_path)

    X = df[FEATURES].values
    y = df[LABEL].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, shuffle=True
    )

    model = DecisionTreeClassifier(random_state=42)
    model.fit(X_train, y_train)

    y_pred   = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    return round(float(accuracy), 4)


def main() -> None:
    parser = argparse.ArgumentParser(description="ml decision tree classifier")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    accuracy = train_and_evaluate(Path(args.input))
    result   = {"accuracy": accuracy}

    with output_path.open("w", encoding="utf-8") as fh:
        json.dump(result, fh, sort_keys=True)


if __name__ == "__main__":
    main()
