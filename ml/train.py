"""Run from the repository root with python -m ml.train."""
import csv
import hashlib
import json
from urllib.request import urlopen
from zipfile import ZipFile

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix

from . import HERE, LABELS, cv2, features, logo, np, predict

URL = "https://data.mendeley.com/public-files/datasets/pymtdhfzbj/files/9ca46526-7e1c-480f-a994-77af9edc7e37/file_downloaded"
SHA = "c327b9fed107963e91318591d7ba84ead6d1e4966729b42c5870521c4055cda8"
ARCHIVE = HERE / "motor.zip"
DEPLOY = "ML"  # Medium load is the demonstration holdout.


def fit(x, y):
    return LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000).fit(x, y)


def evaluate(y, pred):
    return dict(accuracy=accuracy_score(y, pred),
                balanced_accuracy=balanced_accuracy_score(y, pred),
                confusion=confusion_matrix(y, pred).tolist(),
                report=classification_report(y, pred, target_names=LABELS, output_dict=True, zero_division=0))


def main():
    if not ARCHIVE.exists():
        with urlopen(URL, timeout=120) as response:
            raw = response.read()
        if hashlib.sha256(raw).hexdigest() != SHA:
            raise ValueError("Publisher checksum mismatch")
        ARCHIVE.write_bytes(raw)
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected archive. Check ml/motor.zip against the publisher checksum.")
    with ZipFile(ARCHIVE) as z:
        names = sorted(n for n in z.namelist() if n.lower().endswith(".jpg"))
        folders = [n.split("/")[-2] for n in names]
        loads = np.array([f[1:] for f in folders])
        y = np.array([int(f.startswith("C")) for f in folders])
        assert len(names) == 488 and set(folders) == {"CML", "CFL", "CNL", "HFL", "HNL", "HML"}
        def read(i):
            return cv2.imdecode(np.frombuffer(z.read(names[i]), np.uint8), cv2.IMREAD_COLOR)
        X, control, fingerprints = [], [], {}
        for i in range(len(names)):
            frame = read(i)
            assert frame.shape == (480, 640, 3)
            sig = hashlib.sha256(frame.tobytes()).hexdigest()
            if sig in fingerprints and fingerprints[sig] != loads[i]:
                raise ValueError("Identical frame found in different load groups")
            fingerprints[sig] = loads[i]
            X.append(features(frame))
            # Deliberate nuisance control: left margin outside the targeted bearing region.
            control.append(cv2.resize(cv2.cvtColor(frame[120:312, :72], cv2.COLOR_BGR2GRAY),
                                      (5, 8), interpolation=cv2.INTER_AREA).ravel() / 255.0)
        X, control = np.array(X), np.array(control)
        summary = {"sha256": SHA, "images": len(names), "unique_frames": len(fingerprints), "deployed_holdout": DEPLOY}
        folds = np.zeros_like(y)
        nuisance = np.zeros_like(y)
        for load in ("NL", "ML", "FL"):
            test = loads == load
            train = ~test
            model = fit(X[train], y[train])
            folds[test] = model.predict(X[test])
            nuisance[test] = fit(control[train], y[train]).predict(control[test])
            summary[load] = evaluate(y[test], folds[test])
            if load == DEPLOY:
                template = np.median([logo(read(i)) for i in np.flatnonzero(train)[::10]], axis=0)
                np.savez_compressed(HERE / "bearing.npz", weight=model.coef_[0], bias=model.intercept_[0], logo=template)
                samples = HERE / "examples"
                samples.mkdir(exist_ok=True)
                for cls, name in enumerate(("healthy", "corroded")):
                    candidates = np.flatnonzero(test & (y == cls))
                    j = candidates[len(candidates) // 2]
                    (samples / (name + ".jpg")).write_bytes(z.read(names[j]))
                    summary[name + "_example"] = names[j]
        summary["pooled"] = evaluate(y, folds)
        summary["left_margin_control"] = evaluate(y, nuisance)
        test = loads == DEPLOY
        preds = [predict(read(i)) for i in np.flatnonzero(test)]
        summary["accepted_holdouts"] = sum(p is not None for p in preds)
        for result, target in zip(preds, folds[test]):
            assert result is None or result[0] == LABELS[target]
        (HERE / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        with (HERE / "predictions.csv").open("w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out)
            writer.writerow(["filename", "held_out_load", "corroded", "predicted_corroded", "left_margin_prediction"])
            writer.writerows(zip(names, loads, y, folds, nuisance))
        for key in ["NL", "ML", "FL", "pooled", "left_margin_control"]:
            print(key, summary[key]["confusion"], summary[key]["balanced_accuracy"])
        print("Accepted medium-load frames:", summary["accepted_holdouts"])
        print("Unique frames:", summary["unique_frames"])
        for filename in samples.glob("*.jpg"):
            print(filename.name, predict(cv2.imread(str(filename))))


if __name__ == "__main__":
    main()
