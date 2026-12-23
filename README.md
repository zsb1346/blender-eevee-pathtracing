# Blender EEVEE Path Tracing

在 Blender 5.3 EEVEE 中接入 Vulkan 硬件光线追踪的实时路径追踪（PT）实现，使用 NRD 4.17.1 与 DLSS-RR 做降噪。

> **⚠️ 补丁使用**：仓库现只保留**一份全量补丁** `patches/0001-eevee-pathtracing.patch`（含颜色空间/OCIO 完整版），apply 一次即可。下方「状态（演进历史）」段落里的"补丁 000X/001X""按序 apply"是历史记录，那些增量层已移除，**不要再按它们操作**。
>
> **状态（2026-12-23，当前形态 / Sequence Render System + Shadow Catcher + Random-Walk SSS）**：在 0012 之上把此前积压的渲染系改动一次性合入当前全量补丁（105 文件 / 34761 行，含 11 个新增 shader 与完整 OCIO 颜色空间）：
> - **Sequence Render System（正式渲染专用管线）**：`Render Mode` 双模式 —— `Fast AI Sequence (Post-Denoise)`（1~4 spp 先降噪超分再进 Film 累积，适合日常动画）与 `Unbiased Final (Pre-Denoise)`（100% 原生分辨率 + 禁 SHaRC + 关 AI 时域重投影，纯 Film 蒙特卡洛平均，适合离线母版）；`Samples / Frame`、`Discard Cold Samples`、`Cut / Start Warm-up`（首帧与硬切镜静默空跑预热）、`Cut Distance / Cut Angle` 自动切镜检测、`GI Cache Policy`（Persistent / Cut Reset + Fast Decay / Disabled）、`Lock Auto-Exposure`、`Deformation MVs` 共 10 项参数（`DNA_scene_types.h` + `rna_scene.cc` + `properties_render.py`）。`PTGpuSession` 按 `scene_uid` 跨帧持久化 NRD/DLSS-RR 历史、SHaRC、运动向量与 RNG；`AnimRenderCache` 配合 `BKE_CB_EVT_RENDER_COMPLETE/CANCEL` 回调与 `pt_drain_retired_anim_caches()` 延迟释放，后台 `do_job_thread` 上 0 GPU 调用，规避 `GPU_finish` 空 Context 崩溃。详见 `docs/SEQUENCE_RENDER_SYSTEM_PANEL.md`。
> - **Shadow Catcher / Holdout / Film Transparent**：对象级 `OB_SHADOW_CATCHER` / `OB_HOLDOUT` 与独立 TLAS 掩码（0x04/0x08）、实例 `pad0` 标志、binding 56 `sc_buf`；`pt_eval_shadow_catcher_pixel()` 耦合估计 `L_full` / `L_matte`（共用随机数与灯样本，零方差比值），`pt_try_handle_hit0_sc_holdout()` 统一处理 B4-3 Hit 0 接入；composite 由 `ScTransparencyResult` 输出真实 alpha 与 Shadow Catcher 通道，并用 `PT_DATA_FLAG_SC_BUF_ACTIVE (1u<<28u)` 保护 1-slot dummy buffer 越界读；新增 `eevee_pathtracing_sc_resolve.bsl.hh`。
> - **Random-Walk SSS**：`pt_trace_random_walk_sss()` 真随机游走体积散射，穿出点作为直接光求值位置；`PT_MAT_FLAG_HAS_SSS` 纳入 fast-path 判定，SSS 参数经 `prim_sss_w` / `prim_sss_radius` / `prim_aniso` 跨作用域传递。
> - **其他渲染系收尾**：形变 MV 与 `VELOCITY_INVALID` 刚体回退、2×2 全分辨率深度匹配、射线掩码 0xFFu→0x0Fu、36 SSBO binding 突破（`vk_rt_pipeline.cc`）、ImageUser 序列贴图、Camera Cut/Warm-up、BLAS Refit 与 `curves_sync` 掩码补齐、4 个死 shader 删除、多个 C++ / Slang 符号与 API 对齐修复。
> - 当前编译通过：2026-12-23 08:51 链接成功（`%TEMP%/opencode/build_1223_c3.log`，0 error），exe `146,678,784 B` / MD5 `0ba1bdd0e29861c442eeebb3101753ea`，已包含延迟释放崩溃修复。
>
> **状态（2026-12-21，对标 NRD-Sample 提速与 50% 抖动修复）**：补丁 0012 在 0011 之上按 NRD-Sample 官方 shader 对照做 4 文件增量（+54/−37）：`eevee_pathtracing_gbuf_unpack.bsl.hh` 几何吸附 `uv_src→uv_trace` 消 50% 下采样半像素偏心；`eevee_view.cc` Halton 周期 64→16；`eevee_pathtracing.cc` 新增 `EEVEE_PT_DLSS_JITTER_MODE`（1~4 档独立测 jitter 符号，mode2=`(-x,-y)` 对齐官方）与 `EEVEE_PT_BOUNCE_FAST` 开关；`pt_trace_core.slangh` 单瓣二选一阈值 0.35→0.15（两处）、`use_fast_bounce` 放开 `!path_is_delta`、RR 改 `b>=1` 线性概率（bounce_job）、SHaRC 换官方公式版（`lobe_tan`+`footprint_norm` 概率切入 + `1.5*q_vsz` 抖动 + `req_samp=16`，删 `q_lvl+2` 大方块回退）。编译通过 exe SIZE 141241344 / MD5 `6bf666f66689aceeec1a70e721663a16`。`pt_trace_pixel`（SER 后端）那份 RR 未同步（变量名与文档对不上）。
> **状态（2026-12-20，性能与画质修复）**：补丁 0011 在 0010 之上做性能与画质修复：bounce 内核编 `-DPT_ENABLE_BUMP=0` 去掉 3-pass Bump；主表面单层不透明走 EEVEE G-Buffer fast path（跳过 VM/Bump）；次级弹射按 `PT_MAT_FLAG_BOUNCE_FAST_OK` 走 Fast Decode；Hit 0 多盏局部解析灯改 1-sample WRS（10 条阴影射线→1 条）；SHaRC 改 3D 跨体素抖动并删零抖动/大体素回退消方形噪点；ReSTIR PT-E 零贡献样本保留 M=1/W=0 参与复用；转动黑影改始终用 instance `prev_object_to_world` 解析重投影，DLSS jitter 默认符号改 -1。跨 6 文件（+314/−80）。编译通过 exe MD5 `1c66969398ab0cabbd60c19082cd2d0b`（SIZE 141240832）。
>
> **状态（2026-12-20，ReSTIR PT-E / Stage C2 四段 Pass）**：以补丁 0010 引入 4-Pass ReSTIR PT-E（Reservoir 重分布路径追踪增强），取代旧 BSL 屏幕空间 ReSTIR GI（仅留 1 槽占位省显存）。新增 `pt_prepare_indirect.slang` + `pt_rpte_common.slangh` + `pt_rpte_passes.slangh` 与 4 个计算 Pass：`pt_rpte_dupmap.slang`（重复图去重）、`pt_rpte_temporal.slang`（时域重投影）、`pt_rpte_spatial.slang`（空间复用）、`pt_rpte_resolve.slang`（Paired MIS + Vector Shading）；编译出 `pt_prepare_indirect` 与 4 个 `pt_rpte_*` spv。`pt_trace_core.slangh` 新增 `PtRpteShiftOut` 结构与 `pt_rpte_eval_shift()` 的 Jacobian / MIS 校验，`PT_RPTE_*_PASS` 宏切 4 段；`eevee_pathtracing.cc` 新增 5 条 pipeline 与 res/shift/temporal/dup_map/dual_mv/pairing buffer（缩放即清零重分配），render 内按 dup→temporal→spatial→resolve 顺序 dispatch。跨 24 文件（17 改 + 7 新增，+2344/−303）。基于补丁 0009 的增量。
>
> **状态（2026-12-20，Phase 4 / 第二管线 · Compute 多 Pass）**：非SER（Compute RayQuery）后端拆成 primary / bounce / resolve 三段多 Pass 管线，增量见补丁 0009 —— 新增 `pt_primary.slang` / `pt_bounce.slang` / `pt_resolve.slang`，编译出 `pt_primary_fast/vm/vol`、`pt_bounce_fast/vm/vol`、`pt_resolve` 共 7 个 spv；`pt_trace_core.slangh` 新增 `PtPrimaryKeep` / `PtRayJob` / `PtBounceOut` 结构与 binding 44~48 的 job/keep/out/counter buffer，`PT_ENABLE_VOLUME` 宏包住体积路径；`want_ser` 选路扩展；`rna_scene.cc` 新增 3 个白模/禁天空调试项。跨 15 文件（12 改 + 3 新增）。本地已编译通过并实机验证速度提升。
>
> **状态（2026-12-18，Material Phase 3.13 / Build70 体积分支）**：Phase 3.1~3.10 增量见补丁 0005 —— VM 编译器加固（修大场景崩溃）、Alpha<1 完整光照、白模根因修复（MATH/VEC_MATH 枚举、RGBCurve/FloatCurve/VectorCurve、未知节点安全透传、超 256 贴图均色回退）、World 原生全节点 GPU 烘焙（零 CPU 猜值）、单调用点去膨胀（spv 14M→5.1M / 11M→3.8M，exe 168M→138M）。Phase 3.11 增量见补丁 0006 —— 修 VK `VkPipelineCache` 头部 padding 未初始化导致缓存永远 MISS（改为逐字段比对、显式清零 + magic）、新增 `[PT_PROF]` pipeline HIT/MISS 与 JIT 耗时、`[EEVEE_PROF]` 静态 shader 编译耗时、`[PT_PROF] active_rt` 切换打点。Phase 3.12 增量见补丁 0007 —— 逐 Pass 真实 GPU 耗时探针：`[PT_PROF] GPU_ms`（unpack/sharc_neeat/rt/denoise/comp）、`[PT_PROF] VIEW_ms`（prep/deferred/pt/film）。**Phase 3.13 增量见补丁 0008** —— 补丁 A~I：VM 8→16 寄存器、Generated 真实包围盒、coat_n/bsdf_scale 全链路 + MIS 修复、DLSS-RR 单路径合并、gbuf/阴影单射线、binding37 tex_meta 去 `GetDimensions`、Alpha 阴影黑影修复、Motion ping-pong 零拷贝、sRGB LUT、19 种 Mix、Noise Fac 3x、体积 `[noinline]`/`[loop]`、切分辨率不清空 SHaRC；`EEVEE_PT_FAST_SHADERS` 默认 OFF 走 `-O2`（spv compute_fast 3.69M→1.70M / ser_fast 4.98M→2.67M，exe 145M→136M）；`pt_trace_ray_ser` 加 `[noinline]`；探针改为按真实时间每 20 秒自动打印 1 行（`EEVEE_PT_PROFILE=1` 仍每帧）。
> **状态（2026-12-17，Material Phase 3 / Build70 体积分支）**：功能齐备的实时路径追踪，持续迭代与实机复验中。**Phase 3 新增**：GPU 节点字节码 VM（Fast-Path + 程序纹理 + MixShader Reservoir）、CPU 节点树编译器、BLAS 不透明/透射分桶、空间变色发光 NEE、Hit0 零噪点 Alpha；datatoc `.spv` 改 `[][4096]` 八进制分块以绕开 MSVC C1060/C2026/C1091（保留 -O1）。已落地统一 Compute / SER 双后端、完整材质节点求值、NEE-AT + SHaRC 引导、ReGIR 1.3 Onion + 世界空间 ReGIR GI、NRD / DLSS-RR 降噪与可控预曝光、CIE 1931 连续光谱焦散、**Sparse VDB/LPV 硬件体积（12³ Brick Atlas + Catmull-Rom + 表面/体积硬解耦重构）+ 程序化云雾体素化 + 全 HDRI NEE**、玻璃全链路与运行时可调参数。**不宣称生产就绪**——部分画质项仍待多场景/多 GPU 实机复验（见「已知限制」）。
>
> **补丁只保留一份全量**：`patches/0001-eevee-pathtracing.patch` —— 从基线 `7463664d` 直接到当前完整状态（含 0012 对标 NRD-Sample 提速 / 0011 性能画质修复 / 0010 ReSTIR PT-E / Phase 4 多管线 / Material Phase 3.x / Sequence Render System / Shadow Catcher + Holdout / Random-Walk SSS 全部改动，以及颜色空间/OCIO 层 `release/datafiles/colormanagement/*`），34761 行 / 105 文件。**一份补丁 apply 即用，无需按序叠加**。与渲染器无关的 Blender 原生 bug 修复（如 `eval_log.cc`）保留在补丁内。历史上曾拆为 12 个顺次增量层（0001~0012，见下方「演进历史」状态段），现已合并为单一全量补丁并移除增量层。
> 本仓库只含**源码补丁、文档、测试脚本与测试场景**；完整 Blender 工作区约 16 GB，不入库。当前补丁 = 上述全量补丁（2026-12-23 当前状态、含颜色空间完整版），基线提交 `7463664d`（Blender 5.3 beta）。

## 功能

**核心渲染**
- Vulkan `VK_KHR_ray_query` 硬件追踪；Compute RayQuery 与 SER RayGen 双后端共用同一份 Slang 核心（`pt_trace_core.slangh`），AUTO 默认走更快的 Compute
- 多 bounce 间接漫反射、GGX 金属/电介质双 lobe、真实阴影射线、SIGMA 太阳软阴影、世界背景参与间接光、面光 BSDF 高光采样
- NEE-AT：LightCluster（发光三角形展开）+ 16×16 屏幕 Tile 反馈蓄水池 + WRS，无偏 MIS；重投影瓦片读写分离，滑动视角保留上帧灯光反馈
- SHaRC：4×4 分块稀疏时域缓存，独立 Compute 训练 Pass + resolve，火萤虫防护；NEE-AT 与 SHaRC 按顺序在追踪前更新/解析
- 完整材质节点求值（首交点走 EEVEE G-Buffer + 全节点树；次级反弹走完整 `MaterialRecord`），贴图均值、UDIM、ColorRamp/Noise/Voronoi/Bump、几何节点属性
- 玻璃与焦散：真实 IOR、TIR、连续 CIE 1931 光谱色散、前向光子焦散（纯 Compute 蓄水池）、玻璃影子轮廓、PSR 镜面链
- 硬件光追体积（OB_VOLUME / 纯体积 Mesh → VolumeRecord OBB，binding 14）+ HG 各向异性 + 体积 NEE 上帝光
- **Sparse VDB / LPV 体积管线（Build70）**：OpenVDB 提取 density/flame/temperature/velocity → 稀疏 8³ Brick Atlas + indirection 网格；局部 Majorant + DDA + Delta/Ratio Tracking 无偏自阴影；双 HG 相函数 + 黑体 D65 温度辐射 + VVL 点光；LPV 6 向多次散射（`Volume Mode` 可在 Sparse VDB/LPV 与 Legacy Box 间切换）
- **程序化云雾体素化（Build70）**：`Cube + 噪波/ColorRamp/MapRange/Math → 原理化体积` 实时采样进 64³ 密度网格走同一套稀疏管线；`HDRI` 全量 NEE（解除 `world_caustic_dir.w` 热点门控）+ 体积单跳 NEE 与 Reference MIS；World 环境节点穿透 Mix/HueSat/BrightContrast/Gamma
- 毛发各向异性着色 + `OB_CURVES` 交叉双面带进 BLAS；BLAS 原地 Refit（`MODE_UPDATE_KHR`）处理形变网格

**降噪与输出**
- NRD 4.17.1 REBLUR diffuse + specular / SIGMA 太阳阴影；DLSS-RR（NGX RayReconstruction + DLUnified，DLSS 4.5 Preset F）作为可选后端
- DLSS-RR 引导层：Specular Hit Distance、相机矩阵（`SetVoidPointer`）、锁定 Pre-exposure、直接光与间接光分离钳制、RCAS 5-tap 锐化；UI 热调 Preset / 矩阵约定 / Jitter 符号 / MV 符号 / RCAS
- EEVEE Film 与 PT 双时域解耦：DLSS-RR 模式绕过 Film 二次累积，避免双重残影
- 诊断：5 个 Guide Debug View（`pt_materials.json` dump、NRD validation 覆盖层、独立 NRD 色彩 View）

**Sequence Render System（正式渲染专用管线）**
- F12 / Ctrl+F12 勾选 `Sequence Render System` 后脱离默认 Render Samples，走独立的多采样、切镜检测与帧间缓存管线；`PTGpuSession` 按 `scene_uid` 跨帧持久化 NRD / DLSS-RR 历史、SHaRC、运动向量与 RNG 序列，渲染结束回调仅入队、由主线程延迟释放
- `Render Mode`：`Fast AI Sequence (Post-Denoise)`（1~4 spp 先降噪超分再进 Film 累积，极速平滑，适合日常动画）与 `Unbiased Final (Pre-Denoise)`（100% 原生分辨率追踪、禁 SHaRC、关 AI 时域重投影，纯 Film 蒙特卡洛平均，适合离线母版）
- `Samples / Frame`（1~4 以 Halton 亚像素抖动多样本均值混合稳住细线/暗部）、`Discard Cold Samples`、`Cut / Start Warm-up`（首帧与切镜静默空跑 4~8 帧预热历史缓冲）
- 自动硬切镜检测：相邻帧相机位移 > `Cut Distance`（默认 2.5 m）或旋转 > `Cut Angle`（默认 35°）时重置 DLSS-RR/NRD 历史并重做 Warm-up；高速相机应调大阈值避免误判
- `GI Cache Policy`：`Persistent`（静态光/相机漫游最稳）/ `Cut Reset + Fast Decay`（动态物体与光源）/ `Disabled in Sequence`（全靠真实多弹射追踪）；另有 `Lock Auto-Exposure`（防亮度呼吸闪烁）与 `Deformation MVs`（骨骼/布料/形态键/几何节点逐顶点形变速度，无速度信息时安全回退实例刚体 MV）
- 完整参数说明见 `docs/SEQUENCE_RENDER_SYSTEM_PANEL.md`

**Shadow Catcher / Holdout 与 SSS**
- Shadow Catcher / Holdout：对象级独立 TLAS 掩码与实例标志，binding 56 `sc_buf` 跨样本耦合累积 `L_full` / `L_matte` 再相除得零偏置比值；composite 正式输出 `Shadow Catcher` 渲染通道与透明 alpha，`PT_DATA_FLAG_SC_BUF_ACTIVE` 保护无 catcher 场景不越界读 dummy buffer
- Random-Walk SSS：真实体积随机游走散射，穿出点参与直接光求值，呈现皮肤/玉石/蜡烛的透光与柔和渗色

**交互**
- Raytracing 面板 `Path Tracing` 方法与运行时可调参数（Bounces / NEE-AT Candidates / Caustic Grid / Volume Steps / SHaRC Scale & Roughness / PSR / RR / 降噪后端）
- 视口无限累积采样，不被 `taa_samples` 截断；1-SPP Realtime 模式可选
- 编辑模式自动回退普通 EEVEE，避免崩溃

> PT 与 EEVEE 原生光追 GI（Screen / Probe）是**互斥**的：`ray_tracing_method` 三选一，PT 开启时原生 raytracing pass 被显式跳过，两套数据缓冲不连通。详见 `docs/ARCHITECTURE.md`。

## 快速开始

完整步骤见 `BUILDING.md`。简要流程：

1. 获取 Blender 5.3 源码并切到基线提交 `7463664d`。
2. 应用补丁：

   ```bash
   git apply --3way patches/0001-eevee-pathtracing.patch
   ```
   注：这一份已包含全部改动（含颜色空间/OCIO），apply 一次即可；不要再叠加任何旧增量层。

3. 准备 NRD-Sample 4.17.1，配置 `NRD_SAMPLE_ROOT`；若启用 DLSS-RR，另需 DLSS SDK 310.9.16 与 `nvngx_dlssd.dll`（Release 版，放 `blender.exe` 同目录）。
4. 用 Visual Studio 2022 + Vulkan 后端构建。
5. 把 `NRD.dll`、`NRI.dll`、`libxess.dll` 放到 `blender.exe` 同目录。
6. 以 `--gpu-backend vulkan` 启动，Raytracing 面板选择 `Path Tracing`。

## 构建与链接要点

- 链接必须用 64 位工具链：`cmake --build <build> --config Release --target blender -- /m:1 /p:PreferredToolArchitecture=x64`（32 位 MSBuild Link task 有约 2GB 上限，会在 `CanonicalError.Parse` 处 OOM）。
- OOM 会留下残缺 exe 且 MSBuild 可能误判 up-to-date：**必须把残缺 exe 和 `blender.tlog/link.*.1.tlog` 一起移走/删除**（仅把 tlog 截断为 0 字节无效）。
- 增量构建推荐 `--parallel 2` 推进 + `--parallel 1` 补漏；`--parallel 4` 在 15.7GB 内存下触发 C1060，勿并发两个构建（MSB3491）。C 盘需留约 8GB 给链接临时空间（LNK1102「内存不足」实为磁盘空间不足）。
- Windows 下 `--target blender` 不同步 `.py` UI 脚本：需手动拷 `scripts/startup/bl_ui/properties_render.py` 到 `bin/Release/5.3/scripts/startup/bl_ui/`，或执行 `--target INSTALL`。
- 完整的编译坑与 SDK 配置见 `BUILDING.md`。

## 仓库结构

```text
patches/0001-eevee-pathtracing.patch        # 唯一补丁：基线→当前状态全量（105 文件，含 0012 提速 + 颜色空间完整版）
BUILDING.md                            # 构建步骤、SDK 配置、编译坑
docs/ARCHITECTURE.md                   # EEVEE / NRD 数据流与架构
docs/FIX_CHECKLIST.md                  # 修复清单、验证与回归命令
docs/REFERENCE_NOTES.md                # 参考实现与许可证边界
docs/STATUS.md                         # 验证状态与未决问题
docs/SEQUENCE_RENDER_SYSTEM_PANEL.md   # Sequence Render System 全部面板参数说明
tools/pt_test.ps1                      # 构建/批量渲染测试入口
tools/pt_auto_test.py                  # Blender 内测试 case
tools/create_pt_test_scenes.py         # 生成 room/motion/material 测试场景
tools/render_pt_baseline.py            # 渲染确定性 baseline
tools/run_eevee_pt.bat                 # Vulkan 启动脚本
scenes/pt_test_*.blend                 # 最小/房间/运动/材质测试场景
baseline/                              # motion/room/material 基线
```

## 测试

```powershell
.\tools\pt_test.ps1 -Blender "C:\path\to\blender.exe" `
  -Scene ".\scenes\pt_test_room.blend" -Cases normal,no_history,raw,validation,rr
```

查看所有 case：`.\tools\pt_test.ps1 -Blender "C:\path\to\blender.exe" -ListCases`

渲染 baseline：

```powershell
& "C:\path\to\blender.exe" --background --factory-startup --gpu-backend vulkan `
  ".\scenes\pt_test_motion.blend" --python ".\tools\render_pt_baseline.py" -- `
  --out ".\baseline\pt_test_motion" --frames 1-10 --samples 16 --percent 50
```

诊断环境变量：

| 变量 | 作用 |
| --- | --- |
| `EEVEE_PT_NO_TAA=1` | 关闭最终 TAA |
| `EEVEE_PT_NO_NRD=1` | 关闭 NRD |
| `EEVEE_PT_NO_NRD_HISTORY=1` | 禁用 NRD history |
| `EEVEE_PT_DEBUG_VIEW=3` | raw diffuse 视图 |
| `EEVEE_PT_DEBUG_FLAGS=8` | 强制 motion 为零 |
| `EEVEE_PT_USE_RR=1` | 启用 Russian Roulette（A/B） |
| `EEVEE_PT_NRD_VALIDATE=1` | NRD validation 覆盖层 |
| `EEVEE_PT_DEBUG_RESET=1` | 输出 `PTDBG` 采样/重置日志 |
| `EEVEE_PT_DUMP_MATERIALS=1` | 写 `pt_materials.json` |
| `EEVEE_PT_DLSS_PRESET=D/E/F/0` | DLSS-RR 预设 A/B |
| `EEVEE_PT_DLSS_SPEC_REPROJ=0..3` | 高光重投影矩阵约定 A/B |
| `EEVEE_PT_DLSS_JITTER_SIGN=-1` | 翻转 Jitter 符号 |

## 已知限制

> 以下为**当前形态**仍成立的条目；早期 Material Phase 3 的裂纹、`ShaderToRGB` 偶发错误、多材质/隐藏面 BLAS primitive 索引映射错位等问题已在后续迭代中针对性修复（`gbuf_unpack` 2×2 全分辨率深度匹配 + `uv_trace` 几何吸附、`ShaderNodeShaderToRGB` VM 编译分支 + NPR 检测、`primitives_dirty` 紧凑重打包 + opaque/trans 分桶偏移 + `topology_changed`/`cached_allow_update` Refit 门控），不再列为已知问题；仍建议在目标场景上做实机复验。

- 多场景 / 多 GPU / 不同分辨率仍待实机复验；DLSS-RR 与 Compute / SER 两后端的画质与性能 A/B 未完成。
- 部分导入资产有坐标轴/法线朝向异常，疑与导入器坐标系转换有关，尚未确认是否由本补丁引起；教室场景（12 个链接库 blend）切 RENDERED 的早期 `EXCEPTION_ACCESS_VIOLATION` 未在同一产物上复验，不能确认已彻底消除。
- `NRD/NRI/libxess` 仍为 Windows 原型集成（需 `NRD_SAMPLE_ROOT`、DLL 放 `blender.exe` 同目录），尚未做成正式可选模块；DLSS-RR 已通过 `WITH_EEVEE_PT_DLSS` CMake 选项控制。
- 未勾选 `Sequence Render System` 时，headless still 仍按 EEVEE 自身 `sample_index` 推进，跨帧 TAA / NRD history 不连续；需要跨帧验证请开启 Sequence Render System，或使用 GUI viewport / 多 redraw harness。

## 版本演进

完整逐版改动记录见 `docs/STATUS.md` 与 `BUILDING.md` 顶部。简要脉络：

| 版本 | 主题 |
| --- | --- |
| Build35–41 | 玻璃与焦散全链路：透明阴影、真实 IOR、PSR、L1 重投影、CIE 1931 连续光谱焦散、画质临门一脚 |
| Build42 | 四大架构升级：SHaRC 时域缓存、BLAS 原地 Refit + 毛发、LightBVH/NEE-AT、DLSS-RR + SER RayGen |
| Build43 | Phase 1~5：统一 Compute / SER 单核心、全材质 + Bindless Mipmap、体积节点、NEE-AT Tile、Compute 焦散 + 硬件光追体积 |
| Build44 | PT 启动加速、1-SPP Realtime、运行时可调参数、4 个折叠面板 + 5 个 Guide Debug View |
| Build45–46 | SER 混合后端、7→1 路径合并、Hero Wavelength 色散、焦散 6 硬伤修复、NRD 黄边修复、能量守恒与 NaN 拦截 |
| Build47–48 | 阴影射线砍半、SHaRC 卸寄存器、DLSS 4.5 RR2 / Preset F、相机矩阵、Halton Jitter、RCAS、合成器判空 |
| Build49–51 | SHaRC 独立训练 Pass、SER 主内核瘦身、Phase 1 性能优化、Phase 3A 单文件去重 |
| Build52–55 | Film bypass / 发灰 / Bump 黑斑 / versioning 修复、MC.blend OOM 与画质修复、图集材质过曝根治 |
| Build56–59 | DLSS-RR UI 热调（Preset / 矩阵 / Jitter / RCAS / MV 符号）、Guide 与钳制精度修复、NEE-AT 重投影瓦片 + SHaRC 重排 + Disocclusion 补采样 |
| Build60 | SHaRC 体素火萤虫抑制与置信门槛、b=1 远距查询、训练/查询切平面抖动、暗部自适应补采样；README 重构 |
| Build61 | 引入 ReSTIR GI（时域重投影 + 6 邻域 Pairwise MIS 空间复用 + 硬件遮挡检测，UI 开关；**当前为有已知 Bug 的状态**）；改进萤火虫现象，改进转动视角时新露区域的沸腾噪点 |

| Build62 | SHaRC 变暗根治（不砍 2 跳 / spike_cap 32 / 放宽命中门槛）、DLSS-RR 底部火萤虫兜底 24、曝光归一化、直接光与体积蓝噪、NEE-AT 原子打包、ReSTIR GI 加 RTXDI 随机去相关与 Disocclusion 自适应半径（**默认关闭 ReSTIR GI**，SHaRC+NEE-AT+蓝噪分层喂 DLSS-RR 为默认管线） |

| Build63 | 修 DLSS-RR 运动矢量 Y 双重反转（垂直拖影）、半透明 BSDF（窗帘/树叶走背向漫反射而非 Snell 折射）、Specular Hit Distance 天空值；NEE-AT WRS 权重封顶 4（治惨白过曝）；DLSS-RR 下彻底绕过屏幕 ReSTIR GI；SHaRC 放宽到 b>=1 单次查询命中即收敛 |

| Build64 | 光源管线升级为**可见性感知 3D 世界空间 ReGIR 蓄水池**（16,384 槽级联哈希 + UI 切换 3D ReGIR / Global LightBVH + 无偏遮挡降权 RIS）取代 2D 屏幕 Tile；SHaRC level±1 双向级联与全尺度抖动、玻璃后 diff_bounces 保护；RenderGraph sync_img 串行 + 相机移动绕过 Film TAA 边框；DLSS-RR AutoExposure / MV Y 修正 / spec hitdist；NEE-AT 能量守恒；极暗区 3-SPP 短射线抑制降噪云絮 |

| Build65 | SHaRC 升级为 **b=1 可用查询**（footprintNorm 门控 + 抖动收敛 + 失败回退 s.hp + req_samp=1）；新增 **vMF 3D 方向路径引导**（亮度加权方向矩 EMA + Banerjee κ + 50/50 无偏 MIS）；SHaRC 容量 26万→104万槽并给新体素加尖刺上限；重度原子回填/level+2/8-SPP 负面影响回退，恢复零原子竞争训练；暗区补采样按屏幕边缘帧数自适应（4/2/1-SPP） |

| Build66 | **HDRI 64×32 重要度 NEE + BSDF MIS**（Vose Alias + 曝光不变火萤虫钳制，仅室外太阳热点 `world_caustic_dir.w` 启用）；SHaRC 对齐 NVIDIA 官方 `sqrt(3)` 步长 + 扩散 footprint 门控，`req_samp` 回 2、主命中点 hit_p 第 0 帧预热写入；6 主轴向法线分桶 + 双重 CAS 防哈希竞态 + demod_factor 能量守恒；跨帧 viewZ Disocclusion Mask（后回退拷贝与 4-SPP 接缝、锁 `auto_sharc_scale=1.0`）；暗色材质不丢漫反射、DLSS-RR AutoExposure 环境变量开关 `EEVEE_PT_DLSS_NO_AUTOEXP` |

| Build67 | NEE-AT 可见性遮挡惩罚由 20× 降权收敛到 **2×**（`0.05f→0.5f`，消除 ReGIR 蓄水池 `ws` 反向放大 20 倍的闪烁）；首跳解析灯确定性阈值 `4u→16u` + `cand_n` 统一数量消除 MIS 权重失衡；SHaRC **level+2 粗级写入 + 粗体素回退** 与 Disocclusion 自适应 `auto_cap`；极小 Albedo 归零；DLSS-RR 下绕开 RIS/ReSTIR、维持稳定 auto-cap 通路（step=2 双边滤波已回滚） |

| Build68 | **里程碑 A/B/C 三连**：SHaRC 五大 Bug 修复（sync_img 同步、32-bit 双键竞态、`spike_cap` 200× 击穿、跨帧 `hist_age` 2×2 深度验证、3 跳短程自举）+ **Bounded Spherical Cap VNDF**（Tokuyoshi & Eto 2024，无偏补偿因子）；**ReGIR 1.3 Onion** 360° 洋葱网格（4 细节层 + 14 覆盖层、Valid Bit、Power RIS Fallback）+ **世界空间 ReGIR GI**（8192 格 × 4 热点，无偏 50/50 vMF+Cosine MIS）；DLSS 曝光接管（`AutoExposure` 开关 + `Pre-Exp Boost 0.25~16`）；自适应 SPP（稳态 3/4 稀疏、新露暗部 6/4/2-SPP）+ 诊断视图 14/15；**ReSTIR-PT-Enhanced** 单向大核矢量借光（两段螺旋 2~28px 跨缝隙、对称 Pairwise MIS + vectorSum + Duplication 去重）；单射线限幅替代像素均值 0.75 砍暗，根治后退/转头偏暗 |

| Build69 | **纯 Shader 热修复**：SHaRC 缓存 `prev_rad`/`prev_w`/`guiding_vmf` 的 NaN/Inf 自愈清零（根治缓存中毒需开关 SHaRC 恢复）；`sync_img` 改 UBO 恒假判断防优化裁剪；`uint32` 累加溢出防护（`1e7→1e5` + 查询端有效性检查）；`0.077m` 窄缝 `disocc_fast_cache` 收紧（`0.65→1.25×` 且粗级回退不再作用于快路径）；**完整 6-SPP 漫反均值经 `aux.spec_factor` 无损传给 ReSTIR GI**（不再退化成 1-SPP）；DLSS 螺旋半径 2~28px→1.5~14px、窄缝深度阈值 `ndot≥0.85`/`dz≤0.06×vz`、全面 NaN 安全的 pairwise MIS，根治天花板大色块与急甩闪黑 |
| Build70 | **Sparse VDB/LPV 体积 + 程序化云雾 + HDRI 解封**：新增 `PTVolumeSubsystem`（OpenVDB 提取 + 稀疏 Brick Atlas + Majorant/DDA/Ratio Tracking + 黑体 D65 + VVL 点光），binding 36 grid_buf + 38..43 三个 3D sampler；DNA `pathtracing_volume_mode` + RNA/UI 切换；`OB_MESH` 程序化体积节点（TexNoise/ColorRamp/MapRange/Math）实时体素化进 64³ 网格走同一管线（密度直连时 Color 作 scatter、`1-C` 作 absorb 避开 0.5 双重缩放）；解除 `world_caustic_dir.w` 对全部 HDRI NEE 的误杀（6 处），World 环境纹理穿透 Mix/HueSat/BrightContrast/Gamma 并按求值均值缩放强度；体积新增 HDRI 单跳 NEE + 自阴影 + Reference MIS 防双算 |

| Build71 | **体积画质总修 + 表面/体积硬解耦**：精度补丁（CPU 区域均值降采样/包围盒/火焰烟炱/黑体 750K）+ 多跳 Majorant 与墙体遮挡修复；EmberGen 式 8-tap Tri-Cubic B-Spline + 4-SPP 蓝噪分层多采样；Wrenninge 三八度多散射 + VVL 火焰自照明；12³ Brick Atlas + Residual sig_min 无截断阴影 + Local Brick Delta Tracking 无偏多跳；去掉 IIR 预过滤（根除个体素亮暗块）改 7-tap 归一化 Catmull-Rom + Stage B 同步兜底；新增 volume_reconstruct 重构 Pass（MV 时域累积 + T/Depth 引导双边滤波），体积走 aux.vol_* 完全绕开 DLSS-RR/NRD 表面糊核，composite 双边上采样无损合成 |

| Build72（2026-12-21~23，当前形态） | **Sequence Render System + Shadow Catcher/Holdout + Random-Walk SSS**：F12/Ctrl+F12 正式渲染脱离默认 Render Samples，走 Fast AI Sequence (Post-Denoise) / Unbiased Final (Pre-Denoise) 双模式、多样本 Halton 抖动、Cut/Start Warm-up、相机硬切镜检测、SHaRC 帧间策略、Lock Auto-Exposure、Deformation MVs 共 10 项参数；`PTGpuSession` 按 `scene_uid` 跨帧持久化历史并延迟释放（后台回调 0 GPU 调用，规避 `GPU_finish` 空 Context 崩溃）；Shadow Catcher / Holdout 独立 TLAS 掩码 + binding 56 `sc_buf` 耦合 `L_full/L_matte` 比值 + composite 透明 alpha 与 `SC_BUF_ACTIVE` 越界防护；Random-Walk SSS；形变 MV 与 2×2 深度匹配、射线掩码 0x0F、36 SSBO binding、ImageUser 序列贴图、BLAS Refit 与 `curves_sync` 补齐、4 个死 shader 删除。105 文件 / 34761 行全量补丁 |

**Build70 实机效果**（OpenVDB 烟雾，`原理化体积` density/decay/anisotropy + 黑体；`Sparse VDB (LPV)` 模式）：

![Build70 VDB 体积烟雾](gallery/cloud_sea_build70.png)

> 注：Build64 起 DLSS-RR 模式下完全不跑屏幕空间 ReSTIR pass（仅非 DLSS-RR 时保留），默认管线 = 可见性感知 3D ReGIR + SHaRC 级联 + vMF 引导 + 蓝噪分层直接喂 DLSS-RR。筛选项（云絮）实测排除 SHaRC / ReGIR / Albedo 引导图单独致病；**NRD 模式下测 SHaRC 时请取消 ReSTIR GI 勾选**，避免与 b=1 SHaRC 叠加产生白点闪烁。

## 许可证

本项目作为 Blender 的衍生工作，按 GNU GPL v2 或更高版本发布，见 `LICENSE`。NRD、NRI、libxess、DLSS 等第三方组件遵循各自许可证，不包含在本仓库中。

## 参考

- Blender GPU / EEVEE 源码
- [NVIDIA NRD](https://github.com/NVIDIA-RTX/NRD)
- [NVIDIA NRI](https://github.com/NVIDIA-RTX/NRI)
- NVIDIA DLSS / Streamline 官方编程指南
- NRD-Sample 4.17.1
