import base64
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
import threading
import unittest
from unittest.mock import patch

import cv2
import numpy as np

import app


def encoded(image):
    ok, data = cv2.imencode(".png", image)
    assert ok
    return base64.b64encode(data).decode()


class SideAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, path, payload, content_type="application/json", origin=None):
        client = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        headers = {"Content-Type": content_type}
        if origin is not None:
            headers["Origin"] = origin
        client.request("POST", path, json.dumps(payload), headers)
        response = client.getresponse()
        status, result = response.status, json.loads(response.read())
        client.close()
        return status, result

    def setUp(self):
        self.bg = np.zeros((80, 120, 3), np.uint8)
        self.bg[65:70, 10:110] = 100  # static trainer excluded
        self.frame = self.bg.copy()
        self.frame[20:50, 25:85] = 255
        self.frame[25:45, 35:75] = 0
        status, result = self.request("/background", {"frames": [encoded(self.bg)]})
        self.assertEqual(status, 200)
        self.payload = dict(
            frame=encoded(self.frame), view_mode="SIDE", source_id="frozen-1",
            generation=3, setup_id="side-setup", calibration_id="side-cal",
            background_id=result["background_id"], scale_m_per_px=.01,
            facing="RIGHT", h_m=.02, upstream_m=.2,
            downstream_m=.4, transverse_m=.2)

    def test_frozen_mapping_and_legacy_front_preserved(self):
        status, result = self.request("/side/map", self.payload)
        self.assertEqual(status, 200)
        self.assertEqual(result["source_id"], "frozen-1")
        self.assertEqual(result["generation"], 3)
        self.assertTrue(result["transform"]["mirrored"])
        self.assertEqual(result["diagnostics"]["source_holes"], 1)
        self.assertAlmostEqual(result["diagnostics"]["source_solid_area_m2"], .1)
        self.assertEqual(len(result["source_mask_sha256"]), 64)
        grid = cv2.imdecode(np.frombuffer(base64.b64decode(
            result["grid_preview"].split(",")[1]), np.uint8), cv2.IMREAD_GRAYSCALE)
        self.assertEqual(list(grid.shape), result["grid_shape_yx"])
        self.assertFalse(grid[0].any())
        self.assertNotIn("CdA_model_m2", result)
        self.assertNotIn("streamlines", result)
        status, front = self.request("/process", {"frame": encoded(self.frame)})
        self.assertEqual(status, 200)
        self.assertEqual(front["pixels"], 1000)
        self.assertIn("overlay", front)

    def test_invalid_inputs_clipping_and_identity(self):
        for change in (dict(view_mode="FRONT"), dict(facing="UNKNOWN"),
                       dict(generation=True), dict(source_id=""),
                       dict(background_id="old"), dict(frame=42),
                       dict(scale_m_per_px=0), dict(h_m=float("nan")),
                       dict(threshold=25.1), dict(close=True), dict(roi=[1, 2]),
                       dict(roi=[30, 10, 100, 60])):
            with self.subTest(change=change):
                status, result = self.request("/side/map", self.payload | change)
                self.assertEqual(status, 400, result)
        clipped = self.frame.copy()
        clipped[0:10, 40:50] = 255
        self.assertEqual(self.request("/side/map", self.payload | {
            "frame": encoded(clipped)})[0], 400)
        self.assertEqual(self.request("/side/map", self.payload, "text/plain")[0], 400)
        self.assertEqual(self.request("/side/map", self.payload,
                                      origin="https://invalid.example")[0], 403)
        self.assertEqual(self.request("/side/map", [1, 2])[0], 400)

    def test_background_replacement_and_busy_mapping_rejected(self):
        self.request("/background", {"frames": [encoded(self.bg)]})
        self.assertEqual(self.request("/side/map", self.payload)[0], 400)
        with app.side_map_lock:
            self.assertEqual(self.request("/side/map", self.payload)[0], 429)

    def test_background_change_during_mapping_rejects_result(self):
        original = app.map_side_mask

        def replace(*args, **kwargs):
            result = original(*args, **kwargs)
            with app.lock:
                app.background_id = "replaced"
            return result

        with patch.object(app, "map_side_mask", replace):
            self.assertEqual(self.request("/side/map", self.payload)[0], 400)

    def test_side_decode_rejects_oversize_before_opencv_and_accepts_jpeg(self):
        bad_png = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                   + (100000).to_bytes(4, "big") * 2)
        bad_jpeg = b"\xff\xd8\xff\xc0\x00\x08\x08\xff\xff\xff\xff\x00"
        with patch.object(app.cv2, "imdecode") as decoder:
            for data in (bad_png, bad_jpeg, b"not an image"):
                with self.assertRaises(ValueError):
                    app.decode_side_frame(base64.b64encode(data).decode())
            decoder.assert_not_called()
        ok, jpeg = cv2.imencode(".jpg", self.frame)
        self.assertTrue(ok)
        status, result = self.request("/side/map", self.payload | {
            "frame": base64.b64encode(jpeg).decode()})
        self.assertEqual(status, 200, result)


if __name__ == "__main__":
    unittest.main()
