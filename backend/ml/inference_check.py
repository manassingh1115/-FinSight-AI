
import ast
import json
from pathlib import Path


class InferenceReadinessCheck:

    MODEL_DIR = Path("ml_models")
    ML_DIR = Path("backend/ml")

    def check_artifacts(self):

        print("\n===== MODEL ARTIFACTS =====")

        for horizon in [1, 5, 10]:

            print(f"\nHorizon: {horizon} days")

            files = sorted(
                self.MODEL_DIR.glob(f"*_{horizon}d.*")
            )

            for path in files:
                print(path.name)

            preprocessor = (
                self.MODEL_DIR
                / f"preprocessor_{horizon}d.joblib"
            )

            print(
                "Preprocessor available:",
                preprocessor.exists()
            )

    def check_registry(self):

        print("\n===== MODEL REGISTRY =====")

        path = (
            self.MODEL_DIR / "model_registry.json"
        )

        if not path.exists():
            print("ERROR: Model registry missing")
            return False

        registry = json.loads(
            path.read_text(encoding="utf-8")
        )

        print(json.dumps(registry, indent=2))

        return True

    def check_functions(self):

        print("\n===== SERVICE FUNCTIONS =====")

        modules = [
            "feature_engineering",
            "preprocessing",
            "model_evaluation",
            "lstm_sequences",
            "predictor",
            "shap_engine"
        ]

        for module in modules:

            path = self.ML_DIR / f"{module}.py"

            print(f"\n--- {module}.py ---")

            if not path.exists():
                print("FILE MISSING")
                continue

            tree = ast.parse(
                path.read_text(encoding="utf-8-sig")
            )

            for node in ast.walk(tree):

                if isinstance(node, ast.FunctionDef):

                    arguments = ast.unparse(node.args)

                    print(f"{node.name}({arguments})")

    def check_datasets(self):

        print("\n===== PREPROCESSED DATASETS =====")

        for horizon in [1, 5, 10]:

            directory = Path(
                f"data/processed/horizon_{horizon}d"
            )

            print(f"\nHorizon: {horizon} days")

            for filename in [
                "train.csv",
                "validation.csv",
                "test.csv",
                "preprocessing_metadata.json"
            ]:

                path = directory / filename

                print(
                    filename,
                    "AVAILABLE" if path.exists()
                    else "MISSING"
                )

    def check_reports(self):

        print("\n===== ANALYSIS REPORTS =====")

        reports = [
            "model_registry.json",
            "final_evaluation_1d.json",
            "final_evaluation_5d.json",
            "final_evaluation_10d.json",
            "walk_forward_metrics_5d.json",
            "portfolio_backtest_5d.json",
            "risk_analysis_5d.json",
            "shap_classification_5d.json",
            "shap_regression_5d.json"
        ]

        for filename in reports:

            path = self.MODEL_DIR / filename

            print(
                filename,
                "AVAILABLE" if path.exists()
                else "MISSING"
            )

    def run(self):

        print("=" * 60)
        print("FINSIGHT AI - LIVE INFERENCE DIAGNOSTICS")
        print("=" * 60)

        self.check_artifacts()
        self.check_registry()
        self.check_functions()
        self.check_datasets()
        self.check_reports()

        print("\nDIAGNOSTIC CHECK COMPLETED")


if __name__ == "__main__":

    InferenceReadinessCheck().run()
