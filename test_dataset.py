"""Offline verification for study extraction and browser routes."""
import io
import unittest
from collections import Counter

import cv2
import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

import dataset_api as data

class StudyLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = FastAPI()
        app.include_router(data.router)
        cls.client = TestClient(app)

    def test_count_and_metadata(self):
        rows = self.client.get("/api/data").json()
        self.assertEqual(len({r["id"] for r in rows}), 488)
        counts = Counter(r["group"] for r in rows)
        self.assertEqual(counts, {"HNL":90, "HML":82, "HFL":112, "CNL":76, "CML":79, "CFL":49})
        for item in rows:
            self.assertLessEqual(item["min"], item["mean"])
            self.assertLessEqual(item["mean"], item["peak"])
            self.assertGreaterEqual(item["contrast"], 0)
        self.assertEqual([(r["id"],r["spot"]) for r in rows if r["spot"] is not None],
                         [("FLIR0730",38.035),("FLIR0510",38.494)])

    def test_source_and_converted_values(self):
        for key, expected in (("FLIR0510",99.35), ("FLIR0730",73.2)):
            jpg, grid, group = data.load(key)
            self.assertEqual(jpg.shape, (480,640,3))
            self.assertIn(key, data.ids_for_group(group))
            self.assertEqual(grid.shape, (120,160))
            self.assertAlmostEqual(float(grid.max()), expected, places=2)
            base = "/api/data/"+key
            for extension, mime in [(".jpg","image/jpeg"),(".png","image/png")]:
                response = self.client.get(base+extension)
                self.assertEqual(response.headers["content-type"], mime)
                display = cv2.imdecode(np.frombuffer(response.content, np.uint8), cv2.IMREAD_COLOR)
                self.assertEqual(display.shape, jpg.shape)
                if extension == ".jpg":
                    np.testing.assert_array_equal(display, jpg)
            downloaded = self.client.get(base+".csv")
            np.testing.assert_array_equal(grid, np.loadtxt(io.BytesIO(downloaded.content),delimiter=","))

    def test_playback_ranges(self):
        for group in data.GROUPS:
            response = self.client.get("/api/data/"+group+".mp4",headers={"Range":"bytes=0-31"})
            self.assertEqual(response.status_code, 206)
            self.assertEqual(response.headers["content-type"], "video/mp4")
            self.assertEqual(response.content[4:8], b"ftyp")
            self.assertEqual(len(response.content), 32)

    def test_unknown(self):
        for filename in ["missing.jpg","missing.csv","missing.png","XYZ.mp4"]:
            self.assertEqual(self.client.get("/api/data/"+filename).status_code,404)
