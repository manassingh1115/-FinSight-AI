
import numpy as np

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    log_loss
)


class EvaluationService:

    @staticmethod
    def safe_number(value):

        value = float(value)

        if not np.isfinite(value):
            return None

        return round(value, 6)

    # =====================================
    # REGRESSION METRICS
    # =====================================

    def evaluate_regression(
        self,
        y_true,
        y_pred
    ):

        y_true = np.asarray(y_true, dtype=float)
        y_pred = np.asarray(y_pred, dtype=float)

        mse = mean_squared_error(
            y_true, y_pred
        )

        return {
            "mae": self.safe_number(
                mean_absolute_error(
                    y_true, y_pred
                )
            ),

            "mse": self.safe_number(mse),

            "rmse": self.safe_number(
                np.sqrt(mse)
            ),

            "r2": (
                self.safe_number(
                    r2_score(y_true, y_pred)
                )
                if len(y_true) > 1
                and np.var(y_true) > 0
                else None
            ),

            "directional_accuracy": (
                self.safe_number(
                    np.mean(
                        (y_true > 0)
                        == (y_pred > 0)
                    )
                )
            ),

            "mean_actual_return": (
                self.safe_number(
                    np.mean(y_true)
                )
            ),

            "mean_predicted_return": (
                self.safe_number(
                    np.mean(y_pred)
                )
            ),

            "total_predictions": len(y_true)
        }

    # =====================================
    # CLASSIFICATION METRICS
    # =====================================

    def evaluate_classification(
        self,
        y_true,
        y_pred,
        probabilities=None
    ):

        y_true = np.asarray(y_true, dtype=int)
        y_pred = np.asarray(y_pred, dtype=int)

        matrix = confusion_matrix(
            y_true,
            y_pred,
            labels=[0, 1]
        )

        tn, fp, fn, tp = matrix.ravel()

        result = {

            "accuracy": self.safe_number(
                accuracy_score(
                    y_true, y_pred
                )
            ),

            "balanced_accuracy": (
                self.safe_number(
                    balanced_accuracy_score(
                        y_true, y_pred
                    )
                )
            ),

            "precision": self.safe_number(
                precision_score(
                    y_true,
                    y_pred,
                    zero_division=0
                )
            ),

            "recall": self.safe_number(
                recall_score(
                    y_true,
                    y_pred,
                    zero_division=0
                )
            ),

            "f1_score": self.safe_number(
                f1_score(
                    y_true,
                    y_pred,
                    zero_division=0
                )
            ),

            "roc_auc": None,

            "log_loss": None,

            "confusion_matrix": (
                matrix.tolist()
            ),

            "true_negative": int(tn),

            "false_positive": int(fp),

            "false_negative": int(fn),

            "true_positive": int(tp),

            "total_predictions": len(y_true)
        }

        if probabilities is not None:

            probabilities = np.asarray(
                probabilities,
                dtype=float
            )

            if (
                not np.isfinite(
                    probabilities
                ).all()
                or (probabilities < 0).any()
                or (probabilities > 1).any()
            ):

                raise ValueError(
                    "Invalid probabilities"
                )

            if len(np.unique(y_true)) == 2:

                result["roc_auc"] = (
                    self.safe_number(
                        roc_auc_score(
                            y_true,
                            probabilities
                        )
                    )
                )

            result["log_loss"] = (
                self.safe_number(
                    log_loss(
                        y_true,
                        probabilities,
                        labels=[0, 1]
                    )
                )
            )

        return result


evaluation_service = EvaluationService()
