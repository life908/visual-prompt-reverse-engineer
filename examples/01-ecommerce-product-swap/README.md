# 示例 1：竞品电商详情图换自家产品（`ecommerce-swap`）

## 业务背景
某便携储能电源与工业移动供电设备制造商，在海外独立站与亚马逊上新时，看中了一张高点击率的竞品户外储能场景主图，希望保留对方的 **30° 顶侧柔光、深灰岩板台面、顶部主标题安全区以及右侧 3 条卖点徽章布局**，将画面正中央的竞品绿色外壳电源替换为自家磨砂炭黑铝合金便携储能设备，并重写英文卖点与真实参数。

## 执行步骤
1. 先跑 `python3 scripts/probe.py competitor_hero.jpg ./probe_out --json` 拿到实测像素尺寸 `1536×2048`（`3:4` 比例）与 8 色主色分布（深岩灰 `#2A2A2A` 15.8% · 碳黑背景 `#1B1C1B` 13.1% · 原竞品亮绿 `#9BB047` 13.3% / `#515B3B` 12.6%）。
2. 按 `dual_reference_swap` 双图融合协议编写 `visual-dna.json`：
   - **Reference A**：竞品图锁定构图、光线与排版拓扑；
   - **Reference B**：自家产品白底实拍图锁定外观轮廓、提手、接口排列与品牌标识；
   - **`replacement_plan.remove_elements`**：逐条点名清除原竞品绿色机身、正面旧 Logo、左上角旧角标与底部旧参数条。
3. 运行校验器确认结构完整：
   ```bash
   python3 scripts/validate_visual_dna.py examples/01-ecommerce-product-swap/visual-dna.json
   ```

![双图融合换品实测效果](../assets/fig01_ecommerce_swap_comparison.jpg)
