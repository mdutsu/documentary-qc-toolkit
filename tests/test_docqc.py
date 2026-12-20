import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import docqc


class LoudnormParsingTests(unittest.TestCase):
    def test_parse_loudnorm(self):
        stderr = """
        [Parsed_loudnorm_0 @ 0x123]
        {
            "input_i" : "-14.25",
            "input_tp" : "-1.80",
            "input_lra" : "6.10",
            "input_thresh" : "-24.50"
        }
        """
        result = docqc.parse_loudnorm(stderr)
        self.assertEqual(result["integrated_lufs"], -14.25)
        self.assertEqual(result["true_peak_dbtp"], -1.80)


class EvaluationTests(unittest.TestCase):
    def test_passing_metadata(self):
        metadata = {
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 1920,
                 "height": 1080, "avg_frame_rate": "30/1"},
                {"codec_type": "audio", "codec_name": "aac",
                 "sample_rate": "48000", "channels": 2},
            ],
            "format": {"duration": "600.0"},
        }
        loudness = {
            "integrated_lufs": -14.2,
            "true_peak_dbtp": -1.8,
            "loudness_range_lu": 7.0,
            "threshold_lufs": -24.0,
        }
        checks = docqc.evaluate(
            metadata, loudness, min_width=1280, min_height=720,
            min_sample_rate=44100, target_lufs=-14.0,
            lufs_tolerance=1.0, max_true_peak=-1.5,
        )
        self.assertEqual(docqc.verdict(checks), "PASS")

    def test_loud_peak_requires_fix(self):
        metadata = {
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 1920,
                 "height": 1080, "avg_frame_rate": "25/1"},
                {"codec_type": "audio", "codec_name": "aac",
                 "sample_rate": "48000", "channels": 2},
            ],
            "format": {"duration": "60.0"},
        }
        loudness = {
            "integrated_lufs": -14.0,
            "true_peak_dbtp": -0.2,
            "loudness_range_lu": 5.0,
            "threshold_lufs": -24.0,
        }
        checks = docqc.evaluate(
            metadata, loudness, min_width=1280, min_height=720,
            min_sample_rate=44100, target_lufs=-14.0,
            lufs_tolerance=1.0, max_true_peak=-1.5,
        )
        self.assertEqual(docqc.verdict(checks), "FIX")


if __name__ == "__main__":
    unittest.main()
