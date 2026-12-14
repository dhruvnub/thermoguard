import os, hashlib, unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from fault_lab import manifest,features,MODEL,STUDY
import cv2
import numpy as np

with patch.dict(os.environ, THERMAL_DB=":memory:"):
    from app import app

class LabTests(unittest.TestCase):
    def test_all_images_and_confusion(self):
        study=manifest()
        self.assertEqual(len(study["items"]),369)
        matrix=np.zeros((4,4),int)
        digests=set()
        with np.load(MODEL,allow_pickle=False) as model:
            weights,bias=model["coef"],model["bias"]
        for item in study["items"]:
            img=cv2.imdecode(np.fromfile(STUDY/item["path"],np.uint8),1)
            sig=hashlib.sha256(img.tobytes()).hexdigest()
            digests.add(sig)
            self.assertEqual(sig,item["hash"])
            fold=item["fold"]
            pred=int(np.argmax(weights[fold]@features(img)+bias[fold]))
            self.assertEqual(pred,item["predicted"])
            matrix[item["label"],pred]+=1
        self.assertEqual(matrix.tolist(),study["confusion"])
        self.assertEqual(len(digests),368)

    def test_score_and_overlay(self):
        client=TestClient(app)
        items=client.get("/api/lab").json()["items"]
        for label in range(4):
            i=next(j for j,v in enumerate(items) if v["label"]==label)
            raw=client.get(f"/api/lab/frame/{i}").content
            r=client.post("/api/lab/predict",files={"file":("motor.bmp",raw)})
            self.assertEqual(r.status_code,200)
            j=r.json()
            self.assertAlmostEqual(sum(j["prob"]),1)
            self.assertEqual(j["prediction"],items[i]["predicted"])
            self.assertTrue(j["image"].startswith("data:image/png;base64,"))

    def test_outside_study_rejected(self):
        client=TestClient(app)
        self.assertEqual(client.get("/api/lab/frame/-1").status_code,404)
        buf=cv2.imencode(".bmp",np.zeros((240,320,3),np.uint8))[1].tobytes()
        for raw in (buf,b"invalid"):
            self.assertEqual(client.post("/api/lab/predict",files={"file":("unknown.bmp",raw)}).status_code,422)
