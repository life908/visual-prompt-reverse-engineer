#!/usr/bin/env python3
"""validate_visual_dna.py — Schema v2 validator for Visual DNA specifications.

Validates:
    - Top-level contract: schema_version (>=2), scenario, structure_type,
      signature_traits (>=3 items), render_mode, pages (>=1), originality_constraints.
    - Prompt purity: rejects internal style/layout IDs, negative clauses inside
      signature/style traits, local filesystem paths, and unresolved placeholders.
    - Scenario-specific contracts:
      * ecommerce-swap / dual_reference_swap -> replacement_plan (remove_elements,
        inject_subject, keep_invariants)
      * programmatic_layout -> render_ownership + grid capacity & module text
      * series-template -> prompt_composition (style_lock + layout_template +
        content_placeholder) with cross-page normalization check
    - Recreation validation gate when batch_allowed=true.

Usage:
    python3 scripts/validate_visual_dna.py <visual-dna.json>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ALLOWED_SCENARIOS = {
    "social-card",
    "ecommerce-swap",
    "poster-kv",
    "industrial-photo",
    "series-template",
}

ALLOWED_RENDER_MODES = {
    "direct_ai",
    "dual_reference_swap",
    "programmatic_layout",
}

REQUIRED_TOP_LEVEL = [
    "schema_version",
    "scenario",
    "structure_type",
    "signature_traits",
    "render_mode",
    "pages",
    "originality_constraints",
]

FORBIDDEN_ID_PATTERNS = (
    r"#\s*\d{1,3}\b",
    r"\b(?:SC|IG|EC|SB)-\d{2,3}\b",
    r"\b(?:IP|TY|C)-\d{2}\b",
)

LOCAL_PATH_PATTERNS = (
    r"/Users/[^\s\"']+",
    r"[A-Za-z]:\\Users\\[^\s\"']+",
)

NEGATIVE_TRAIT_WORDS = ("避免", "不要", "不准", "禁止", "avoid ", "do not ", "never ")
STYLE_PREFIX_MARKERS = ("风格名称：", "主题色：", "核心风格特征：", "Style Lock:", "Palette:")


def _check_prompt_purity(label: str, text: str, errors: list[str]) -> None:
    if not text.strip():
        return

    for pattern in FORBIDDEN_ID_PATTERNS:
        hit = re.search(pattern, text)
        if hit:
            errors.append(f"{label} contains forbidden internal ID '{hit.group(0)}'; use natural language instead")

    for pattern in LOCAL_PATH_PATTERNS:
        hit = re.search(pattern, text)
        if hit:
            errors.append(f"{label} contains local absolute path '{hit.group(0)}'")

    if re.search(r"\b(TODO|FIXME)\b", text):
        errors.append(f"{label} contains unresolved TODO/FIXME marker")

    for marker in ("核心风格特征：", "Core Style Traits:"):
        if marker in text:
            line = text[text.index(marker) :].splitlines()[0].lower()
            for neg in NEGATIVE_TRAIT_WORDS:
                if neg in line:
                    errors.append(
                        f"{label} contains negative word '{neg.strip()}' inside '{marker}'; keep positive visible traits only"
                    )
                    break


def _check_replacement_plan(data: dict[str, Any], errors: list[str]) -> None:
    plan = data.get("replacement_plan")
    if not isinstance(plan, dict):
        errors.append(
            "ecommerce-swap / dual_reference_swap requires top-level 'replacement_plan'"
        )
        return

    remove_elements = plan.get("remove_elements")
    if not isinstance(remove_elements, list) or len(remove_elements) < 2:
        errors.append(
            "replacement_plan.remove_elements must list at least 2 concrete elements to strip (e.g. original product, original text/logo)"
        )

    inject_subject = plan.get("inject_subject")
    if not isinstance(inject_subject, str) or not inject_subject.strip():
        errors.append("replacement_plan.inject_subject must describe the target replacement product/subject")

    keep_invariants = plan.get("keep_invariants")
    if not isinstance(keep_invariants, list) or not keep_invariants:
        errors.append("replacement_plan.keep_invariants must list preserved scene/lighting/layout invariants")


def _check_layout(label: str, page: dict[str, Any], errors: list[str]) -> None:
    layout = page.get("layout")
    if not isinstance(layout, dict):
        errors.append(f"{label}.layout is required when render_mode == 'programmatic_layout'")
        return

    for key in ("rows", "cols", "modules"):
        if key not in layout:
            errors.append(f"{label}.layout missing required field '{key}'")
            return

    rows, cols = layout.get("rows"), layout.get("cols")
    if not isinstance(rows, int) or rows < 1:
        errors.append(f"{label}.layout.rows must be an integer >= 1")
    if not isinstance(cols, int) or cols < 1:
        errors.append(f"{label}.layout.cols must be an integer >= 1")

    modules = layout.get("modules")
    if not isinstance(modules, list) or not modules:
        errors.append(f"{label}.layout.modules must be a non-empty list")
        return

    if isinstance(rows, int) and isinstance(cols, int) and len(modules) > rows * cols:
        errors.append(
            f"{label}.layout has {len(modules)} modules exceeding grid capacity {rows * cols} ({rows}x{cols})"
        )

    for idx, mod in enumerate(modules):
        mpath = f"{label}.layout.modules[{idx}]"
        if not isinstance(mod, dict):
            errors.append(f"{mpath} must be an object")
            continue
        has_text = bool(mod.get("text_lines")) or bool(mod.get("heading")) or bool(mod.get("body"))
        if not has_text:
            errors.append(f"{mpath} has no text content (text_lines / heading / body)")


def _check_series_template(data: dict[str, Any], pages: list[dict[str, Any]], errors: list[str]) -> None:
    comp = data.get("prompt_composition")
    if not isinstance(comp, dict):
        errors.append("series-template requires top-level 'prompt_composition'")
        return

    for field in ("style_lock", "layout_template", "content_placeholder"):
        val = comp.get(field)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"prompt_composition.{field} is required")

    layout_tpl = str(comp.get("layout_template", "") or "")
    placeholder = str(comp.get("content_placeholder", "") or "")

    for marker in STYLE_PREFIX_MARKERS:
        if marker in layout_tpl:
            errors.append(
                f"prompt_composition.layout_template must not embed style lock marker '{marker}'"
            )

    if placeholder and placeholder not in layout_tpl:
        errors.append(
            f"prompt_composition.layout_template must contain content_placeholder '{placeholder}'"
        )

    normalized_prompts: set[str] = set()
    for page in pages:
        if not isinstance(page, dict):
            continue
        pid = page.get("page_id", "?")
        slot_val = str(page.get("content_slot", "") or "").strip()
        if not slot_val:
            errors.append(f"pages[{pid}].content_slot is required in series-template mode")
        prompt_text = str(page.get("prompt_zh") or page.get("prompt_en") or "")
        if slot_val and placeholder and slot_val in prompt_text:
            normalized_prompts.add(prompt_text.replace(slot_val, placeholder))

    if len(normalized_prompts) > 1:
        errors.append(
            f"series-template pages differ after normalizing content_slot ({len(normalized_prompts)} variants)"
        )


def _check_recreation_validation(data: dict[str, Any], errors: list[str]) -> None:
    val = data.get("recreation_validation")
    if val is None:
        return
    if not isinstance(val, dict):
        errors.append("recreation_validation must be an object")
        return

    if val.get("batch_allowed") is True:
        routes = val.get("candidate_routes")
        if not isinstance(routes, list) or len(routes) < 2:
            errors.append("batch_allowed=true requires at least 2 candidate_routes")
        else:
            formats = {str(r.get("format", "")) for r in routes if isinstance(r, dict)}
            missing_fmt = {"natural_language_modules", "structured_json"} - formats
            if missing_fmt:
                errors.append(
                    "candidate_routes must include both natural_language_modules and structured_json"
                )
            statuses = {str(r.get("status", "")) for r in routes if isinstance(r, dict)}
            if statuses != {"passed"}:
                errors.append("batch_allowed=true requires all candidate_routes status == 'passed'")

        if not val.get("verification_outputs"):
            errors.append("batch_allowed=true requires non-empty verification_outputs")
        if not val.get("gap_report"):
            errors.append("batch_allowed=true requires gap_report")
        if not val.get("winner_route"):
            errors.append("batch_allowed=true requires winner_route")


def validate_visual_dna(data: Any) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Root JSON value must be an object"]}

    for key in REQUIRED_TOP_LEVEL:
        if key not in data:
            errors.append(f"Missing required top-level field: {key}")

    schema_ver = data.get("schema_version")
    if not isinstance(schema_ver, int) or schema_ver < 2:
        errors.append("schema_version must be an integer >= 2")

    scenario = data.get("scenario")
    if scenario not in ALLOWED_SCENARIOS:
        errors.append(f"scenario must be one of {sorted(ALLOWED_SCENARIOS)}")

    render_mode = data.get("render_mode")
    if render_mode not in ALLOWED_RENDER_MODES:
        errors.append(f"render_mode must be one of {sorted(ALLOWED_RENDER_MODES)}")

    traits = data.get("signature_traits")
    if not isinstance(traits, list) or len(traits) < 3:
        errors.append("signature_traits must be a list with at least 3 concrete visual traits")
    else:
        for i, trait in enumerate(traits):
            if not isinstance(trait, str) or not trait.strip():
                errors.append(f"signature_traits[{i}] must be a non-empty string")
            else:
                low = trait.lower()
                for neg in NEGATIVE_TRAIT_WORDS:
                    if neg in low:
                        errors.append(
                            f"signature_traits[{i}] contains negative phrasing '{neg.strip()}'; describe positive visible traits"
                        )
                        break

    constraints = data.get("originality_constraints")
    if not isinstance(constraints, list) or not constraints:
        errors.append("originality_constraints must be a non-empty list")

    pages = data.get("pages")
    if not isinstance(pages, list) or not pages:
        errors.append("pages must be a non-empty list")
        pages = []

    for idx, page in enumerate(pages):
        if not isinstance(page, dict):
            errors.append(f"pages[{idx}] must be an object")
            continue
        pid = page.get("page_id", f"idx_{idx}")
        label = f"pages[{pid}]"
        if not page.get("page_role"):
            errors.append(f"{label}.page_role is required")

        p_zh = str(page.get("prompt_zh") or "")
        p_en = str(page.get("prompt_en") or "")
        if not p_zh.strip() and not p_en.strip():
            errors.append(f"{label} must define at least one of prompt_zh or prompt_en")
        _check_prompt_purity(f"{label}.prompt_zh", p_zh, errors)
        _check_prompt_purity(f"{label}.prompt_en", p_en, errors)

        if render_mode == "programmatic_layout":
            _check_layout(label, page, errors)

    if scenario == "ecommerce-swap" or render_mode == "dual_reference_swap":
        _check_replacement_plan(data, errors)

    if render_mode == "programmatic_layout":
        ownership = data.get("render_ownership")
        if not isinstance(ownership, dict):
            errors.append("render_mode == 'programmatic_layout' requires top-level render_ownership")
        else:
            for k in ("model", "layout", "rule"):
                if not ownership.get(k):
                    errors.append(f"render_ownership.{k} is required")

    if scenario == "series-template":
        _check_series_template(data, [p for p in pages if isinstance(p, dict)], errors)

    _check_recreation_validation(data, errors)

    if errors:
        return {"ok": False, "errors": errors}

    return {
        "ok": True,
        "schema_version": schema_ver,
        "scenario": scenario,
        "render_mode": render_mode,
        "page_count": len(pages),
        "signature_trait_count": len(traits) if isinstance(traits, list) else 0,
    }


def main(argv: list[str] | None = None) -> int:
    path = Path(argv[0]) if argv else (Path(sys.argv[1]) if len(sys.argv) > 1 else Path("visual-dna.json"))
    if not path.is_file():
        print(json.dumps({"ok": False, "errors": [f"File not found: {path}"]}, ensure_ascii=False))
        return 1

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"ok": False, "errors": [f"Invalid JSON: {exc}"]}, ensure_ascii=False))
        return 1

    report = validate_visual_dna(data)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
