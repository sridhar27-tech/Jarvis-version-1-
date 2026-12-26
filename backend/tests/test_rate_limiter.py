import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "rate_limiter.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_rl", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
TokenBucketRateLimiter = _MOD.TokenBucketRateLimiter


class TestTokenBucketRateLimiter(unittest.TestCase):
    def test_allow_and_throttle_and_reset(self):
        rl = TokenBucketRateLimiter(capacity=2, refill_rate_per_second=0.0)
        self.assertTrue(rl.allow("u1"))
        self.assertTrue(rl.allow("u1"))
        self.assertFalse(rl.allow("u1"))
        rl.reset("u1")
        self.assertTrue(rl.allow("u1"))


if __name__ == "__main__":
    unittest.main()
