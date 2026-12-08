"""Task 1: five classifiers (Gaussian Naive Bayes, Gradient Boosting, AdaBoost, k-NN, SVM)."""
import numpy as np
from sklearn.ensemble import AdaBoostClassifier, GradientBoostingClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

from common import RESULTS, SEED, dump, evaluate, prepare, save_scores, timed


def main():
    X_train, X_test, y_train, y_test, features = prepare()
    print("train", X_train.shape, "test", X_test.shape, "ddos share", round(float(y_train.mean()), 3))

    models = [
        ("gaussian_nb", "Gaussian Naive Bayes", GaussianNB(), "proba", (X_train, y_train), {}),
        ("gradient_boosting", "Gradient Boosting", GradientBoostingClassifier(random_state=SEED), "proba", (X_train, y_train),
         {"n_estimators": 100, "max_depth": 3, "learning_rate": 0.1}),
        ("adaboost", "AdaBoost", AdaBoostClassifier(random_state=SEED), "proba", (X_train, y_train), {"n_estimators": 50}),
        ("knn", "k-Nearest Neighbors", KNeighborsClassifier(n_neighbors=5, n_jobs=-1), "proba", (X_train, y_train), {"k": 5}),
        ("svm", "SVM (RBF kernel)", SVC(kernel="rbf", C=1.0, gamma="scale", random_state=SEED), "decision", (X_train, y_train),
         {"C": 1.0, "gamma": "scale"}),
    ]
    rows = []
    for key, name, model, kind, (Xt, yt), params in models:
        _, t_fit = timed(model.fit, Xt, yt)
        score, t_pred = timed(model.predict_proba if kind == "proba" else model.decision_function, X_test)
        if kind == "proba":
            score = score[:, 1]
        threshold = 0.5 if kind == "proba" else 0.0
        res = evaluate(name, y_test, score, t_fit, t_pred, threshold, {"params": params})
        # ROC needs a monotone score in [0, 1]; map the SVM decision value with a logistic function
        save_scores(key, score if kind == "proba" else 1 / (1 + np.exp(-score)))
        rows.append(res)
        print(f"{name:24s} acc={res['accuracy']:.4f} prec={res['precision']:.4f} rec={res['recall']:.4f} "
              f"f1={res['f1']:.4f} auc={res['roc_auc']:.4f} fit={t_fit:.1f}s predict={t_pred:.1f}s", flush=True)
        dump(RESULTS / "task1_metrics.json", rows)
        # keys of the saved score files, in the same order
    dump(RESULTS / "task1_keys.json", [m[0] for m in models])


if __name__ == "__main__":
    main()
