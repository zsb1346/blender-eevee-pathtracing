# EEVEE PT 与 Cyberpunk 2077 Ultra+ 的差距分析

## 比较边界

Ultra+ 是针对 Cyberpunk 专用引擎的深度 mod，有游戏资产流送、分区、灯光分类与专用控制面板。它的帧率数据和视觉结果不能直接当成 Blender 的承诺。可迁移的是工程方法：稳定的时域历史、清晰的质量档位、细粒度开关、灯光参与策略、场景流送/编译 hitch 管理和回归验证。

公开资料：<https://theultraplace.com/games/cyberpunk2077>；项目说明中也强调 NRD/RR preset、SHaRC quality、per-light controls、particle brightness fixes、Auto quality 和 streaming timing。

## 差距和可升级项

| Ultra+ 能力/做法 | 本项目现状 | 可迁移升级 | 优先级 |
|---|---|---|---|
| Denoiser presets | NRD、DLSS-RR 路径已接入，组合与运动场景未完整验证 | 以真实输入信号定义 Fast/Balanced/Stable presets；明确 NRD/RR 各自职责并提供原始信号诊断 | P0 |
| Camera/motion stability | 有 MV、序列历史和 warm-up，但新露区、alpha 与快速转动仍有风险 | 建 disocclusion corpus，区分相机 cut、表面身份变化和新可见区域；自动测 ghost/flicker | P0 |
| Feature controls | 很多 advanced features 存在，但调试和互相作用不够清晰 | 每个缓存/重用算法独立开关、默认回到简单 baseline；组合矩阵自动跑 | P0 |
| Per-light participation | EEVEE light records 与 NEE/LightBVH 存在 | 可选灯光追踪/阴影/采样类别、光源重要度诊断、明确排除规则 | P1 |
| SHaRC quality and blending | SHaRC 有多项时域与采样逻辑 | 质量预算分档、缓存年龄/命中率/误差可视化；对动态灯和新露区衰减 | P1 |
| Streaming and compile hitch control | 有单机冷启动记录，缺少跨场景分布 | shader pipeline 预热、按需编译进度、shader cache 命中统计；节点参数 edit 不触发全量重编 | P1 |
| Auto quality | 有分辨率档位和相关控制，但无目标帧时闭环验收 | 先测量帧时与画质曲线，再做帧预算控制；降级顺序可预测、可锁定 | P2 |
| Particles and particle brightness | 有粒子对象的部分同步可能性，无覆盖测试；发光粒子 NEE 未确认 | 粒子 visibility/MV/发光灯采样完整测试；大量实例避免每帧昂贵重建 | P1 |
| Light/shadow consistency fixes | 仍有 Alpha、玻璃与灯光一致性风险 | 针对灯类型、阴影、透明和 emissive 建最小复现案例及 regression | P0 |
| Runtime streaming | Blender 场景由 depsgraph 管理，不等同游戏 sector streaming | 采用增量 BVH/材质/纹理同步与工作队列，不照搬游戏 sector 系统 | P2 |

## 应当坚持的架构差异

- Blender 的任意节点图和交互编辑需要通用材质编译/缓存，不宜绑定 Cyberpunk 的固定材质分类。
- Blender NPR（Shader to RGB、EEVEE Material Lighting）需要保持原生实时语义；不能只面向 PBR 游戏材质。
- Ultra+ 的路径追踪与资产系统紧耦合，不能把其引擎 patch 结构移植进 EEVEE。
- NRD 是重建器，不负责纠正错误 alpha estimator、BSDF、MIS 或错误的 motion vectors。

## 推荐升级顺序

1. 修正 alpha 层数上限导致的错误覆盖率；跑 alpha sweep 与多层透明测试。
2. 建立 glass roughness continuous sweep 和 primary/secondary material 对照。
3. 完成快速运动、新露区与 NRD/DLSS-RR 分开测试。
4. 把 SHaRC、ReGIR、RPTE 与 NEE baseline 做独立开关和自动组合矩阵。
5. 再做 per-light UX、粒子发光和 cold-start/pipeline 预热。
6. 通过实测曲线后实现自动质量控制。

## Alpha 修复的当前代码改动

`source/blender/draw/engines/eevee/shaders/pt_trace_core.slangh` 中，Compute bounce 和 SHaRC training 路径不再在 8 次随机 alpha skip 后停止做 Bernoulli coverage test。原分支会让第 9 层起的 alpha 表面变成强制命中，增加透明叠层的期望能量并使结果依赖命中层数。新的路径继续使用 `rng.next() >= alpha` 的随机覆盖率判定。

Release 增量编译已通过，`tools/pt_alpha_motion.py` 已实测 8 帧。该测试不覆盖超过 8 层的透明叠层，仍需单独验证深层覆盖率和 64 次迭代上限下的最坏耗时。