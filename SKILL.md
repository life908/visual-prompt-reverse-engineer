---
name: visual-prompt-reverse-engineer
description: Visual reverse-engineering and prompt decompilation skill for AI image generation and multi-scenario commercial remixing. Extracts quantified dimensions, color palettes, layout skeletons, signature visual traits, and Visual DNA JSON from reference images—routing intelligently across social media cards, e-commerce product swaps (replacing competitor products with your own), brand/expo posters, industrial product photography & exploded diagrams, and reusable series templates. Never copies copyrighted logos, watermarks, or source copywriting.
metadata:
  version: "1.0.0"
  license: MIT
  author: Wen Xu (zhizaofde.com)
---

# Visual Prompt Reverse Engineer

> **核心理念**：AI 生图不稳定的本质，不是模型“听不懂”，而是你拿「高级感 / 科技感 / 商业风」这类抽象形容词指挥它。
> 把好图当成机械零件来测绘——先量化尺寸与色值，再定骨架与识别特征，明确渲染分工与防残留替换清单——AI 才能照图施工。

本 Skill 是通用的视觉逆向工程层，适用于 **新媒体图文模仿创作、竞品电商图换自家产品、品牌海报/展会主视觉复刻、工业棚拍与爆炸拆解图、多 SKU/系列风格锁沉淀**。

> **模型适配性**：本 Skill 针对多模型环境做了工程化降槛——因为 `probe.py` 提前把尺寸比例、HEX 色板与局部放大切片定量化，且 `validate_visual_dna.py` 与 `symptom-fix.md` 锁死了空间与清除约束，**不仅兼容 Claude / Gemini / GPT，也深度适配国产大模型（GLM、DeepSeek 均可直接跑出稳定高质量的提示词与换品方案）**。

---

## 第 0 步：客户需求判定与场景路由（Scenario Router）

收到参考图和客户需求后，**禁止直接套用单一模板**。必须先根据使用目标判定属于以下哪一类场景（详见 [references/scenario-playbooks.md](references/scenario-playbooks.md)）：

| 场景代号 | 客户真实需求信号 | 拆解重心 | 默认渲染路线 (`render_mode`) |
|---|---|---|---|
| `social-card` | 模仿小红书/公众号/知乎爆款知识卡片、清单图、科普信息图 | 版面分区占比、模块行列数、字号梯度、图文一体 vs 密排程序化排版 | `direct_ai`（字少/图文一体）或 `programmatic_layout`（密排中文防乱码） |
| `ecommerce-swap` | 看中竞品电商主图/详情页场景，想把中间产品换成自家产品图、改卖点文案 | 原图空间透视与光影锚点 + **双图融合协议** + 逐项清除旧产品/旧标语清单 | `dual_reference_swap` |
| `poster-kv` | 展会易拉宝、新品发布会海报、招商/宣传主视觉复刻 | 视觉焦点占比、文字安全区留白、标题冲击力与主副标题对比 | `direct_ai`（或无字底图 + 后期叠加） |
| `industrial-photo` | 工业产品棚拍布光、金属/注塑材质质感、**产品爆炸拆解图**、实测对比图 | 机位俯仰角（如斜 45° 俯视）、光源方向与高光反射、组件方位括注与防堆叠约束 | `direct_ai` |
| `series-template` | 做 10+ 张同风格系列图、多本读书卡或整套 SKU 详情图，要求跨页风格零漂移 | **风格锁（Style Lock）+ 版式骨架 + `{内容}` 占位符**三段物理分离 | `direct_ai`（三段式模板） |

---

## 第 1 步：量化读图（先量再看）

当图片在本地文件系统时，先运行 `probe.py` 拿确切尺寸、比例、主色分布与局部放大条，**禁止仅凭肉眼估算小字和色值**：

```bash
python3 scripts/probe.py <图片路径> <输出目录>
# 可选参数：--strips 4 --json
```

脚本自动完成三件事：
1. 输出精确像素尺寸、宽高比及最接近的商业标准画幅（`1:1` / `4:5` / `3:4` / `2:3` / `16:9` / `9:16`）。
2. 用 MEDIANCUT 提取 **8 色主色表**（HEX + 面积占比 + 角色提示）：
   - 面积 `~1%` 且饱和度低、贴近大色块的，多为抗锯齿噪点，忽略；
   - 面积小（`1%–15%`）但高饱和度跳跃的颜色（荧光黄、警示红、品牌橙），通常是核心强调色，**必须保留**。
3. 切出 4 张带 10% 重叠缓冲的横向局部放大图 `strip_1..4.png`（宽度 `<1000px` 自动 2× 放大），逐张读取小字、角标、铭牌、材质纹理和阴影边界。

---

## 第 2 步：判定骨架类型（16 类商业与工业骨架）

先定性这张图属于哪类结构骨架，再拆局部细节（都不像时按实际分区描述，不要硬套）：

| 类别 | 骨架名称 (`structure_type`) | 识别特征 |
|---|---|---|
| 图文卡片 | `headline-list`（大标题 + 清单） | 顶部大标题，下方 3–8 条带序号或图标的条目 |
| 图文卡片 | `grid-modules`（网格模块） | 2×2、2×3 等大卡片，每格小标题 + 几行短句 |
| 图文卡片 | `side-by-side`（左右对比） | 左右两栏（✅/❌、改造前/后、A vs B），中线或色块分隔 |
| 图文卡片 | `flow-steps`（流程/步骤） | 箭头或连线串起 3–6 个节点，横向、纵向或 S 形 |
| 图文卡片 | `center-radiation`（中心辐射） | 中央核心主题，四周发散分支，类思维导图 |
| 图文卡片 | `timeline`（时间线） | 一条轴线，节点与说明交替排在两侧或一侧 |
| 图文卡片 | `pyramid`（金字塔/层级） | 自上而下或自下而上的分层递进结构 |
| 图文卡片 | `scene-embedded`（场景嵌入） | 一整幅连续插画，标注卡片直接贴在画中物体旁互相指认 |
| 图文卡片 | `top-image-bottom-text`（上图下文） | 上半部分主插画/产品图，下半部分纯文字解释区 |
| 图文卡片 | `quote-card`（金句/书摘） | 大段引文居中，高留白，极简装饰 |
| 图文卡片 | `data-card`（数据看板） | 大号数字或统计图表占据绝对视觉中心 |
| 商业/电商 | `ecommerce-hero`（电商主图/场景图） | 产品居中或三分点斜置，周围配场景道具、光影与角标卖点 |
| 商业/电商 | `feature-callout`（卖点标注图） | 清晰产品图 + 3–5 条引线指向局部特征配短标题（如防水/耐高温） |
| 工业视觉 | `exploded-view`（工业爆炸拆解图） | 中央完整成品斜 45° 俯视 + 拆解零件按方位散开并以虚线指回装配位 |
| 工业视觉 | `benchmark-split`（实测对比图） | 同机位分屏/画中画对比工艺精度、表面光洁度或测试数据 |
| 品牌海报 | `poster-kv`（展会/新品海报） | 强视觉主图占 60%+，明确天地留白与安全区用于大标题和行动号召 |

**一组图（轮播或同系列多页）先找共性**：跨页不变的配色、字体气质、边框/投影、光照方向进 **风格锁（`style_lock`）**；每页变化的主体、模块数、文案进 **内容槽位（`content_slots`）**。

---

## 第 3 步：五段法写读图笔记（先数结构，再拆风格）

按以下 A–E 五段逐项记录读图结论：

- **A. 画布（Canvas）**：宽高比、背景类型（纯色 / 渐变 / 纸纹 / 棚拍无缝背景 / 真实车间环境）、外边距占宽百分比、内容是直排背景还是浮于圆角卡片上。
- **B. 版面结构（Layout）**：自上而下或按象限切块，每块标明**高度/面积百分比**（如「顶部 18% 为主标题区」「中部 55% 为斜 45° 产品主体区」）、行列数、对齐方式与阅读顺序。
- **C. 文字逐字转录（Typography & Copy）**：完整抄录原图所有可见文字（含小字、角标、单位、页码），标注字号层级、字体气质（粗黑体 / 工业无衬线 / 圆体 / 手写体）与强调手法（色块底、描边、荧光划痕、数字放大），记录各槽位字数上限。
- **D. 风格、材质与光影（Style, Material & Lighting）**：
  - **只选一个主媒介**（如商业棚拍摄影 / 3D 工业渲染 / 扁平矢量 / 水彩手绘 / 彩铅），严禁把互斥媒介词堆进同一句；
  - 写清材质（拉丝铝、磨砂 ABS、哑光铜版纸等）、光源方向与阴影类型（柔光箱顶侧光、4px 硬投影、环境反射）；
  - 列出 3–6 个实测 HEX 色值并注明各自角色与面积占比。
- **E. 识别特征（`signature_traits`，核心中的核心）**：挑 **3–5 条「去掉它就完全不像这张图」** 的具体视觉锚点（例如「所有卖点框带 3px 深灰硬投影」「右上角始终有 12° 倾斜橙色参数徽章」「冷调金属工作台带 30° 侧逆轮廓光」）。写提示词时放在最前面、写得最具体。

---

## 第 4 步：渲染分流与防乱码/防残留决策

### 4.1 中文文字渲染两条路（防止大模型出乱码）

- **`direct_ai`（图文一体直出）**：适用于**标题 + 3–5 个短词/卖点气泡、字号大、单条 ≤12 字**的封面、海报、卖点标注图与轻量知识卡。提示词末尾明确图文一体约束，控制每条字数上限。
- **`programmatic_layout`（无字底图 + 程序排版）**：适用于**多格密排中文信息图（如 2×3 格子、大量参数表、小字注释）**。扩散模型无法稳定画对十几个小模块汉字，必须：
  1. 在 `prompt_zh` / `prompt_en` 中显式声明**不出任何文字**（`画面不出现任何文字、字母、数字或水印，预留大面积干净空白面板用于后期叠加排版`）；
  2. 在 `visual-dna.json` 中填写完整的 `layout`（`rows` / `cols` / `modules`）与 `render_ownership`，由外部排版器叠字。

### 4.2 竞品电商图换自家产品：`dual_reference_swap`（双图融合协议）

当客户要拿“竞品爆款详情图/场景图”换成“自家产品”时，**禁止只传一张竞品图靠文字瞎编自家产品外观**，必须走双参考图协议（详参 [references/scenario-playbooks.md](references/scenario-playbooks.md)）：

- **图 1（参考场景图）**：只借用它的构图机位、背景环境、布光方向、色彩氛围与版式占位；
- **图 2（自家产品实拍图/白底图）**：严格锁定自家产品的外形轮廓、结构比例、按键/接口位置、材质质感与自有品牌标识；
- **防残留「全部替换」清单（强制逐条点名）**：模型天生倾向保留图 1 的旧产品和文字，必须在提示词里**逐一列出原图中所有要清除的物体和文字**（如“原图中央的黑色竞品充电宝、原图右上方白色英文标语、原图右下角蓝色认证图标、原图产品表面的旧品牌 Logo 全部移除，不得保留”）。

---

## 第 5 步：编译可执行提示词与结构化 JSON

1. **提示词写作模板**：按 [references/prompt-template.md](references/prompt-template.md) 组织执行串（风格与主媒介前置 → `signature_traits` 正向可见特征 → 数字化版面比例 → 画面主体与替换清单 → 干净收尾）。
   - **禁止使用抽象空词**（高级感、大气、ins 风、质感拉满）；
   - **禁止在特征描述里塞否定词**，负向排除集中在末尾要求段，少而准；
   - **禁止出现内部编号或本地路径**。
2. **系列复刻走三段式**（`scenario: "series-template"`）：将提示词拆为 `style_lock`（跨页逐字不变） + `layout_template`（含 `{内容}` 占位符，不混入风格词） + 每页独立 `content_slot`。
3. **结构化 JSON 校验**：按 [references/output-contract.md](references/output-contract.md) 生成 `visual-dna.json` 并跑校验门禁：

```bash
python3 scripts/validate_visual_dna.py <visual-dna.json>
```

---

## 第 6 步：验证闭环与症状句级修复

反推不是“写完提示词就交差”。批量出图前必须执行验证闭环（详见 [references/recreation-validation.md](references/recreation-validation.md)）：

1. **双路线出验证图**：至少对比自然语言模块化提示词（Route A）与结构化规格提示词（Route B）的出图效果；
2. **逐项做差距比对**：检查骨架比例、产品结构保真度、光影融合度、文字可读性、以及是否残留竞品元素/水印；
3. **遇错用症状表精准手术，不整段重写**：生成结果偏了，把成图与原图并排对比，查 [references/symptom-fix.md](references/symptom-fix.md)（含爆炸拆解图防逐层堆叠、电商换品透视/光照不融、系列图漂移等 14 类高频症状的句级改法），改完重跑 `validate_visual_dna.py`。

---

## 交付输出格式（固定五段）

向用户交付可读反推报告时，严格按 [references/output-report.md](references/output-report.md) 的五段顺序输出，**测试提示段不得省略**：
1. **读图结论**（场景类型 + 骨架类型 + ASCII 结构简图 + 3–5 条识别特征 + HEX 配色表）
2. **复刻提示词**（验证读图准确度的基础执行串）
3. **换品 / 换内容提示词**（含「保持不变 / 全部清除 / 替换为」清单）
4. **可复用模板**（`style_lock` + 带字数上限的槽位骨架 + 弹性规则）
5. **测试提示**（最易翻车点及降级预案）

---

## 原创与版权红线

- **严禁直接复制或发布**：原图的具体文案、原作者水印、竞品品牌名称与 Logo、专利外观设计抄袭、独家 IP 角色形象。
- **只学习与提取**：构图拓扑、光影布设、色彩体系、材质语法与信息层级逻辑。
- **工业与商业交付前自检**：确认最终出图中所有文字、参数指标与产品外观 100% 属于己方真实产品，不虚构认证标识（如未认证的 CE/UL/FDA 徽标不得随意保留）。
