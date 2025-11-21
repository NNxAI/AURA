import joblib
import pandas as pd
from src.features import add_rolling_features

def load_model(path='models/model.pkl'):
    clf = joblib.load(path)
    return clf

def predict(df, clf):
    df2 = add_rolling_features(df)
    feature_cols = [c for c in df2.columns if any(k in c for k in ['temp','vib','fan','vent']) and 'risk' not in c]
    X = df2[feature_cols].fillna(0)
    proba = clf.predict_proba(X)[:,1]
    df2['risk_score'] = proba
    return df2[['timestamp'] + feature_cols + ['risk_score']]
