from pathlib import Path

import joblib
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sample_data import SPAM, HAM
from config import model_path


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("vec", TfidfVectorizer()),
        ("clf", LogisticRegression(alpha=0.1)),
    ])

def main() -> None:
    texts = SPAM + HAM
    labels = [1] * len(SPAM) + [0] * len(HAM)

    model = build_pipeline()
    model.fit(texts, labels)

    # Sanity check: fail the build if the model can't tell an obvious case apart
    spam_p = model.predict_proba(["free money click now"])[0][1]
    ham_p = model.predict_proba(["see you at lunch tomorrow"])[0][1]
    print(f"spam={spam_p:.2f} ham={ham_p:.2f}")
    assert spam_p - ham_p > 0.2, "model failed sanity check"

    path = model_path()
    joblib.dump(model, path)
    print(f"saved {path}")

if __name__ == "__main__":
    main()
