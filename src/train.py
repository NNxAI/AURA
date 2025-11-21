import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from features import add_rolling_features
import os

def train(data_csv='data/processed_data.csv', model_out='models/model.pkl'):
    os.makedirs('models', exist_ok=True)
    df = pd.read_csv(data_csv)
    df = add_rolling_features(df)
    # choose feature columns automatically
    feature_cols = [c for c in df.columns if any(k in c for k in ['temp','vib','fan','vent']) and 'risk' not in c]
    X = df[feature_cols].fillna(0)
    y = df['risk_in_next_24h']
    X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, test_size=0.2, random_state=42)
    clf = RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42)
    clf.fit(X_train, y_train)
    joblib.dump(clf, model_out)
    print('Model trained and saved to', model_out)
    return model_out

if __name__ == '__main__':
    train()
