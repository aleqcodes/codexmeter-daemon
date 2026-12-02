import unittest
from codex_usage import display_payload


class DisplayPayloadTests(unittest.TestCase):
    def test_remaining(self):
        original = {"s": 32, "sr": 135, "w": 19, "wr": 6480, "st": "normal", "ok": True}
        result = display_payload(original, remaining=True)
        self.assertEqual(result, {**original, "s": 68, "w": 81})
        self.assertEqual(original["s"], 32)
        self.assertEqual(original["w"], 19)

    def test_boundaries_and_severity(self):
        original = {"s": 0, "w": 100, "st": "rejected", "ok": True}
        self.assertEqual(display_payload(original, True), {**original, "s": 100, "w": 0})

    def test_default_keeps_usage(self):
        original = {"s": 25, "w": 42, "ok": True}
        self.assertEqual(display_payload(original), original)
        self.assertIsNot(display_payload(original), original)

    def test_unavailable(self):
        self.assertEqual(display_payload({"ok": False}, True), {"ok": False})


if __name__ == "__main__":
    unittest.main()
