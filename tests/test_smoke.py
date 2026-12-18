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


class TestShortsHook(unittest.TestCase):
    def test_pick_hook_prefers_question_and_shock(self):
        from engine.shorts import pick_hook
        clips = [
            {"text": "Welcome back to AstroLab, today we discuss orbits.",
             "doc_emotion": "neutral", "friend_emotion": "neutral"},
            {"text": "Wait — what if time literally stops at the event horizon?",
             "doc_emotion": "excited", "friend_emotion": "shocked"},
            {"text": "In 1916 Schwarzschild published his solution.",
             "doc_emotion": "neutral", "friend_emotion": "neutral"},
        ]
        idx, score = pick_hook(clips)
        self.assertEqual(idx, 1)
        self.assertGreater(score, 0)

    def test_pick_hook_empty_raises(self):
        from engine.shorts import pick_hook
        with self.assertRaises(ValueError):
            pick_hook([])


class TestCitationCards(unittest.TestCase):
    def test_insert_and_dedupe(self):
        from engine.pipeline import insert_citation_cards
        clips = [
            {"mode": "two_shot", "text": "A", "citation": "Ref: Schwarzschild (1916)"},
            {"mode": "two_shot", "text": "B", "citation": "Ref: Schwarzschild (1916)"},
            {"mode": "two_shot", "text": "C", "citation": ""},
        ]
        out = insert_citation_cards(clips)
        cards = [c for c in out if c.get("mode") == "chapter_card"]
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["whiteboard_text"], "Ref: Schwarzschild (1916)")
        self.assertEqual(len(out), 4)


class TestRenderQueue(unittest.TestCase):
    def test_add_and_list(self):
        import tempfile
        from engine.render_queue import add_job, list_jobs
        with tempfile.TemporaryDirectory() as td:
            job = add_job(td, {"topic": "Dark matter", "project_name": "dm"})
            self.assertEqual(job["status"], "pending")
            jobs = list_jobs(td)
            self.assertEqual(len(jobs), 1)
            self.assertEqual(jobs[0]["project_name"], "dm")


class TestSimLibrary(unittest.TestCase):
    def test_params_clamped_and_injected_as_json(self):
        from engine.sim_library import SIM_NAMES, get_sim_code

        code = get_sim_code("orbit", {"eccentricity": 99, "speed": -5, "a": "evil"})
        self.assertIn('"eccentricity": 0.8', code)
        self.assertIn('"speed": 0.2', code)
        self.assertNotIn("evil", code)
        for name in SIM_NAMES:
            self.assertIn("<svg", get_sim_code(name))

    def test_unknown_sim_raises(self):
        from engine.sim_library import get_sim_code

        with self.assertRaises(ValueError):
            get_sim_code("free_form_ai_code")


class TestVoiceQc(unittest.TestCase):
    def _make_wav(self, path, amplitude, seconds=1.0, rate=16000):
        import array
        import math
        import wave

        frames = array.array("h", [
            int(amplitude * 32767 * math.sin(2 * math.pi * 220 * i / rate))
            for i in range(int(rate * seconds))
        ])
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(rate)
            wf.writeframes(frames.tobytes())

    def test_analyze_and_outliers(self):
        import tempfile
        from pathlib import Path

        from engine.voice_qc import analyze_clips_audio, analyze_wav, normalize_wav

        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            loud, quiet = td / "loud.wav", td / "quiet.wav"
            self._make_wav(loud, 0.8)
            self._make_wav(quiet, 0.02)
            metrics = analyze_wav(loud)
            self.assertAlmostEqual(metrics["duration_sec"], 1.0, places=2)
            self.assertGreater(metrics["rms_dbfs"], -12)
            report = analyze_clips_audio([loud, quiet, loud])
            self.assertTrue(any("quiet" in o["path"] for o in report["outliers"]))
            out = normalize_wav(quiet, td / "norm.wav", target_dbfs=-16.0)
            self.assertTrue(out.exists())
            self.assertGreater(analyze_wav(out)["rms_dbfs"], analyze_wav(quiet)["rms_dbfs"])


class TestAnalytics(unittest.TestCase):
    def test_retention_drop_offs_and_chapters(self):
        import tempfile
        from pathlib import Path

        from engine.analytics import analyze_retention

        rows = ["Elapsed time (seconds),Audience retention (%)"]
        for t in range(0, 601, 10):
            if t <= 30:
                r = 100 - t * 0.5
            elif t < 300:
                r = 85 - (t - 30) * 0.05
            elif t < 340:
                r = 71.5 - (t - 300) * 0.8  # sharp boredom drop
            else:
                r = 39.5 - (t - 340) * 0.03
            rows.append(f"{t},{r:.1f}")
        with tempfile.TemporaryDirectory() as td:
            csv_path = Path(td) / "retention.csv"
            csv_path.write_text("\n".join(rows), encoding="utf-8")
            report = analyze_retention(
                csv_path, chapters=[(0, "Hook"), (280, "Math section"), (420, "Payoff")])
        self.assertGreater(report["hook_retention_30s"], 0.8)
        self.assertTrue(report["drop_offs"])
        self.assertEqual(report["drop_offs"][0]["chapter"], "Math section")
        self.assertTrue(any("Boredom point" in r for r in report["recommendations"]))
