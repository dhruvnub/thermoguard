import unittest
import cv2
import numpy as np
from . import HERE, LABELS, predict


class BearingTest(unittest.TestCase):
    def test_holdouts(self):
        for i, name in enumerate(("healthy", "corroded")):
            img = cv2.imdecode(np.fromfile(HERE / "examples" / (name + ".jpg"), np.uint8), 1)
            label, score = predict(img)
            self.assertEqual(label, LABELS[i])
            self.assertTrue(0.5 <= score <= 1.0)
            img[:75] = 0
            self.assertIsNone(predict(img))

    def test_unrelated_input(self):
        for shape in [(32, 24), (640, 480, 3), (480, 640, 3), (480, 640, 4)]:
            self.assertIsNone(predict(np.zeros(shape, dtype=np.uint8)))
        self.assertIsNone(predict(None))


if __name__ == "__main__":
    unittest.main()
