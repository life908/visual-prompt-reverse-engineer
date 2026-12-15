# Visual DNA 结构化输出契约（Schema v2）

`visual-dna.json` 是图像逆向工程的机器可读中间格式，确保任何下游生图脚本或工作流都能稳定复现结构与视觉系统，并通过 `scripts/validate_visual_dna.py` 自动门禁校验。

---

## 1. 顶层必填字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `schema_version` | integer (`>= 2`) | 结构化契约版本，当前为 `2` |
| `scenario` | enum | `social-card` \| `ecommerce-swap` \| `poster-kv` \| `industrial-photo` \| `series-template` |
| `aspect_ratio` | string | 商业画幅，如 `"3:4"`、`"1:1"`、`"16:9"`、`"4:5"` |
| `structure_type` | string | 对齐 SKILL.md 的 16 类骨架名称（如 `exploded-view`、`ecommerce-hero`、`grid-modules`） |
| `signature_traits` | string[] (`>= 3`) | 3–5 条正面可见的“去掉就不像”识别特征，禁止含否定词 |
| `render_mode` | enum | `direct_ai` \| `dual_reference_swap` \| `programmatic_layout` |
| `pages` | object[] (`>= 1`) | 每页独立的视觉规划、槽位与可执行中/英文提示词 |
| `originality_constraints` | string[] (`>= 1`) | 原创与版权隔离约束（禁止照抄原图 Logo、文案、水印等） |

---

## 2. 按场景触发的条件必填字段

### A. 当 `scenario == "ecommerce-swap"` 或 `render_mode == "dual_reference_swap"`
必须提供 `replacement_plan`：
```json
"replacement_plan": {
  "reference_a_role": "Lock camera angle, studio lighting, dark stone surface, and 3-badge layout",
  "reference_b_role": "Lock target portable power station silhouette, port layout, and brand emblem",
  "remove_elements": [
    "Competitor green power station body and handle in center",
    "Competitor brand logo on front panel",
    "Top-left badge text '2000W MAX' and bottom spec strip"
  ],
  "inject_subject": "Our matte charcoal aluminum industrial portable power station from Reference B",
  "keep_invariants": [
    "30-degree side-top rim lighting and contact shadow on dark slate table",
    "Top 20% headline safe zone and right-side 3-row feature callout alignment"
  ]
}
```

### B. 当 `render_mode == "programmatic_layout"`（密排信息图无字底图）
必须提供 `render_ownership`，且每个 `pages[]` 元素必须包含合法的 `layout`（`rows`、`cols`、`modules` 数量不得超过 `rows * cols`）：
```json
"render_ownership": {
  "model": ["background texture", "clean container panels", "minimal line icons"],
  "layout": ["grid topology", "module headings", "body bullet copy", "summary bar"],
  "rule": "Model outputs zero text; all readable copy is overlaid programmatically by layout engine."
}
```

### C. 当 `scenario == "series-template"`（跨页/多 SKU 风格锁模板）
必须提供 `prompt_composition`，且每页填写 `content_slot`：
```json
"prompt_composition": {
  "style_lock": "【风格与媒介】扁平矢量工业技术卡片……（跨页逐字复用）",
  "layout_template": "【版面与分区】顶部20%标题栏，中部2x2参数对比网格，主题围绕{内容}展开……",
  "content_placeholder": "{内容}"
}
```
校验器会验证：`layout_template` 不得夹带风格锁词，且所有页面将 `content_slot` 替换为 `{内容}` 后必须完全一致。

### D. 可选但推荐：`recreation_validation`（批量放行闸门）
若声明 `"batch_allowed": true`，则必须同时提供：
- `candidate_routes`：至少包含 `natural_language_modules` 与 `structured_json` 两条路线，且状态均为 `"passed"`；
- `verification_outputs`：非空的验证图片路径列表；
- `gap_report`：差异评估报告路径；
- `winner_route`：胜出路线标识。

---

## 3. 校验命令

```bash
python3 scripts/validate_visual_dna.py examples/01-ecommerce-product-swap/visual-dna.json
```

校验通过返回 `{"ok": true, ...}` 与退出码 `0`；不通过则返回详细报错列表与退出码 `1`。
