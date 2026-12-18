"""Smoke tests for AstroLab Studio safety-critical helpers.

Run: python -m unittest discover -s tests
Tests that need optional dependencies skip themselves when unavailable.
"""
import math
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


class TestDirectorNormalize(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from director import _normalize_clips
        except Exception as exc:  # requests/dotenv missing
            raise unittest.SkipTest(f"director not importable: {exc}")
        cls.normalize = staticmethod(_normalize_clips)

    def test_dangerous_fields_stripped(self):
        clips = self.normalize([{
            "text": "Hello space.",
            "custom_sim_code": "fetch('http://evil')",
            "whiteboard_image": "../../secret.png",
            "sketch_video": "/etc/passwd",
        }])
        self.assertEqual(len(clips), 1)
        self.assertFalse(clips[0].get("custom_sim_code"))
        self.assertFalse(clips[0].get("whiteboard_image"))
        self.assertFalse(clips[0].get("sketch_video"))

    def test_bool_string_and_nan_delay(self):
        clips = self.normalize([{
            "text": "Hi.",
            "show_nameplate": "false",
            "board_reveal_delay": float("nan"),
        }])
        self.assertIs(clips[0]["show_nameplate"], False)
        self.assertTrue(math.isfinite(clips[0]["board_reveal_delay"]))

    def test_empty_text_clip_dropped(self):
        self.assertEqual(self.normalize([{"text": "   "}]), [])


class TestWebStudioPaths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import web_studio
        except Exception as exc:
            raise unittest.SkipTest(f"web_studio not importable: {exc}")
        cls.ws = web_studio

    def test_safe_join_blocks_traversal(self):
        self.assertIsNone(self.ws._safe_join(BASE / "web_ui", "../.env"))
        self.assertIsNotNone(self.ws._safe_join(BASE / "web_ui", "index.html"))

    def test_safe_project_name(self):
        name = self.ws._safe_project_name("../../etc/passwd")
        self.assertNotIn("/", name)
        self.assertNotIn("..", name)


class TestRendererProjectRoot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from engine.renderer import _safe_project_root
        except Exception as exc:
            raise unittest.SkipTest(f"renderer not importable: {exc}")
        cls.safe_root = staticmethod(_safe_project_root)

    def test_rejects_traversal(self):
        for bad in ("../evil", "a/b", "a\\b", "..", ""):
            with self.assertRaises(Exception):
                self.safe_root(BASE, bad)


if __name__ == "__main__":
    unittest.main()
