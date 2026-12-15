# 反推提示词闭环验证规范（Recreation Validation）

反推不是“写完一段提示词就结束”。只有经过实际出图验证、确认结构与风格还原有效后，才能将提示词投入批量 SKU 生产或系列内容流水线。

---

## 六步验证闭环

1. **量化读图与逐字转录**：先运行 `scripts/probe.py` 获取精确宽高比、色板与 `strip_1..4.png` 放大图，完成 A–E 五段读图笔记，形成对比基准。
2. **双路线候选**：同一目标图至少输出两条候选执行路线，写入 `recreation_validation.candidate_routes`：
   - **Route A (`natural_language_modules`)**：按视觉分区比例、空间方位与换品清单组织的自然语言提示词；
   - **Route B (`structured_json`)**：从 `visual-dna.json` 的结构化槽位与坐标约束编译出的严谨规格提示词。
3. **生成验证图**：两条路线使用同一组参考图分别生图（如保存至 `verification/p01-route-a.png`、`verification/p01-route-b.png`）。
4. **输出差距报告（`gap_report`）**：将验证图与参考原图并排比对，逐项检查 7 个维度：
   - `structural_gap`：分区占比、行列数与主视觉体量是否一致；
   - `subject_fidelity_gap`（换品/工业图重点）：自家产品轮廓、端口、材质或爆炸拆解中心本体是否保真；
   - `lighting_and_continuity_gap`：光影方向、接触投影、背景环境连续性是否自然融图；
   - `typography_readability_gap`：文字层级、对齐、重点高亮及错字率是否达标；
   - `style_gap`：主媒介、描边粗细、HEX 色板、质感纹理是否一致；
   - `forbidden_element_gap`：是否残留竞品 Logo、旧品零件、原作者水印或错乱伪字；
   - `next_prompt_revision`：针对上述差距的**句子级修改建议**。
5. **选出胜出路线**：选定表现更稳的一条作为 `winner_route`，发现局部瑕疵则查 [symptom-fix.md](symptom-fix.md) 做句级微调并重测。
6. **封面后置原则（针对多页轮播）**：若封面包含多张内页预览缩略图，必须等至少 3 张内页验证图通过后，再把内页成品作为参考垫图去生成封面。

---

## 批量放行硬闸门

在 `validate_visual_dna.py` 中，只要声明 `"batch_allowed": true`，校验器将强制检查：
- `candidate_routes` 至少包含 `natural_language_modules` 与 `structured_json` 两条路线，且 `status` 均为 `"passed"`；
- `verification_outputs` 非空；
- `gap_report` 非空；
- `winner_route` 已明确选定。

未过验证闸门的模板严禁用于大批量生成，以免成批废图浪费算力与人工审校时间。
