import joblib

def top_features(model_path='models/model.pkl', n=5):
    clf = joblib.load(model_path)
    fi = clf.feature_importances_
    names = clf.feature_names_in_
    idx = fi.argsort()[::-1][:n]
    return [(names[i], float(fi[i])) for i in idx]

if __name__ == '__main__':
    print(top_features())
