#!/usr/bin/env python3
"""probe.py — Quantified image metering before visual prompt reverse-engineering.

Usage:
    python3 scripts/probe.py <image_path> <out_dir> [--strips 4] [--json]

Outputs:
    1. Image dimensions, aspect ratio, and nearest commercial aspect ratio
       (1:1, 4:5, 3:4, 2:3, 16:9, 9:16).
    2. Top-8 MEDIANCUT color palette with HEX codes, area ratios, and accent flags.
    3. Overlapped horizontal inspection strips (strip_1..N.png) upscaled 2x when
       width < 1000px so small typography, badges, and surface textures stay crisp.
"""
from __future__ import annotations

import argparse
import colorsys
import json
import sys
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "Pillow is required for probe.py. Install with: pip install Pillow"
    ) from exc


ASPECT_TARGETS: list[tuple[str, float]] = [
    ("1:1", 1.0),
    ("4:5", 4.0 / 5.0),
    ("3:4", 3.0 / 4.0),
    ("2:3", 2.0 / 3.0),
    ("16:9", 16.0 / 9.0),
    ("9:16", 9.0 / 16.0),
]


def _nearest_aspect(ratio: float) -> str:
    return min(ASPECT_TARGETS, key=lambda item: abs(item[1] - ratio))[0]


def _classify_color(r: int, g: int, b: int, share: float) -> str:
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    del h
    if share >= 0.25:
        return "dominant_bg_or_surface"
    if s >= 0.55 and 0.01 <= share < 0.15 and 0.2 <= l <= 0.8:
        return "accent_highlight"
    if share < 0.02 and s < 0.25:
        return "anti_alias_noise_candidate"
    return "supporting_tone"


def probe_image(
    image_path: Path,
    out_dir: Path,
    strips: int = 4,
    colors: int = 8,
) -> dict[str, Any]:
    if not image_path.is_file():
        raise FileNotFoundError(f"Image not found: {image_path}")
    if strips < 1 or strips > 12:
        raise ValueError("strips must be between 1 and 12")

    out_dir.mkdir(parents=True, exist_ok=True)

    im = Image.open(image_path).convert("RGB")
    w, h = im.size
    ratio = w / h
    nearest = _nearest_aspect(ratio)

    small_w = min(200, max(32, w))
    small_h = max(1, round(small_w * h / w))
    small = im.resize((small_w, small_h))
    quantized = small.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    raw_palette = quantized.getpalette() or []
    color_counts = sorted(quantized.getcolors() or [], reverse=True)
    total_pixels = sum(count for count, _ in color_counts) or 1

    palette_summary: list[dict[str, Any]] = []
    for count, idx in color_counts:
        r, g, b = raw_palette[idx * 3 : idx * 3 + 3]
        share = count / total_pixels
        palette_summary.append(
            {
                "hex": f"#{r:02X}{g:02X}{b:02X}",
                "rgb": [r, g, b],
                "share": round(share, 4),
                "share_pct": f"{share:.1%}",
                "role_hint": _classify_color(r, g, b, share),
            }
        )

    step = h / strips
    pad = int(step * 0.1)
    scale = 2 if w < 1000 else 1
    strip_paths: list[str] = []
    for k in range(strips):
        top = max(0, int(k * step) - pad)
        bot = min(h, int((k + 1) * step) + pad)
        crop = im.crop((0, top, w, bot))
        if scale > 1:
            crop = crop.resize((w * scale, (bot - top) * scale), Image.Resampling.LANCZOS)
        strip_file = out_dir / f"strip_{k + 1}.png"
        crop.save(strip_file)
        strip_paths.append(str(strip_file))

    return {
        "image": str(image_path),
        "width": w,
        "height": h,
        "aspect_ratio": round(ratio, 4),
        "nearest_standard_aspect": nearest,
        "upscale_factor_for_strips": scale,
        "palette": palette_summary,
        "strips": strip_paths,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Quantified visual metering: dimensions, MEDIANCUT palette, and inspection strips."
    )
    parser.add_argument("image_path", help="Path to source reference image")
    parser.add_argument("out_dir", help="Directory to write strip_1..N.png")
    parser.add_argument("--strips", type=int, default=4, help="Number of horizontal strips (default: 4)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of text summary")
    args = parser.parse_args(argv)

    result = probe_image(Path(args.image_path), Path(args.out_dir), strips=args.strips)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(
        f"Dimensions: {result['width']}x{result['height']} | "
        f"Ratio: {result['aspect_ratio']:.3f} (nearest {result['nearest_standard_aspect']})"
    )
    print("Top-8 Palette:")
    for item in result["palette"]:
        print(f"  {item['hex']}  {item['share_pct']:>6}  [{item['role_hint']}]")
    print(f"Saved {len(result['strips'])} strips ({result['upscale_factor_for_strips']}x) to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
