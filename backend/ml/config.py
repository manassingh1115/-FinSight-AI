
from pathlib import Path


class MLConfig:

    # Project directories

    ROOT_DIR = Path(__file__).resolve().parents[2]

    RAW_DATA_DIR = ROOT_DIR / "data" / "raw"

    PROCESSED_DATA_DIR = ROOT_DIR / "data" / "processed"

    MODEL_DIR = ROOT_DIR / "ml_models"

    REPORT_DIR = ROOT_DIR / "reports" / "ml"

    # Historical data configuration

    DEFAULT_PERIOD = "5y"

    MIN_RECORDS = 500

    RANDOM_STATE = 42

    # Initial stock universe

    DEFAULT_SYMBOLS = [
        "RELIANCE.NS",
        "TCS.NS",
        "INFY.NS",
        "HDFCBANK.NS",
        "ICICIBANK.NS",
        "SBIN.NS",
        "ITC.NS",
        "AAPL",
        "MSFT",
        "GOOGL",
        "AMZN",
        "NVDA"
    ]

    # Prediction horizons in trading sessions

    PREDICTION_HORIZONS = [1, 5, 10]

    DEFAULT_HORIZON = 5

    # Chronological dataset split

    TRAIN_RATIO = 0.70

    VALIDATION_RATIO = 0.15

    TEST_RATIO = 0.15

    # Model configuration

    RANDOM_FOREST_ESTIMATORS = 200

    XGBOOST_ESTIMATORS = 300

    LSTM_SEQUENCE_LENGTH = 60

    LSTM_EPOCHS = 50

    LSTM_BATCH_SIZE = 32

    # Target variable names

    REGRESSION_TARGET = "future_return"

    CLASSIFICATION_TARGET = "future_direction"

    # Directory initialization

    @classmethod
    def initialize_directories(cls):

        directories = [
            cls.RAW_DATA_DIR,
            cls.PROCESSED_DATA_DIR,
            cls.MODEL_DIR,
            cls.REPORT_DIR
        ]

        for directory in directories:

            directory.mkdir(
                parents=True,
                exist_ok=True
            )

    @classmethod
    def validate(cls):

        total = (
            cls.TRAIN_RATIO
            + cls.VALIDATION_RATIO
            + cls.TEST_RATIO
        )

        if abs(total - 1.0) > 1e-9:
            raise ValueError(
                "Dataset split ratios must sum to 1"
            )

        if cls.DEFAULT_HORIZON not in cls.PREDICTION_HORIZONS:
            raise ValueError(
                "Invalid default prediction horizon"
            )

        return True


ml_config = MLConfig()

ml_config.validate()

ml_config.initialize_directories()
