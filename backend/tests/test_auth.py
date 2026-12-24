import importlib.util
import pathlib
import unittest

_PW_PATH = pathlib.Path(__file__).resolve().parents[1] / "auth" / "password.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_password", _PW_PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
hash_password = _MOD.hash_password
verify_password = _MOD.verify_password


class TestPasswordHashing(unittest.TestCase):
    def test_hash_and_verify_success(self):
        plain = "JarvisSecret!2026"
        hashed = hash_password(plain)
        self.assertNotEqual(plain, hashed)
        self.assertTrue(verify_password(plain, hashed))

    def test_verify_wrong_password_fails(self):
        hashed = hash_password("correct-password")
        self.assertFalse(verify_password("wrong-password", hashed))


if __name__ == "__main__":
    unittest.main()
