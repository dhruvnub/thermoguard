"""Run with python -m unittest test_engine."""
import base64
import json
import unittest

import cv2
import numpy as np

from engine import analyze, demo


class ScreenTests(unittest.TestCase):
    settings = dict(warning=70, critical=90, rise=20)

    def test_demo(self):
        for t in [0, 2, 6, 9]:
            normal = analyze(demo(False, t), self.settings)
            hot = analyze(demo(True, t), self.settings)
            self.assertEqual(normal['status'], 'Normal')
            self.assertEqual(hot['status'], 'Critical')
            self.assertEqual(hot['zone'], 'Left end')
            self.assertIsNone(hot['confidence'])
            json.dumps(hot, allow_nan=False)
            data = base64.b64decode(hot['image'].split(',')[1], validate=True)
            self.assertEqual(cv2.imdecode(np.frombuffer(data, np.uint8), 1).shape, (432,768,3))

    def test_limits(self):
        for peak, status in [(69.9, 'Normal'), (70, 'Warning'), (90, 'Critical')]:
            reading = analyze(np.full((24,32), peak), self.settings)
            self.assertEqual(reading['status'], status)
            self.assertEqual(reading['contrast'], 0)
            self.assertEqual(reading['zone'], 'Uniform field')

    def test_rise(self):
        grid = np.full((8, 8), 30)
        grid[3, 7] = 50
        result = analyze(grid, self.settings)
        self.assertEqual(result['contrast'], 20)
        self.assertEqual(result['status'], 'Warning')
        self.assertEqual(result['zone'], 'Right end')
        self.assertEqual(result['min'], 30)
        self.assertEqual(result['mean'], 30.31)
        self.assertEqual(result['peak'], 50)

    def test_visual(self):
        bgr = np.zeros((480,640,3), dtype=np.uint8)
        bgr[-2:, -2:] = 255
        result = analyze(bgr, self.settings)
        self.assertEqual(result['status'], 'Review')
        self.assertEqual(result['contrast'], 100)
        for key in ['peak','min','mean','confidence']:
            self.assertIsNone(result[key])

    def test_rejection(self):
        for invalid in [np.empty((0,3)), np.full((4,5),np.nan), np.full((8,8),-300),
                        [1,2], np.zeros((32,32,4)), np.ones((12,10,3))]:
            with self.assertRaises(ValueError):
                analyze(invalid, self.settings)
