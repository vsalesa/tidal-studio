import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import localmodel  # noqa: E402


class _Resp:
    def __init__(self, d):
        self.d = json.dumps(d).encode()

    def read(self):
        return self.d

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Speed(unittest.TestCase):
    def test_gpu_flag_follows_backend(self):
        r = localmodel.Runtime()
        for b, want in (("metal", True), ("vulkan", True), ("cpu", False)):
            with mock.patch.object(localmodel, "engine_backend", return_value=b):
                self.assertEqual("-ngl" in r._cmd("x", "m"), want, b)

    def test_speed_from_timings_not_wall_clock(self):
        r = localmodel.Runtime()
        data = {"choices": [{"message": {"content": "{}"}}], "usage": {"prompt_tokens": 100, "completion_tokens": 20},
                "timings": {"predicted_per_second": 80.0, "prompt_per_second": 900.0}}
        with mock.patch.object(r, "start", return_value=True), mock.patch("urllib.request.urlopen", return_value=_Resp(data)):
            r.chat({}, [{"role": "user", "content": "x"}])
        self.assertEqual((r.gen_tok_s, r.prompt_tok_s, r.tok_per_s), (80.0, 900.0, 80.0))

    def test_device_is_real(self):
        r = localmodel.Runtime()
        with mock.patch.object(localmodel, "engine_backend", return_value="cpu"):
            self.assertEqual(r._device(), "CPU")


if __name__ == "__main__":
    unittest.main()
