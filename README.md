# Visual Prompt Reverse Engineer（图片反推提示词工程 Skill）

> **把 AI 绘图从“玄学抽盲盒”变成“照工程图纸施工”。**
> 面向**新媒体图文复刻 · 竞品电商图换自家产品 · 工业产品棚拍与爆炸拆解图 · 品牌/展会海报**的通用视觉逆向工程 Skill。

维护者：**徐汶（老徐聊工厂AI）** · 大连理工大学机械设计制造及其自动化 · 外贸工厂 AI 落地工程师（FDE）
官方网站：https://zhizaofde.com · 配套知识库：https://github.com/life908/china-manufacturing-knowledge-base

**觉得有用，请点右上角 Star：收藏项目、支持作者。** 你的 Star 能让更多制造业和做图文设计的朋友避开 AI 生图返工的坑。

---

## 为什么做这个 Skill？

很多工厂老板、电商美工和自媒体运营用 AI 作图时，常卡在四个死胡同：
1. **只会写抽象形容词**：“给我一张高级感、科技感、大气的工业产品海报” → 模型每次随机抽风，根本没法复现同行爆款的结构。
2. **竞品场景不错，但换不了自家产品**：把竞品图和自家产品一起喂给模型，结果不是产品比例畸形，就是旧 Logo、旧文字、旧外壳残留在图上。
3. **密排中文信息图必出乱码**：直接让模型把十几个参数格子连字带画一起生成，十有八九变成“天书错别字”。
4. **系列图越出越飘**：第 1 张和第 5 张画风完全不像同一个品牌的。

这个 Skill 不靠“碰运气式提示词”，而是像机械制图员一样，先把参考图拆解成**可量化、可校验、可局部手术修复**的工程规格（`Visual DNA`）。

### 原生适配国产大模型（GLM / DeepSeek 均可跑出很好效果）

很多团队担心提示词 Skill 离开海外闭源大模型就失效。本工具包把最容易漂移的**像素比例测绘、MEDIANCUT 8 色提取、局部切条放大（`probe.py`）和结构校验（`validate_visual_dna.py`）**全部下沉到了确定性 Python 代码与结构化规则里，**专门适配国产大模型**：实测使用 **GLM**（视觉读图+结构化编译）和 **DeepSeek**（骨架拆解+双图换品提示词编译与症状修复），都能稳定跑出高质量、零残留的可执行提示词，中小制造企业无需高昂海外接口成本即可直接落地。

---

## 五大核心应用场景（Scenario Router）

根据你的真实业务需求，Skill 会自动路由到对应拆解与生成剧本：

| 场景代号 | 你想解决的问题 | Skill 怎么帮你拆解 |
|---|---|---|
| `social-card` | 模仿小红书 / 公众号 / 知乎爆款知识卡片、避坑清单 | 量化分区占比与行列数，自动裁决「图文一体直出」还是「无字底图 + 程序叠字」防乱码 |
| `ecommerce-swap` | 看中竞品电商主图 / 详情页氛围，想**换成自家产品** | 走**双图融合协议**（图 A 锁构图光影 + 图 B 锁自家产品真身）+ 强制「逐项清除原品与旧文案」清单 |
| `poster-kv` | 展会易拉宝、新品发布会海报、招商主视觉复刻 | 提取主视觉占比与天地/左右文字安全区留白，预留后期排版叠加空间 |
| `industrial-photo` | 工业产品棚拍布光、金属/注塑材质、**产品爆炸拆解图** | 锁定布光几何角度与材质反射；针对爆炸图内置「防竖向逐层堆叠」4 步空间方位锁 |
| `series-template` | 多 SKU 详情页或系列科普专栏，要求 10+ 张图风格零漂移 | 物理分离 `style_lock`（风格锁）+ `layout_template`（骨架）+ `{内容}` 占位槽位 |

---

## 实战案例前后对比（100% 原创实测）

### 1. 竞品电商图 → 双图融合替换自家产品（`ecommerce-swap`）
先通过 `probe.py` 对参考图 A（`1536×2048` · `3:4`）测出 `#2A2A2A`（15.8%）、`#1B1C1B`（13.1%）等深岩灰环境色与原竞品亮绿 `#9BB047`（13.3%），再联合参考图 B（自家产品白底实拍）生成：

![竞品电商场景图双图换品实测](examples/assets/fig01_ecommerce_swap_comparison.jpg)

### 2. 工业产品爆炸拆解图 · 四步空间锁防叠罗汉（`industrial-photo`）
对照 [references/symptom-fix.md](references/symptom-fix.md) 症状 #2/#3：加入斜 `45°` 完整中心本体与四象限方位括注后，消除模型竖向逐层堆叠毛病：

![工业行星减速机爆炸拆解图前后对比](examples/assets/fig02_exploded_view_before_after.jpg)

### 3. 三段式系列模板与自动化 CLI 门禁（`series-template`）
![三段式系列模板架构图](examples/assets/fig03_series_template_architecture.jpg)
![CLI 测绘与校验实跑输出](examples/assets/fig04_cli_probe_validate_output.jpg)

---

## 六步工程化工作流

```text
  [1. 客户需求判定] ──► Scenario Router (5 大商业/制造场景分流)
          │
          ▼
  [2. 量化读图 probe.py] ──► 精确像素比例 + MEDIANCUT 8色HEX表 + 4张高清放大条(strip_1..4)
          │
          ▼
  [3. 16类骨架 + 五段笔记] ──► 画布 / 版面占比 / 文字逐字 / 单一主媒介 / 3-5条识别特征(signature_traits)
          │
          ▼
  [4. 渲染分流 & 契约校验] ──► direct_ai | dual_reference_swap | programmatic_layout ──► validate_visual_dna.py
          │
          ▼
  [5. 双路线验证比对] ──► Route A(自然语言模块化) vs Route B(结构化规格) ──► 差距检查报告
          │
          ▼
  [6. 症状表句级修复] ──► 对照 14 类症状精准改单句，不推倒重来 ──► 产出五段式交付报告
```

---

## 1 分钟安装与使用

### 方式一：作为 Agent Skill 安装（支持 Claude Code / Antigravity / Codex / Cursor）

```bash
git clone https://github.com/life908/visual-prompt-reverse-engineer.git

# 安装到当前项目的 Claude Code / Antigravity 技能目录（二选一）：
cp -r visual-prompt-reverse-engineer .claude/skills/visual-prompt-reverse-engineer
# 或全局安装：
cp -r visual-prompt-reverse-engineer ~/.claude/skills/visual-prompt-reverse-engineer
```

安装后，在对话里直接发图片并说出你的需求即可触发，例如：
- *“帮我反推这张参考图的提示词，并把中间产品换成图 2 里的我们自家不锈钢水泵，卖点改成 IP68 防水和 10 年质保。”*
- *“分析这张工业科普信息图的版式结构，抽成可复用的系列模板，后面我要连做 10 期。”*

### 方式二：独立运行 Python 工具链（仅需 Python 3.10+ 与 Pillow）

```bash
pip install Pillow

# 1. 量化测绘任意参考图（输出比例、8色HEX主色表、4张高清局部放大条）
python3 scripts/probe.py your_reference.jpg ./probe_out --json

# 2. 校验生成的 visual-dna.json 契约（含换品清单、三段模板、网格容量等）
python3 scripts/validate_visual_dna.py examples/01-ecommerce-product-swap/visual-dna.json
python3 scripts/validate_visual_dna.py examples/02-industrial-infographic-card/visual-dna.json

# 3. 运行单元测试与开源发布隐私自检
python3 -m unittest discover -s tests -v
python3 scripts/audit_public_release.py
```

---

## 制造业全链条实战用法

不只是做自媒体图文，制造企业在以下 6 个业务环节都能直接复用这套反推流程：

1. **外贸独立站 / 亚马逊主图换品**：拿海外头部的场景渲染图当构图与光影母版，用双图换品协议 10 分钟批量置入自家五金件、储能电源或汽配产品图。
2. **工业新品爆炸拆解图与棚拍**：用 `industrial-photo` 剧本的斜 45° 本体锁与方位括注，解决模型老把机械零件画成竖列叠罗汉的通病。
3. **广交会 / 行业展会易拉宝与手册**：反推大厂展会主视觉的留白安全区与色阶，快速生成不遮挡二维码和展位号的背景 KV。
4. **技术科普与新媒体获客矩阵**：用 `series-template` 把一个爆款版式抽成固定 `style_lock`，每周批量出图讲解工艺避坑、认证标准。
5. **非标装备售前打样提案**：客户来图询盘阶段，用反推环境光影快速把非标设备草图/白模放进干净的客户车间背景里做沟通预览。
6. **车间 SOP 与新人培训图卡**：用 `programmatic_layout` 生成统一风格的干净无字工位底图，再由程序或表格套入精确工艺参数，避免安全数字出错。

---

## 仓库目录结构

```text
visual-prompt-reverse-engineer/
├── SKILL.md                          # Agent Skill 主指令（6步流程 + 场景路由）
├── README.md                         # 项目说明与快速上手
├── LICENSE                           # MIT 开源协议
├── CHANGELOG.md                      # 版本记录
├── manifest.json                     # Skill 元数据
├── agents/interface.yaml             # 跨平台 Agent 接口描述
├── evals/trigger_cases.json          # 触发测试用例
├── references/
│   ├── scenario-playbooks.md         # 5 大商业与制造场景实战剧本（含双图换品协议）
│   ├── prompt-template.md            # 图文一体 / 无字底图 / 双图换品三套中文执行串母版
│   ├── output-contract.md            # Visual DNA Schema v2 结构契约
│   ├── output-report.md              # 固定五段可读交付报告模板
│   ├── recreation-validation.md      # 双路线验证与批量放行闸门
│   └── symptom-fix.md                # 14 类高频出图翻车症状句级修复表
├── scripts/
│   ├── probe.py                      # 量化读图（尺寸、比例、8色HEX、高清放大切片）
│   ├── validate_visual_dna.py        # Visual DNA v2 契约与脱敏校验器
│   └── audit_public_release.py       # 开源仓隐私与耦合词自检脚本
├── examples/
│   ├── 01-ecommerce-product-swap/    # 竞品电商图换自家工业产品端到端示例
│   └── 02-industrial-infographic-card/ # 制造业技术科普三段式系列模板示例
└── tests/
    └── test_visual_reverse.py        # 自动化单元测试
```

---

## 合规与原创声明

- **不鼓励也不支持直接盗用原图**：本工具提取的是**视觉语法**（构图比例、光影方向、色板、材质语言与版面拓扑），使用前请务必清除原图中的竞品商标、水印、原作者文案与未授权的认证标识（如虚假 CE/UL/FCC 图标）。
- 代码与文档采用 [MIT License](LICENSE) 开源。

---

## English Summary

**Visual Prompt Reverse Engineer** is an open-source Agent Skill and Python toolkit that turns AI image remixing from guesswork into deterministic visual engineering. Instead of vague adjectives, it runs quantitative image metering (`scripts/probe.py` for aspect ratios, 8-color MEDIANCUT HEX palettes, and 2x inspection strips), classifies 16 commercial/industrial layout skeletons, and routes across 5 practical workflows:

- `social-card`: Social media infographics (auto-splitting direct AI rendering vs. text-free plates for programmatic typography).
- `ecommerce-swap`: Dual-reference product replacement (locking lighting/composition from Reference A and exact product geometry from Reference B, enforced by an explicit `remove_elements` strip list).
- `poster-kv`: Brand & trade-show posters with explicit safe zones.
- `industrial-photo`: Studio lighting geometry and anti-stacking constraints for industrial exploded views.
- `series-template`: Three-part decoupled templates (`style_lock` + `layout_template` + `content_slot`) for zero-drift batch production.

Maintained by **Wen Xu (徐汶)**, Manufacturing AI / Forward Deployed Engineer ([zhizaofde.com](https://zhizaofde.com)). Model-agnostic and tested to work reliably with domestic Chinese LLMs (**GLM**, **DeepSeek**) as well as **Claude**, **Gemini**, and **GPT**. If this helps your workflow, please give the repo a **Star**.
