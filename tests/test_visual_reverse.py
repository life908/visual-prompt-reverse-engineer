#!/usr/bin/env python3
"""Unit tests for probe.py, validate_visual_dna.py, and audit_public_release.py."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import audit_public_release  # noqa: E402
import probe  # noqa: E402
import validate_visual_dna  # noqa: E402


class TestVisualReverseSkill(unittest.TestCase):
    def test_probe_generates_metrics_palette_and_strips(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            img_path = tmp / "sample_3x4.png"
            out_dir = tmp / "probe_out"

            im = Image.new("RGB", (600, 800), (31, 36, 43))
            draw = ImageDraw.Draw(im)
            draw.rectangle([60, 60, 540, 220], fill=(248, 250, 252))
            draw.rectangle([420, 260, 540, 320], fill=(249, 115, 22))
            im.save(img_path)

            result = probe.probe_image(img_path, out_dir, strips=4)
            self.assertEqual(result["width"], 600)
            self.assertEqual(result["height"], 800)
            self.assertEqual(result["nearest_standard_aspect"], "3:4")
            self.assertEqual(result["upscale_factor_for_strips"], 2)
            self.assertEqual(len(result["strips"]), 4)
            for strip_path in result["strips"]:
                self.assertTrue(Path(strip_path).is_file())
            self.assertGreaterEqual(len(result["palette"]), 2)

    def test_examples_pass_validator(self) -> None:
        for rel in (
            "examples/01-ecommerce-product-swap/visual-dna.json",
            "examples/02-industrial-infographic-card/visual-dna.json",
        ):
            data = json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))
            report = validate_visual_dna.validate_visual_dna(data)
            self.assertTrue(report["ok"], msg=f"{rel} failed: {report}")

    def test_validator_rejects_missing_replacement_and_internal_ids(self) -> None:
        ex_path = REPO_ROOT / "examples/01-ecommerce-product-swap/visual-dna.json"
        broken = json.loads(ex_path.read_text(encoding="utf-8"))
        del broken["replacement_plan"]
        bad_code = "IG" + "-032"
        broken["pages"][0]["prompt_zh"] += f" {bad_code}"
        report = validate_visual_dna.validate_visual_dna(broken)
        self.assertFalse(report["ok"])
        joined = "\n".join(report["errors"])
        self.assertIn("replacement_plan", joined)
        self.assertIn(bad_code, joined)

    def test_validator_checks_series_template_consistency(self) -> None:
        ex_path = REPO_ROOT / "examples/02-industrial-infographic-card/visual-dna.json"
        broken = json.loads(ex_path.read_text(encoding="utf-8"))
        broken["pages"][1]["prompt_zh"] += " 额外漂移句子"
        report = validate_visual_dna.validate_visual_dna(broken)
        self.assertFalse(report["ok"])
        self.assertTrue(any("differ after normalizing" in err for err in report["errors"]))

    def test_programmatic_layout_requires_ownership_and_capacity(self) -> None:
        doc = {
            "schema_version": 2,
            "scenario": "social-card",
            "structure_type": "grid-modules",
            "signature_traits": [
                "2px dark navy card borders",
                "4px hard drop shadow",
                "off-white grid paper texture",
            ],
            "render_mode": "programmatic_layout",
            "render_ownership": {
                "model": ["clean background panels"],
                "layout": ["module headings", "body lines"],
                "rule": "Model outputs no text.",
            },
            "pages": [
                {
                    "page_id": "p01",
                    "page_role": "body",
                    "prompt_zh": "【风格与媒介】扁平矢量卡片。预留2x2纯白空白面板，不出现任何文字。",
                    "layout": {
                        "rows": 1,
                        "cols": 2,
                        "modules": [
                            {"heading": "A", "text_lines": ["line 1"]},
                            {"heading": "B", "text_lines": ["line 2"]},
                            {"heading": "C", "text_lines": ["line 3"]},
                        ],
                    },
                }
            ],
            "originality_constraints": ["No copied logos or copywriting"],
        }
        report = validate_visual_dna.validate_visual_dna(copy.deepcopy(doc))
        self.assertFalse(report["ok"])
        self.assertTrue(any("exceeding grid capacity" in err for err in report["errors"]))

    def test_audit_public_release_is_clean(self) -> None:
        result = audit_public_release.scan_repository(REPO_ROOT)
        self.assertTrue(result["ok"], msg=f"Audit findings: {result['findings']}")
        self.assertEqual(result["finding_count"], 0)

    def test_cli_entrypoints_work(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "audit_public_release.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)


if __name__ == "__main__":
    unittest.main()
