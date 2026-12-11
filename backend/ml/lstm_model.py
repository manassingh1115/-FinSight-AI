
import numpy as np
import tensorflow as tf

from tensorflow.keras import Sequential
from tensorflow.keras.layers import (
    Input,
    LSTM,
    Dense,
    Dropout
)

from tensorflow.keras.optimizers import Adam

from tensorflow.keras.callbacks import (
    EarlyStopping,
    ReduceLROnPlateau,
    TerminateOnNaN
)


class LSTMModelError(Exception):
    pass


class LSTMModelService:

    LOOKBACK = 60
    EPOCHS = 50
    BATCH_SIZE = 64
    LEARNING_RATE = 0.001
    RANDOM_STATE = 42

    # =====================================
    # INITIALIZE RANDOM SEED
    # =====================================

    def initialize_seed(self):

        tf.keras.utils.set_random_seed(
            self.RANDOM_STATE
        )

    # =====================================
    # VALIDATE INPUT SHAPE
    # =====================================

    def validate_input_shape(self, input_shape):

        if len(input_shape) != 2:

            raise LSTMModelError(
                "Expected (time_steps, features)"
            )

        if input_shape[0] != self.LOOKBACK:

            raise LSTMModelError(
                f"Expected {self.LOOKBACK} time steps"
            )

        if input_shape[1] <= 0:

            raise LSTMModelError(
                "Feature count must be positive"
            )

    # =====================================
    # SHARED LSTM ARCHITECTURE
    # =====================================

    def build_backbone(self, input_shape):

        self.validate_input_shape(input_shape)

        self.initialize_seed()

        return Sequential([

            Input(shape=input_shape),

            LSTM(
                64,
                return_sequences=True
            ),

            Dropout(0.2),

            LSTM(
                32,
                return_sequences=False
            ),

            Dropout(0.2),

            Dense(
                16,
                activation="relu"
            )

        ])

    # =====================================
    # LSTM REGRESSION MODEL
    # =====================================

    def create_regressor(self, input_shape):

        model = self.build_backbone(
            input_shape
        )

        model.add(
            Dense(
                1,
                activation="linear"
            )
        )

        model.compile(

            optimizer=Adam(
                learning_rate=self.LEARNING_RATE
            ),

            loss="mse",

            metrics=[
                tf.keras.metrics.MeanAbsoluteError(
                    name="mae"
                ),

                tf.keras.metrics.RootMeanSquaredError(
                    name="rmse"
                )
            ]
        )

        return model

    # =====================================
    # LSTM CLASSIFICATION MODEL
    # =====================================

    def create_classifier(self, input_shape):

        model = self.build_backbone(
            input_shape
        )

        model.add(
            Dense(
                1,
                activation="sigmoid"
            )
        )

        model.compile(

            optimizer=Adam(
                learning_rate=self.LEARNING_RATE
            ),

            loss="binary_crossentropy",

            metrics=[

                tf.keras.metrics.BinaryAccuracy(
                    name="accuracy"
                ),

                tf.keras.metrics.AUC(
                    name="auc"
                ),

                tf.keras.metrics.Precision(
                    name="precision"
                ),

                tf.keras.metrics.Recall(
                    name="recall"
                )
            ]
        )

        return model

    # =====================================
    # TRAINING CALLBACKS
    # =====================================

    @staticmethod
    def get_callbacks():

        return [

            EarlyStopping(

                monitor="val_loss",

                patience=7,

                restore_best_weights=True,

                mode="min",

                verbose=1
            ),

            ReduceLROnPlateau(

                monitor="val_loss",

                factor=0.5,

                patience=3,

                min_lr=0.00001,

                verbose=1
            ),

            TerminateOnNaN()
        ]

    # =====================================
    # VALIDATE TRAINING ARRAYS
    # =====================================

    def validate_arrays(self, X, y, task):

        X = np.asarray(X, dtype=np.float32)

        y = np.asarray(
            y,
            dtype=np.float32
        ).reshape(-1)

        if X.ndim != 3:

            raise LSTMModelError(
                "LSTM requires three-dimensional input"
            )

        self.validate_input_shape(
            X.shape[1:]
        )

        if len(X) == 0:

            raise LSTMModelError(
                "Empty sequence dataset"
            )

        if len(X) != len(y):

            raise LSTMModelError(
                "Feature and target length mismatch"
            )

        if not np.isfinite(X).all():

            raise LSTMModelError(
                "Invalid feature values"
            )

        if not np.isfinite(y).all():

            raise LSTMModelError(
                "Invalid target values"
            )

        if task == "classification":

            if not np.isin(y, [0, 1]).all():

                raise LSTMModelError(
                    "Classification labels must be 0 or 1"
                )

        return X, y

    # =====================================
    # TRAIN NEURAL NETWORK
    # =====================================

    def train_model(
        self,
        X_train,
        y_train,
        X_validation,
        y_validation,
        task
    ):

        if task not in [
            "regression",
            "classification"
        ]:

            raise LSTMModelError(
                "Unsupported task"
            )

        X_train, y_train = (
            self.validate_arrays(
                X_train,
                y_train,
                task
            )
        )

        X_validation, y_validation = (
            self.validate_arrays(
                X_validation,
                y_validation,
                task
            )
        )

        if X_train.shape[1:] != X_validation.shape[1:]:

            raise LSTMModelError(
                "Training-validation shape mismatch"
            )

        if task == "classification":

            if len(np.unique(y_train)) != 2:

                raise LSTMModelError(
                    "Training requires both classes"
                )

        tf.keras.backend.clear_session()

        input_shape = X_train.shape[1:]

        if task == "regression":

            model = self.create_regressor(
                input_shape
            )

        else:

            model = self.create_classifier(
                input_shape
            )

        history = model.fit(

            X_train,

            y_train,

            validation_data=(
                X_validation,
                y_validation
            ),

            epochs=self.EPOCHS,

            batch_size=self.BATCH_SIZE,

            callbacks=self.get_callbacks(),

            shuffle=False,

            verbose=1
        )

        for values in history.history.values():

            if not np.isfinite(values).all():

                raise LSTMModelError(
                    "Non-finite training metrics"
                )

        return model, history.history

    # =====================================
    # GENERATE PREDICTIONS
    # =====================================

    def predict(self, model, X):

        X = np.asarray(
            X,
            dtype=np.float32
        )

        if X.ndim != 3:

            raise LSTMModelError(
                "Expected three-dimensional input"
            )

        self.validate_input_shape(
            X.shape[1:]
        )

        if len(X) == 0:

            raise LSTMModelError(
                "Empty prediction input"
            )

        if not np.isfinite(X).all():

            raise LSTMModelError(
                "Invalid prediction input"
            )

        predictions = model.predict(
            X,
            verbose=0
        ).reshape(-1)

        if not np.isfinite(predictions).all():

            raise LSTMModelError(
                "Invalid model predictions"
            )

        return predictions


lstm_model_service = LSTMModelService()


if __name__ == "__main__":

    service = lstm_model_service

    print("\nFINSIGHT AI - LSTM ARCHITECTURE")

    print("\nREGRESSION MODEL")

    regressor = service.create_regressor(
        (60, 40)
    )

    regressor.summary()

    print("\nCLASSIFICATION MODEL")

    classifier = service.create_classifier(
        (60, 40)
    )

    classifier.summary()

    print("\nLSTM ARCHITECTURE INITIALIZED")
