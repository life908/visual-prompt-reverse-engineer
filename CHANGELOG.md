# Changelog

## [1.0.0] - 2026-12-15

### Added
- Standalone open-source release extracted and decoupled from internal production pipelines.
- **Scenario Router** covering 5 visual workflows: `social-card`, `ecommerce-swap`, `poster-kv`, `industrial-photo`, and `series-template`.
- **Upgraded `scripts/probe.py`**: zero-heavy-dependency image metering (aspect ratio matching, 8-color MEDIANCUT palette with accent detection, overlapped 2x upscaled horizontal strips, optional `--json` output).
- **Rewritten `scripts/validate_visual_dna.py`**: schema v2 structural validator supporting dual-reference product replacement (`replacement_plan`), three-part series templates (`prompt_composition`), programmatic layout ownership, and two-route recreation validation gates.
- **New `scripts/audit_public_release.py`**: automated sanitization & privacy linter blocking internal keywords, local paths, and secret tokens.
- **Playbooks & Guides**: `references/scenario-playbooks.md`, `references/prompt-template.md`, `references/output-contract.md`, `references/output-report.md`, `references/recreation-validation.md`, and 14-row `references/symptom-fix.md`.
- **End-to-End Examples & Unit Tests**: `examples/01-ecommerce-product-swap/`, `examples/02-industrial-infographic-card/`, and `tests/test_visual_reverse.py`.
