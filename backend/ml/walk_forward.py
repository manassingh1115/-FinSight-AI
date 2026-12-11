
import json
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score


class WalkForwardService:

    MIN_TRAIN_DATES = 252
    TEST_WINDOW = 60

    def run(self, horizon=5):

        if horizon not in (1, 5, 10):
            raise ValueError("Invalid prediction horizon")

        path = Path(
            "data/processed/labeled_dataset.csv"
        )

        df = pd.read_csv(path)

        target_date = f"target_date_{horizon}d"
        return_col = f"future_return_{horizon}d"
        direction_col = f"future_direction_{horizon}d"

        required = [
            "symbol",
            "date",
            target_date,
            return_col,
            direction_col
        ]

        missing = [
            c for c in required
            if c not in df.columns
        ]

        if missing:
            raise ValueError(
                f"Missing columns: {missing}"
            )

        df["date"] = pd.to_datetime(df["date"])
        df[target_date] = pd.to_datetime(df[target_date])

        df = df.dropna(subset=required)

        df = df.sort_values(
            ["date", "symbol"]
        ).reset_index(drop=True)

        if df.duplicated(["symbol", "date"]).any():
            raise ValueError("Duplicate stock dates")

        excluded = {
            "symbol", "date",
            "open", "high", "low",
            "close", "volume"
        }

        features = [
            c for c in df.select_dtypes(
                include=[np.number]
            ).columns
            if c not in excluded
            and not c.startswith("future_")
            and not c.startswith("target_")
            and not c.startswith("label_")
        ]

        if not features:
            raise ValueError("No features available")

        df[features] = df[features].replace(
            [np.inf, -np.inf], np.nan
        )

        dates = pd.DatetimeIndex(
            df["date"].unique()
        ).sort_values()

        folds = []
        predictions = []

        for start in range(
            self.MIN_TRAIN_DATES,
            len(dates),
            self.TEST_WINDOW
        ):

            test_dates = dates[
                start:start + self.TEST_WINDOW
            ]

            cutoff = test_dates[0]

            # Only use labels that were already
            # observable before the prediction period.

            train = df[
                (df["date"] < cutoff)
                & (df[target_date] < cutoff)
            ]

            test = df[
                df["date"].isin(test_dates)
            ]

            if train.empty or test.empty:
                continue

            y_train = train[direction_col].astype(int)
            y_test = test[direction_col].astype(int)

            if not y_train.isin([0, 1]).all():
                raise ValueError("Invalid training labels")

            if not y_test.isin([0, 1]).all():
                raise ValueError("Invalid test labels")

            if y_train.nunique() < 2:
                continue

            model = Pipeline([
                ("imputer", SimpleImputer(
                    strategy="median"
                )),
                ("scaler", StandardScaler()),
                ("classifier", LogisticRegression(
                    max_iter=2000,
                    random_state=42
                ))
            ])

            model.fit(
                train[features],
                y_train
            )

            predicted = model.predict(
                test[features]
            )

            probabilities = model.predict_proba(
                test[features]
            )[:, 1]

            fold = {
                "fold": len(folds) + 1,
                "train_samples": len(train),
                "test_samples": len(test),
                "test_start": str(test_dates[0].date()),
                "test_end": str(test_dates[-1].date()),
                "accuracy": float(
                    accuracy_score(y_test, predicted)
                ),
                "f1_score": float(
                    f1_score(
                        y_test,
                        predicted,
                        zero_division=0
                    )
                )
            }

            folds.append(fold)

            result = test[
                ["symbol", "date", target_date,
                 return_col, direction_col]
            ].copy()

            result["prediction"] = predicted
            result["upward_probability"] = probabilities
            result["fold"] = fold["fold"]

            predictions.append(result)

            print(
                f"Fold {fold['fold']} | "
                f"Train: {len(train)} | "
                f"Test: {len(test)} | "
                f"Accuracy: {fold['accuracy']:.4f}"
            )

        if not predictions:
            raise ValueError(
                "No valid walk-forward folds"
            )

        results = pd.concat(
            predictions,
            ignore_index=True
        )

        output_dir = Path("ml_models")
        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        prediction_path = (
            output_dir
            / f"walk_forward_predictions_{horizon}d.csv"
        )

        results.to_csv(
            prediction_path,
            index=False
        )

        report = {
            "status": "completed",
            "model": "logistic_regression",
            "horizon": horizon,
            "total_folds": len(folds),
            "total_predictions": len(results),
            "feature_count": len(features),
            "feature_columns": features,
            "overall_accuracy": float(
                accuracy_score(
                    results[direction_col],
                    results["prediction"]
                )
            ),
            "overall_f1": float(
                f1_score(
                    results[direction_col],
                    results["prediction"],
                    zero_division=0
                )
            ),
            "folds": folds
        }

        report_path = (
            output_dir
            / f"walk_forward_metrics_{horizon}d.json"
        )

        report_path.write_text(
            json.dumps(report, indent=4),
            encoding="utf-8"
        )

        print("\nWALK-FORWARD VALIDATION COMPLETED")
        print(json.dumps(report, indent=4))

        return report


walk_forward_service = WalkForwardService()


if __name__ == "__main__":
    walk_forward_service.run(5)
