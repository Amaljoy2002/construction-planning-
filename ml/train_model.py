import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
import joblib
import os

# Set file paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, 'construction_dataset.csv')
MODEL_FILE = os.path.join(BASE_DIR, 'model.pkl')

def train_model():
    print("Loading dataset...")
    try:
        df = pd.read_csv(DATA_FILE)
    except FileNotFoundError:
        print(f"Error: Dataset not found at {DATA_FILE}")
        return

    # Separate features and target
    X = df.drop('total_cost', axis=1)
    y = df['total_cost']

    # Define categorical features
    categorical_features = ['finish_quality', 'site_conditions', 'material_type']
    
    # Preprocessing pipeline
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_features)
        ],
        remainder='passthrough'
    )

    # Create model pipeline
    model = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', RandomForestRegressor(n_estimators=100, random_state=42))
    ])

    # Split dataset
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Train model
    print("Training Random Forest Regressor...")
    model.fit(X_train, y_train)

    # Evaluate model
    y_pred = model.predict(X_test)
    r2 = r2_score(y_test, y_pred)
    mae = mean_absolute_error(y_test, y_pred)

    print(f"\nModel Evaluation:")
    print(f"R² Score: {r2:.4f}")
    print(f"Mean Absolute Error: {mae:.2f}")

    # Save model
    print(f"\nSaving model to {MODEL_FILE}...")
    joblib.dump(model, MODEL_FILE)

    # Verify model loading
    print("Verifying model loading...")
    try:
        loaded_model = joblib.load(MODEL_FILE)
        test_pred = loaded_model.predict(X_test[:1])
        print("Model loaded successfully and prediction test passed.")
    except Exception as e:
        print(f"Error loading model: {e}")

if __name__ == "__main__":
    train_model()
