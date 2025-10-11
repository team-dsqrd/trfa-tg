# CLAUDE_ML.md - Machine Learning Development Guide

## Purpose
Guidelines for machine learning development including model training, deployment, monitoring, and MLOps best practices.

**Load with**: `CLAUDE_CORE.md` + `domain/CLAUDE_DATA.md` (for data pipeline context)

---

## Table of Contents
1. [ML Project Structure](#ml-project-structure)
2. [Data Preparation](#data-preparation)
3. [Model Development](#model-development)
4. [Model Training](#model-training)
5. [Model Deployment](#model-deployment)
6. [Monitoring & Maintenance](#monitoring--maintenance)
7. [ML

Ops Pipeline](#mlops-pipeline)

---

## ML Project Structure

### Directory Organization
```
ml-project/
├── data/
│   ├── raw/              # Original, immutable data
│   ├── processed/        # Cleaned, transformed data
│   └── features/         # Feature engineering outputs
├── notebooks/
│   ├── exploration/      # Data exploration
│   ├── experiments/      # Model experiments
│   └── analysis/         # Results analysis
├── src/
│   ├── data/             # Data processing modules
│   ├── features/         # Feature engineering
│   ├── models/           # Model definitions
│   ├── training/         # Training scripts
│   └── evaluation/       # Evaluation metrics
├── models/
│   ├── trained/          # Saved models
│   └── artifacts/        # Model metadata
├── tests/
│   ├── unit/
│   └── integration/
├── configs/
│   ├── model_config.yaml
│   └── training_config.yaml
└── experiments/          # MLflow experiments
```

### Configuration Management
```yaml
# model_config.yaml
model:
  name: "user-churn-predictor"
  version: "1.0.0"
  type: "classification"
  
  architecture:
    type: "random_forest"
    hyperparameters:
      n_estimators: 100
      max_depth: 10
      min_samples_split: 5
      random_state: 42
  
  features:
    numerical:
      - age
      - account_balance
      - transaction_count
    categorical:
      - account_type
      - subscription_tier
    target: "churned"

training:
  split:
    train: 0.7
    validation: 0.15
    test: 0.15
  
  batch_size: 32
  epochs: 100
  early_stopping:
    patience: 10
    metric: "val_accuracy"
  
  data:
    path: "data/processed/training_data.csv"
    preprocessing:
      - normalize_numerical
      - encode_categorical
```

---

## Data Preparation

### Data Loading & Validation
```python
import pandas as pd
from dataclasses import dataclass
from typing import List, Optional
import pandera as pa

# Schema validation
class DataSchema(pa.SchemaModel):
    user_id: str = pa.Field(nullable=False)
    age: int = pa.Field(ge=18, le=120)
    account_balance: float = pa.Field(ge=0)
    account_type: str = pa.Field(isin=['basic', 'premium', 'enterprise'])
    churned: bool = pa.Field()
    
    class Config:
        strict = True
        coerce = True

@dataclass
class Dataset:
    df: pd.DataFrame
    target_col: str
    feature_cols: List[str]
    
    @classmethod
    def load(cls, path: str, target: str) -> 'Dataset':
        df = pd.read_csv(path)
        
        # Validate schema
        validated_df = DataSchema.validate(df)
        
        feature_cols = [col for col in validated_df.columns if col != target]
        
        return cls(
            df=validated_df,
            target_col=target,
            feature_cols=feature_cols
        )
    
    def split(self, train_size: float, val_size: float):
        from sklearn.model_selection import train_test_split
        
        # First split: train+val vs test
        train_val, test = train_test_split(
            self.df,
            test_size=1 - train_size - val_size,
            random_state=42,
            stratify=self.df[self.target_col]
        )
        
        # Second split: train vs val
        train, val = train_test_split(
            train_val,
            test_size=val_size / (train_size + val_size),
            random_state=42,
            stratify=train_val[self.target_col]
        )
        
        return train, val, test
```

### Feature Engineering
```python
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer

class FeatureEngineer:
    def __init__(self, numerical_features: List[str], categorical_features: List[str]):
        self.numerical_features = numerical_features
        self.categorical_features = categorical_features
        
        # Create preprocessing pipeline
        self.preprocessor = ColumnTransformer(
            transformers=[
                ('num', StandardScaler(), numerical_features),
                ('cat', OneHotEncoder(drop='first', sparse=False), categorical_features)
            ]
        )
    
    def fit_transform(self, df: pd.DataFrame):
        return self.preprocessor.fit_transform(df)
    
    def transform(self, df: pd.DataFrame):
        return self.preprocessor.transform(df)
    
    def get_feature_names(self) -> List[str]:
        num_features = self.numerical_features
        cat_features = self.preprocessor.named_transformers_['cat'].get_feature_names_out(
            self.categorical_features
        )
        return list(num_features) + list(cat_features)

# Custom transformer
class DateFeatureExtractor(BaseEstimator, TransformerMixin):
    def __init__(self, date_column: str):
        self.date_column = date_column
    
    def fit(self, X, y=None):
        return self
    
    def transform(self, X):
        X = X.copy()
        X[self.date_column] = pd.to_datetime(X[self.date_column])
        
        X['year'] = X[self.date_column].dt.year
        X['month'] = X[self.date_column].dt.month
        X['day_of_week'] = X[self.date_column].dt.dayofweek
        X['is_weekend'] = X['day_of_week'].isin([5, 6]).astype(int)
        
        X = X.drop(columns=[self.date_column])
        return X
```

---

## Model Development

### Model Definition
```python
from abc import ABC, abstractmethod
import joblib
from pathlib import Path

class BaseModel(ABC):
    def __init__(self, config: dict):
        self.config = config
        self.model = None
        self.feature_engineer = None
    
    @abstractmethod
    def build(self):
        """Build the model architecture"""
        pass
    
    @abstractmethod
    def train(self, X_train, y_train, X_val, y_val):
        """Train the model"""
        pass
    
    @abstractmethod
    def predict(self, X):
        """Make predictions"""
        pass
    
    def save(self, path: str):
        """Save model and artifacts"""
        Path(path).mkdir(parents=True, exist_ok=True)
        joblib.dump(self.model, f"{path}/model.pkl")
        joblib.dump(self.feature_engineer, f"{path}/feature_engineer.pkl")
        joblib.dump(self.config, f"{path}/config.pkl")
    
    @classmethod
    def load(cls, path: str):
        """Load saved model"""
        instance = cls(config=joblib.load(f"{path}/config.pkl"))
        instance.model = joblib.load(f"{path}/model.pkl")
        instance.feature_engineer = joblib.load(f"{path}/feature_engineer.pkl")
        return instance

class RandomForestClassifier(BaseModel):
    def build(self):
        from sklearn.ensemble import RandomForestClassifier as RFC
        
        self.model = RFC(
            n_estimators=self.config['n_estimators'],
            max_depth=self.config['max_depth'],
            min_samples_split=self.config['min_samples_split'],
            random_state=self.config['random_state']
        )
        return self
    
    def train(self, X_train, y_train, X_val, y_val):
        # Fit feature engineer
        X_train_processed = self.feature_engineer.fit_transform(X_train)
        X_val_processed = self.feature_engineer.transform(X_val)
        
        # Train model
        self.model.fit(X_train_processed, y_train)
        
        # Evaluate on validation
        val_score = self.model.score(X_val_processed, y_val)
        
        return {
            'val_accuracy': val_score,
            'feature_importance': dict(zip(
                self.feature_engineer.get_feature_names(),
                self.model.feature_importances_
            ))
        }
    
    def predict(self, X):
        X_processed = self.feature_engineer.transform(X)
        return self.model.predict(X_processed)
    
    def predict_proba(self, X):
        X_processed = self.feature_engineer.transform(X)
        return self.model.predict_proba(X_processed)
```

---

## Model Training

### Training Pipeline
```python
import mlflow
import mlflow.sklearn
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix
)

class ModelTrainer:
    def __init__(self, config: dict):
        self.config = config
        mlflow.set_experiment(config['experiment_name'])
    
    def train(self, model: BaseModel, train_data, val_data):
        with mlflow.start_run(run_name=self.config['run_name']):
            # Log parameters
            mlflow.log_params(model.config)
            
            # Build and train
            model.build()
            train_results = model.train(*train_data, *val_data)
            
            # Log metrics
            mlflow.log_metrics(train_results)
            
            # Log model
            mlflow.sklearn.log_model(
                model.model,
                "model",
                registered_model_name=self.config['model_name']
            )
            
            # Log artifacts
            self._log_artifacts(model, val_data)
            
            return model
    
    def _log_artifacts(self, model: BaseModel, val_data):
        X_val, y_val = val_data
        
        # Predictions
        y_pred = model.predict(X_val)
        y_pred_proba = model.predict_proba(X_val)
        
        # Confusion matrix
        cm = confusion_matrix(y_val, y_pred)
        
        # Log confusion matrix as image
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        plt.figure(figsize=(10, 8))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues')
        plt.ylabel('True Label')
        plt.xlabel('Predicted Label')
        plt.title('Confusion Matrix')
        plt.savefig('confusion_matrix.png')
        mlflow.log_artifact('confusion_matrix.png')
        
        # Feature importance
        if hasattr(model.model, 'feature_importances_'):
            plt.figure(figsize=(12, 8))
            feature_importance = pd.DataFrame({
                'feature': model.feature_engineer.get_feature_names(),
                'importance': model.model.feature_importances_
            }).sort_values('importance', ascending=False).head(20)
            
            sns.barplot(data=feature_importance, x='importance', y='feature')
            plt.title('Top 20 Feature Importance')
            plt.tight_layout()
            plt.savefig('feature_importance.png')
            mlflow.log_artifact('feature_importance.png')

# Usage
trainer = ModelTrainer({
    'experiment_name': 'churn-prediction',
    'run_name': 'random-forest-v1',
    'model_name': 'churn-predictor'
})

model = RandomForestClassifier(config={
    'n_estimators': 100,
    'max_depth': 10,
    'min_samples_split': 5,
    'random_state': 42
})

trained_model = trainer.train(model, (X_train, y_train), (X_val, y_val))
```

### Hyperparameter Tuning
```python
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV
from scipy.stats import randint, uniform

class HyperparameterTuner:
    def __init__(self, model_class, param_grid: dict, search_type: str = 'grid'):
        self.model_class = model_class
        self.param_grid = param_grid
        self.search_type = search_type
    
    def tune(self, X_train, y_train, cv: int = 5):
        # Base model
        base_model = self.model_class().build().model
        
        # Create search
        if self.search_type == 'grid':
            search = GridSearchCV(
                base_model,
                self.param_grid,
                cv=cv,
                scoring='accuracy',
                n_jobs=-1,
                verbose=2
            )
        else:
            search = RandomizedSearchCV(
                base_model,
                self.param_grid,
                n_iter=20,
                cv=cv,
                scoring='accuracy',
                n_jobs=-1,
                verbose=2,
                random_state=42
            )
        
        # Fit
        search.fit(X_train, y_train)
        
        return {
            'best_params': search.best_params_,
            'best_score': search.best_score_,
            'cv_results': search.cv_results_
        }

# Usage
tuner = HyperparameterTuner(
    RandomForestClassifier,
    param_grid={
        'n_estimators': [50, 100, 200],
        'max_depth': [5, 10, 15, None],
        'min_samples_split': [2, 5, 10],
        'min_samples_leaf': [1, 2, 4]
    }
)

results = tuner.tune(X_train, y_train)
print(f"Best parameters: {results['best_params']}")
```

---

## Model Deployment

### Model Serving API
```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import numpy as np

app = FastAPI(title="ML Model API")

# Load model on startup
model = None

@app.on_event("startup")
async def load_model():
    global model
    model = RandomForestClassifier.load("models/trained/churn-predictor-v1")

# Request/Response models
class PredictionRequest(BaseModel):
    features: dict
    
    class Config:
        schema_extra = {
            "example": {
                "features": {
                    "age": 35,
                    "account_balance": 1000.50,
                    "account_type": "premium",
                    "transaction_count": 42
                }
            }
        }

class PredictionResponse(BaseModel):
    prediction: int
    probability: float
    model_version: str

@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest):
    try:
        # Convert to DataFrame
        df = pd.DataFrame([request.features])
        
        # Make prediction
        prediction = model.predict(df)[0]
        probability = model.predict_proba(df)[0][1]
        
        return PredictionResponse(
            prediction=int(prediction),
            probability=float(probability),
            model_version=model.config.get('version', 'unknown')
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "healthy", "model_loaded": model is not None}
```

### Batch Prediction
```python
class BatchPredictor:
    def __init__(self, model: BaseModel, batch_size: int = 1000):
        self.model = model
        self.batch_size = batch_size
    
    def predict_batches(self, input_path: str, output_path: str):
        # Read in chunks
        for chunk in pd.read_csv(input_path, chunksize=self.batch_size):
            # Make predictions
            predictions = self.model.predict(chunk)
            probabilities = self.model.predict_proba(chunk)
            
            # Add predictions to chunk
            chunk['prediction'] = predictions
            chunk['probability'] = probabilities[:, 1]
            
            # Write to output (append mode)
            chunk.to_csv(
                output_path,
                mode='a',
                header=not Path(output_path).exists(),
                index=False
            )
        
        return output_path
```

---

## Monitoring & Maintenance

### Model Performance Monitoring
```python
class ModelMonitor:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.metrics_store = {}
    
    def log_prediction(
        self,
        prediction: float,
        actual: float = None,
        features: dict = None,
        timestamp: datetime = None
    ):
        timestamp = timestamp or datetime.now()
        
        record = {
            'timestamp': timestamp,
            'prediction': prediction,
            'actual': actual,
            'features': features
        }
        
        # Store prediction
        self._store_prediction(record)
        
        # Check for drift
        if features:
            self._check_data_drift(features)
        
        # Calculate performance metrics
        if actual is not None:
            self._calculate_metrics(prediction, actual)
    
    def _check_data_drift(self, features: dict):
        """Detect data drift in features"""
        from scipy import stats
        
        # Compare current features with training distribution
        for feature, value in features.items():
            if feature in self.training_distributions:
                training_dist = self.training_distributions[feature]
                
                # Statistical test for drift
                if self._is_numerical(value):
                    # Use KS test
                    statistic, p_value = stats.ks_2samp(
                        training_dist,
                        [value]
                    )
                    
                    if p_value < 0.05:
                        self._alert_drift(feature, value, p_value)
    
    def _calculate_metrics(self, prediction: float, actual: float):
        """Calculate running metrics"""
        self.metrics_store.setdefault('predictions', []).append(prediction)
        self.metrics_store.setdefault('actuals', []).append(actual)
        
        # Calculate metrics every 100 predictions
        if len(self.metrics_store['predictions']) % 100 == 0:
            from sklearn.metrics import accuracy_score, f1_score
            
            acc = accuracy_score(
                self.metrics_store['actuals'],
                self.metrics_store['predictions']
            )
            f1 = f1_score(
                self.metrics_store['actuals'],
                self.metrics_store['predictions']
            )
            
            # Log to monitoring system
            print(f"Current Accuracy: {acc:.3f}, F1: {f1:.3f}")
            
            # Alert if performance degrades
            if acc < 0.7:  # Threshold
                self._alert_performance_degradation(acc, f1)
```

---

## MLOps Pipeline

### CI/CD for ML
```yaml
# .github/workflows/ml-pipeline.yml
name: ML Pipeline

on:
  push:
    branches: [main]
    paths:
      - 'src/**'
      - 'configs/**'
      - 'data/**'

jobs:
  data-validation:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Validate data schema
        run: python scripts/validate_data.py
  
  model-training:
    needs: data-validation
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Train model
        run: python src/training/train.py
      - name: Evaluate model
        run: python src/evaluation/evaluate.py
      - name: Upload model artifacts
        uses: actions/upload-artifact@v2
        with:
          name: model
          path: models/trained/
  
  model-deployment:
    needs: model-training
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - name: Download model artifacts
        uses: actions/download-artifact@v2
      - name: Deploy to staging
        run: ./scripts/deploy.sh staging
      - name: Run integration tests
        run: python tests/integration/test_api.py
      - name: Deploy to production
        run: ./scripts/deploy.sh production
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_DATA.md, CLAUDE_DEVOPS.md, CLAUDE_TESTING.md

