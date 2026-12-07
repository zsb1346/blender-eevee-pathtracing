# Blender EEVEE Path Tracing

在 Blender 5.3 EEVEE 中接入 Vulkan 硬件 ray query 的实时路径追踪实现，并使用 NRD 4.17.1 做降噪。

> **状态：功能齐备的实时路径追踪实现，持续迭代与实机复验中（当前 Build57）。** 项目早已超出早期原型阶段：统一 Compute / SER 双后端、完整材质节点求值、NEE-AT + SHaRC 引导、NRD / DLSS-RR 降噪、CIE 1931 连续光谱焦散、硬件光追体积、玻璃全链路、运行时可调参数均已落地。仍保留部分待实机复验项与已知限制（见下方「当前状态 / 已知问题」），不宣称生产就绪。2026-12-04 **Build46**（当前补丁）= Build45 + 第二周补丁：NRD 50% 黄色描边修复（1.5% 深度截断 + 反照率相似 + 逐邻域阴影）、NRD 低分 jitter 缩放、AUTO 走 Compute RayQuery、非太阳局部光并入 NRD REBLUR 降噪、1-SPP UI 恢复正常、SHaRC 3 跳打包降寄存器、SSS 能量守恒 + 伴随矩阵运动矢量 + NaN 拦截（黑萤火虫）、DLSS-RR 创建失败反馈 + shutdown 资源释放。Build45 = Build44 + 崩溃/画质修复批：SER RayGen 阴影/探针射线改内联 RayQuery（编译宏 `PT_USE_SER` 拆分，仅主弹跳走 HitObject+ReorderThread）；`pt_trace_pixel` 7 处 `pt_trace_path` 内联合并为统一作业槽 1 处调用；Hero Wavelength 连续色散（锁定单一主波长 0.43–0.66um + 白平衡三原色权重，修掉每跳重抽 3.0 连乘导致的死光线/过曝）；彩虹焦散 6 硬伤修复（64 解析灯+2 发光面+1 HDRI 热点蓄水池、channels=1、防穿墙反向遮挡、纯金属跳过）；HDRI 亮斑方向联动焦散；G-Buffer Reverse-Z 精度吸附 + snap_q 收紧修远距离斜条纹；CPU 逐级 Mipmap 绕开 GPU_shader_bind 崩溃；Denoiser=Off、太阳 Angle 软阴影、自发光 MIS、体积 NRD 天空雾、空指针/时序崩溃修复。Build44 = Build43 + 启动加速（PT 模式跳过重型光栅 shader/材质变体）+ 1-SPP Realtime 模式 + 运行时可调参数（Diffuse Bounces / NEE-AT Candidates / Caustic Grid / Volume Steps / SHaRC Scale&Roughness / PSR / RR）+ 4 个折叠子面板 + 5 个 Guide Debug View。Build43 = Build42 + Phase 1~5（统一 Compute RayQuery / SER RayGen 双模式核心、OpenPBR/Principled 全材质 + Bindless 原生 Mipmap 贴图、Volume 节点解析 / PSR / DLSS-RR 引导 / 路径分解、NEE-AT LightCluster + SHaRC 规范化、Compute 焦散 + 硬件光追体积）= Build41 + 四大架构升级（SHaRC 时域缓存、BLAS 原地 Refit + 毛发、LightBVH/NEE-AT、DLSS-RR + SER RayGen）+ Build29（NRD 接入 Vulkan RenderGraph：`VKNrdDenoiseNode` 异步提交、去掉 `GPU_finish()` / `vkWaitForFences()`）+ Build32（NRD LRU 多视口、`hitDistanceReconstructionMode=OFF`、fast 帧 3→6 / sigma 0.8→1.5、天空 viewZ `1e10`、emission 绕过 NRD）+ Build33（`viewport_id = PathTracingModule*` + `nrd_destroy_viewport()`）+ Build34（视口自适应 NRD 预设、动画跨帧状态、共享 primitive 表、`primitive_count` 上传时序修复）+ **Build35–40（玻璃与焦散全链路）**。
>
> **Build35–36**：玻璃/透明阴影、清漆、真实 IOR、Alpha 透传、次级反弹 Fresnel。
> **Build37**：新增 `eevee_pathtracing_caustics.bsl.hh` 前向光子焦散（256×256、柯西色散、双线性 Splat）、PSR 镜面链、L1 上帧重投影缓存、Post-NRD 确定性 Alpha Over + 玻璃反射/折射。
> **Build38**：修复致命的 `viewZ` 符号冲突（Blender 负 viewZ 导致所有深度比对失败 → 玻璃纯白），全部落盘与比对统一取 `abs(viewZ)`；新增 `pt_eval_hit_lighting()` 真实直接光着色（室内背面不再漏室外天光）；Fresnel 无偏拆分；`composite_pass_` 绑定 G-Buffer 与深度；补齐 Reroute / ColorRamp / Noise / Voronoi / Wave / Clamp / SeparateColor / CombineColor 节点解析。
> **Build39**：磨砂玻璃（Roughness ≥ 0.12）留在 Pass 1 由 NRD 降噪，GGX 粗糙法线微扰；`opaque_hit_t` 初值改 `1e20` 修掉玻璃背后是天空的黑方块；G-Buffer 折射色反除 Fresnel 消除边缘双重变暗；玻璃内部 16 步 TIR 配额。
> **Build40**：焦散包围盒只统计实心折射玻璃（光子不再浪费在窗片上）、光子起点紧贴 AABB；太阳光被实心玻璃截断 → SIGMA 投出真实玻璃影子轮廓；色散从 3 段 RGB 掩码升级为 **Sloan CIE 1931 连续光谱**（归一化白平衡、全光谱彩虹过渡）；`bounce == 1` 出射面确定性折射，光滑玻璃内部颗粒噪点清零。
> **Build41（画质临门一脚）**：关闭曲面金属 PSR、交由 `is_delta_mirror` 无偏追踪（椅子腿反射恢复锐利）；所有局部/面光直接光绕过 NRD REBLUR 30/50px 空域模糊、交 EEVEE Film 多帧累积（图钉/纸边/开关接触阴影恢复锐利）；直接光高光改高度相关 Smith G2；面光 `area_spread` 通量守恒束光；L1 重投影缓存移到 Alpha 穿透检查之后并收紧为正面/远距/朝向相机粗糙漫反射、补齐 `path_hitdist`（桌椅底面与纸背漏光修复）；`light_sync()` 解析 Emission/Blackbody/MixRGB 节点、World Reroute/TexSky 兜底、面光 spread 打包。目标对齐 Cycles 的质感（阳光色温/强度、明暗对比、玻璃影子与焦散）。
>
> **实机已确认（Build40）**：桌面下方出现真实的玻璃影子轮廓 + 集中明亮的聚焦/彩虹焦散；光滑玻璃内部颗粒噪点清零；色散呈连续 CIE 1931 全光谱彩虹过渡。构建通过（0 errors，C++ 与 3 个 BSL 全部重新转译）。产物 SIZE 125041152，MTIME 2026-11-30 11:58:18，MD5 `87e41f5eee47f7a2a36df32774f2b1ef`。
>
> **Build41 构建产物**（待实机复验 5 项视觉差异）：SIZE 125045248，MTIME 2026-12-01 00:29:33，MD5 `636eab5be0f2a967d9a23f68651fb20d`，EXITCODE=0 / 0 errors。
>
> **Build42（架构升级，编译通过）**：
> - **SHaRC 稀疏场景缓存**：4×4 分块时域复用，`eevee_pathtracing_sharc_lib/resolve.bsl.hh` + Compute resolve pass，UI 可开关。
> - **BLAS 原地 Refit**：形变网格/骨骼/布料走 `add_geometry(..., true)` + `update()`（`MODE_UPDATE_KHR`），不再销毁重建；`OB_CURVES` 毛发转交叉双面带进 BLAS。
> - **LightBVH + NEE-AT**：发光三角形收集（type 5）+ BVH 重要性树抽样，首跳/次级弹射全兼容；毛发各向异性着色。
> - **DLSS-RR 全链路**：NGX RayReconstruction + DLUnified，复用 `nrd_*_tx` 零新纹理槽；需 `WITH_EEVEE_PT_DLSS=ON` + `nvngx_dlssd.dll` 放 exe 同目录。
> - **SER RayGen 管线**：VKRTPipeline + Slang 单核心（`pt_trace_core.slangh`），G-Buffer 解包桥接（6 张标准纹理）；有 `VK_NV_ray_tracing_invocation_reorder` 硬件时自动启用，否则回退 Compute rayQuery。**（Build42 当时的核心是桥接骨架、画质低于 Compute；该问题已在 Build43 Phase 1~5 用完整共用核心修复，见下方当前状态表。）**
> - 编译坑修复：BSL create-info 名、`ADD_NODE` 注册（DLSS/RT）、SER unpack extent/SHADER_WRITE/gbuffer、Span→Vector 悬垂、aux SSBO `push_update()`。
>
> **Build42 构建产物**：SIZE 125198336，MTIME 2026-12-02 00:31:57，MD5 `7e65919f7c5a5054ec02987b54e952c7`，编译通过（MSB1011 为 cmake 包装层无关报错）。DLSS DLL `nvngx_dlssd.dll`（rel 版）已部署到 `bin/Release/`。
>
> **Build43（统一核心 + 全特性升级，编译通过）**：
> - **Phase 1**：统一 Slang 单核心（`pt_trace_core.slangh`），SER RayGen 与 Compute RayQuery 共用；新增 `pt_trace_compute.slang`（`-capability spvRayQueryKHR`）；RenderGraph RT 节点改 `ALL_COMMANDS_BIT`。
> - **Phase 2**：完整 OpenPBR / Principled 节点解析（各向异性 GGX、薄膜、 coat/sheen/SSS、多散射）、MaterialRecord 扩到 18 字段；Bindless 256 张原生 Mipmap 贴图（binding 31）、RayCone LOD、法线 TBN。
> - **Phase 3**：Volume 插槽解析、Beer-Lambert、PSR 镜面链、玻璃路径分解 T/R + DLSS-RR guides 混合、连续色散。
> - **Phase 4**：NEE-AT 64 面 LightCluster（type 6，解除 8192 面截断）+ 16×16 屏幕 Tile 反馈蓄水池 + WRS 4 候选（2 Tile + 2 BVH，1 阴影射线）；SHaRC 材料解调 / 自发光分离 / 训练禁 RR / RayCone 门槛。新增 `eevee_pathtracing_neeat_resolve.bsl.hh`。
> - **Phase 5**：焦散改纯 Compute（dispatch 32×32 = 65536 光子，去掉假 FBO）+ 多灯/自发光联合抽样 + GGX VNDF + CIE-1931 连续光谱 + 玻璃内 Beer-Lambert；硬件光追体积（OB_VOLUME 与纯体积 Mesh 转 VolumeRecord OBB，不再当灰块进 TLAS）+ HG 相位 + 体积 NEE 上帝光，binding 14。
> - 编译修复：`.xyz()` swizzle、MSBuild `Path`/`PATH` 大小写重复（须 `env -u Path` 干净环境）、C1060 用 `--parallel 1`。
>
> **Build43 构建产物**：SIZE 129860096，MTIME 2026-12-02 17:25:53，MD5 `920528545D9625D526AE4ABA0BD30D99`，`EXITCODE=0` / 0 errors。DLSS DLL 在位。
>
> **Build44（启动加速 + 1-SPP Realtime + 可调参数，编译通过）**：
> - PT 模式仅请求 `DEFERRED_GBUFFER_SHADERS`，跳过 Deferred Lighting/SHADOW/Probe/SSRT/FAST_GI 静态着色器与特化；材质同步跳过 shadow/volume/probe 变体，sync 跳过原生阴影与体积体素 —— **EEVEE 编译加载时间大幅缩短**。
> - 合并两份 SER SPIR-V 为单份 `pt_raygen_ser.spv`（Slang 编译耗时砍半），删除废弃的 `eevee_pathtracing_taa.bsl.hh`。
> - **1-SPP Realtime (RTXPT)**：视口每帧 `sampling.reset()` + 1 spp，靠 DLSS-RR/NRD 时域稳态；默认关闭。
> - **可调参数**：Diffuse Bounces(4)、NEE-AT Candidates(2/4/8)、Caustic Photon Grid(128/256/512)、Volume Steps(1..8)、SHaRC Voxel Scale/Min Roughness、PSR 开关、RR 开关；全部经 `pt_tuning` / `pt_tuning_f` 传入着色器。
> - UI 重构为 4 个折叠子面板（Sampling & Performance / Guiding & Caches / Ray-Traced Effects / Output & Diagnostics）+ 5 个 Guide Debug View（Normals/Roughness/Albedo/Specular/Motion）。
> - IOR=1.0 直穿无偏折、主表面 NEE-AT 补全、玻璃阴影随 IOR/Roughness 平滑过渡、焦散 5×5 splat。
>
> **Build44 构建产物**：SIZE 128298496，MTIME 2026-12-02 19:43:15，MD5 `5ABDF409FD4BDA63D38C32D675240B7A`，`EXITCODE=0` / 0 errors（`/m:2` 推进 + `--parallel 1` 补漏）。DLSS DLL 在位。
>
> **Build45（崩溃/画质大修复，编译通过）**：
> - **SER 混合后端**：CMake 用 `-DPT_USE_SER=1/0` 拆分 RayGen 与 Compute；`pt_ray_backend.slangh` 宏化——次级反弹主光线走 `HitObject::TraceRay` + `ReorderThread`，阴影/探针射线走内联 `RayQuery::TraceRayInline`（大幅提速）；`pt_trace_compute.slang` 补 `#include "pt_ray_backend.slangh"`。
> - **7→1 路径合并**：`pt_trace_pixel` 的 7 处 `pt_trace_path` 内联改为「1 Diffuse + 最多 2 Specular/Refraction」作业槽 + 统一 1 处循环调用，SPIR-V 体积/编译时间/寄存器占用骤降。
> - **Hero Wavelength 连续色散**：路径首次遭遇色散介质锁定单一连续波长，三原色权重对 [0,1] 积分为 (1,1,1)，零色偏守恒；DLSS-RR 粗糙/电介质二选一砍半多跳光线。
> - **焦散 6 硬伤**：蓄水池抽样只遍历 ≤64 解析灯 + 2 发光面 + 1 HDRI 热点（去掉 512×2 循环）；channels=1；精确白平衡连续彩虹；反向遮挡测试防室内穿顶漏光；HDRI 亮斑方向/净辐照度经 `world_to_env` 旋转上传；纯金属跳过。
> - **崩溃/稳定性**：`PathTracingModule::init()`/`ForwardPipeline::end_sync()`/`Prepass::end_sync()` 空指针判空；HDRI 材质 CPU 逐级 Mipmap 绕开 `GPU_shader_bind` 崩溃；相机 `clip_far` 移 `end_sync` 修首帧断言；`taa_history_b_tx_` 删除白拷贝。
> - **画质**：自发光 MIS 消除双倍能量/暗处沸腾；太阳 Angle 软阴影在 DLSS-RR/Off 模式生效；点光 Radius 采样；体积 NEE 全灯遍历 + 透射率重要性采样 + 天空体积雾交 NRD；G-Buffer `point_screen_to_world` rayQuery 吸附 BLAS 修远距离斜条纹；Denoiser=Off 生效。
>
> **Build45 构建产物**：SIZE 126552576，MTIME 2026-12-03 23:38:22，MD5 `297A1733C2C54E1D38D12E676A3CC086`，`EXITCODE=0` / 0 errors。DLSS DLL 在位。
>
> **Build46（第二周性能与画质修复，编译通过）**：
> - 黄色描边：composite 双边上采样改严格 1.5% 深度截断 + 漫反射反照率相似性约束，`sun_fraction` 按邻域各自乘阴影再混合；删 `upsampled_shadow`。
> - NRD：50% 低分模式的 jitter 按 `trace_extent/extent` 缩放（含 prev），非太阳 Point/Spot/Area/Emissive 直接光拆 `local_diff/local_spec` 并入 NRD REBLUR，只留 Sun 走 SIGMA；光滑玻璃局部高光进 emission 不丢。
> - 1-SPP：删除 `realtime_1spp()` 里 DLSS-RR 强制 true，UI 开关恢复正常（不勾静止渐进收敛，勾选才真 1-SPP）；AUTO 模式默认走 Compute RayQuery（更快），仅显式 RAYGEN_SER 才启用 SER。
> - 稳定性：SHaRC 训练 4→3 跳、norm/demod 打包 10-bit、valid 压位掩码；`pt_to_prev_world` 改伴随矩阵精确逆（负/非均匀缩放、切变 MV 不漂移）；SSS 能量守恒（修 1.65× 过曝）；`pow(1-x,5)` 改乘法 + `clamp_luma/fp16` 加 `isnan/isinf` 拦截（消灭黑萤火虫）；`default_material.flags` 补 prio 14；`dlss_rr_shutdown()` 在 `VKDevice::deinit()` 调用 + stub 配置空实现。
>
> **Build46 构建产物**：SIZE 126718464，MTIME 2026-12-04 14:30:38，MD5 `63BDE8FCF438B9DAD9C9B9F877B5D828`，`EXITCODE=0` / 0 errors。**链接须用 64 位工具链**：`cmake --build ... -- /m:1 /p:PreferredToolArchitecture=x64`（32 位 MSBuild Link task 会在 `CanonicalError.Parse` 处 OOM）。DLSS DLL 在位。
>
> **Build47（性能优化 + DLSS 清晰度修复 + 体积/间接光升级，编译通过）**：
> - **退出清理**：`nrd_shutdown()` 在 `VKDevice::deinit()` 与 `dlss_rr_shutdown()` 一起闭环，销毁全部 NRD viewport 状态。
> - **阴影射线砍半**：`pt_trace_sun_opaque_distance` / `pt_trace_shadow_trans` 合并为单条 0xFFu 遍历（BLAS 全开 OPAQUE 位），亮部像素阴影射线减半；`allow_trans_shadow` 精准分流，深层反弹省掉冗余透明检查。
> - **SHaRC 卸寄存器**：训练缓存迁到 binding(15) `SharcScratch` SSBO，`pt_trace_path` 甩掉 6 个 `sharc_*[3]` 常驻数组，大幅拉高 Warp 并发。
> - **Sobol 稀疏（引入后关闭）**：一度引入 RTXPT 式 Sobol (0,2) 稀疏多跳，实测给 DLSS-RR 喂「黑洞+2×亮斑」高频噪点导致脏糊 → 最终 `pt_pad3 = 4u` 恢复 100% 全像素追踪；AUTO 预设恢复清晰分档 50% / 67% / 75% / 100%。
> - **体积光**：`LightRecord.extra_influence.x` 打包 `volume_fac`（允许 >1.0、不截断、只防负、受 `OB_HIDE_VOLUME_SCATTER` 控制）；太阳按 vol_fac 缩放，局部灯 ≤4 全采 / >4 零射线 WRS（不抽空太阳与 vol_fac=0 的灯）。
> - **NEE-AT 升级**：LightCluster(type 6) 无条件展开成真实发光三角形（不再往灯罩包围盒中心打射线自遮挡，治教室吊灯黑点/天花板火萤虫）；Tile/Global Veach 2-Technique 无偏 wrsMIS。
> - **DLSS/金属画质**：DLSS-RR 加 RTXPT 式 `DLSSRRBrightnessClampK` 尖峰护栏（治金属过爆白扩散）；修 `spec_factor` 在低粗糙金属上被错误放大 ~10 倍送 NRD 的白斑；删除非 PSR 金属用 1-SPP 带噪 `spec_hitdist` 覆写主表面 MV 的虚拟镜像块（治高光拖动模糊/沸腾），主 MV 始终保持真实表面运动矢量。
> - **调灯不沸腾**：仅灯数增减才重置 NRD/DLSS 历史，调亮度/色温/Volume 滑块只快速衰减 SHaRC。
>
> **Build47 构建产物**：SIZE 126640640，MTIME 2026-12-04 17:05:00，MD5 `8995F502E7553A6E9BC56EE0D0F23BC3`，`EXITCODE=0` / 0 errors。SPIR-V `pt_raygen_ser.spv`(908572 B) / `pt_trace_compute.spv`(639744 B) 已重转译并 datatoc 打包。**链接坑**：32 位 MSBuild Link task 约 2GB 上限，OOM 后留残缺 exe 且 MSBuild 会误判 up-to-date；须用 64 位工具链，并把残缺 exe **及** `blender.tlog/link.*.1.tlog` 一起**移走/删除**（仅把 tlog 截断成 0 字节无效，会被当「无需链接」假成功）才强制真链。DLSS DLL 在位。
>
> **Build48（DLSS 4.5 RR2 + 画质第一批 8 项 + RCAS/判空收尾，编译通过）**：
> - **DLSS 4.5 RR2 / SDK 310.9.16**：默认 `NVSDK_NGX_RayReconstruction_Hint_Render_Preset_F`（DLSS 4.5 第 2 代 Transformer），`EEVEE_PT_DLSS_PRESET=D/E/F/0` 可 A/B；CMake 自动探测 SDK 目录 `310.9.16 → 310.9.1 → 310.5.3`。运行时须用 310.9.1+ 的 `nvngx_dlssd.dll`（Release 版，带 NVIDIA 签名），旧 DLL 会安全回退到默认行为。
> - **相机矩阵**：`NVSDK_NGX_Parameter_SetVoidPointer` 传 `WorldToViewMatrix`/`ViewToClipMatrix`（深拷贝进 `DlssPayload` 避免异步悬垂）+ AutoExposure flag + `MV.Scale_X/Y=1`；`EEVEE_PT_DLSS_JITTER_SIGN=-1` 可现场翻 Jitter 符号。
> - **Jitter**：PT+DLSS/1-SPP 改用 64 相位 Halton(2,3)，低追踪分辨率下按 trace_extent 缩放覆盖完整 [-0.5,+0.5]。
> - **G-Buffer 亚像素对齐**：`uv_trace` 精确抖动中心重建主射线/运动矢量，`src_px` 整像素只用于 texelFetch 采样，吸附容差放宽。
> - **RayCone / 材质 LOD**：新增 `pt_tri_lod_const()` 替换透明阴影/PSR/玻璃探针采样的 `0.0f` Mip 常数；`pixel_spread` 改用输出高度。
> - **无偏 MIS**：NEE-AT 的假 `nee_proxy_pdf` 换成真 `nee_solid_pdf`（flux/tile pdf + 面积/余弦）；SHaRC 自发光 MIS、训练 4→5 跳、`sharc_len==3` 查上一帧 Temporal Bootstrapping、demod 限幅；取消 DLSS 下 13.5× Diff/Spec 二选一 Russian Roulette。
> - **HDR-safe RCAS**：DLSS-RR 输出后加 5-tap 对比度自适应锐化（0.45），`max(r,g,b)` 通道 Reinhard 映射保色相、防高饱和单通道溢出；不向辅助函数传 image2D（避免 BSL 编译失败/空指针崩溃）。
> - **合成器崩溃判空**：`get_compositor_root_log` 加 `ID_SCE` 类型校验 + `scene->runtime` 判空，`get_contextual_tree_logs` 入口加 `snode.edittree` 判空（修 `new_compositor_effect_node_group()` 后 `0xFFFFFFFFFFFFFFFF` 访问违例）。
>
> **Build48 构建产物**：SIZE 126702080，MTIME 2026-12-05 18:18:56，MD5 `37D57EDA60DDA616D94EDF096B9DE17A`，`EXITCODE=0` / 0 errors（真链、含 RCAS 5tap 与新环境变量串）。SDK 310.9.16 SDK + `nvngx_dlssd.dll` 310.9.16（48MB，NVIDIA 数字签名 Valid）已部署。**编译坑**：换 310.9.16 头文件后 `bf_gpu` 全量重编易触发 C1060 编译器堆不足，重试即可；须用 64 位工具链 `/m:1 /p:PreferredToolArchitecture=x64`。**SDK 升级注意**：`CMakeCache.txt` 若已缓存旧 `DLSS_ROOT_DIR` 会跳过自动探测，须手动改成新 SDK 路径（或删 cache 重 configure）。
>
> **Build49（SHaRC 独立训练 Pass + SER 主内核瘦身 + 大场景适配，编译通过）**：
> - **SHaRC 训练彻底独立**：新增 `shaders/pt_sharc_train.slang`（8×8 compute，W/4×H/4 网格），训练从主像素 1/16 线程的「陪跑」搬出；训练节点栈放寄存器 `PtSharcTrainNode nodes[3]`，不再读写全局 `sharc_scratch_buf_`（缩到 `resize(1)` 占位）；主路径 `pt_trace_path` 剥离全部 `is_sharc_train`/`sharc_slot`/逆向传播，SER 主内核大幅减负。
> - **性能档位**：BALANCED / ULTRA_PERF 且开 SHaRC 时，实时漫反射压到 2 跳，3 跳后由 SHaRC 缓存兜底。
> - **SER 瘦身**：`spec_ilist[2]` 压成单个 `spec_ilist0`；超粗糙哑光材质（`roughness > 0.60 && spec < 0.06`，白墙/水泥/布料）跳过第 2 条高光追踪，大室内场景光线数近半。
> - **G-Buffer**：`snap_q` 4 步递增 rayQuery 压成单次区间查询，省 3/4 rayQuery 指令。
> - **大场景 / 开发加速**：SHaRC 体素级联从 level 7（6.4m）扩到 level 12（204.8m），训练写入与查询 clamp 同步；新增 `EEVEE_PT_FAST_SHADERS`（默认 ON，Slang Release 走 -O1）加快 shader 编译与首次建管线。
>
> **Build50（Phase 1 性能与管理优化，编译通过）**：
> - **HiZ 保留**：`hiz_buffer.update()` 仍在 `if (path_tracing.enabled())` 之前——原生 AO 节点 `ShaderNodeAmbientOcclusion` 依赖 HiZ，更新本身仅零点几毫秒，不牺牲节点正确性换微小帧率。
> - **按需 snap_q**：`gbuf_unpack` 原生分辨率 + 静态像素跳过硬件光线吸附（`need_snap = res != full_res || has_vel`），vp 提前读取复用，去掉重复读取。
> - **Bindless 非一致采样**：GHOST 开启 `shaderSampledImageArrayNonUniformIndexing` + `descriptorBindingSampledImageUpdateAfterBind`；三个 slang 编译加 `-capability spvShaderNonUniformEXT`；`pt_sample_mat_tex` 从 `WaveReadLaneFirst` 串行循环改 `NonUniformResourceIndex(idx)` 直接采样，消除 Warp 串行等待。
> - **材质缓存**：`SyncedMaterialEntry` / `synced_material_cache_` 按 `Material*` 去重，同帧同材质只遍历一次 bNodeTree，缓存命中完整保留 transmissive/refractive 标记。
> - **合并直接光求值**：主表面与 PSR 虚像统一在 PSR 块后只调用一次 `pt_eval_primary_direct`（原来两处），降低 Shader 体积与寄存器压力；PSR 天空分支复用 `pt_eval_world`。
> - **Hair/SSS/SHaRC 能量守恒**：SSS 权重改 `sss_w / sss_prob`（去掉 2.86× 脉冲沸腾）、prob 收紧到 0.85；Hair 反照率 clamp 0.98、权重 0.92/0.88；Specular 去掉误乘的 `inv_non_sss`；SHaRC 查询加亚体素切平面抖动双查询消级联跳变。
>
> **Build50 构建产物**：SIZE 127123968，MTIME 2026-12-06 14:56，MD5 `A2DD8919FDEC157AEC6F8BD2B73B627C`，`EXITCODE=0` / 0 errors（真链，比 Build49 小 304KB）。SPIR-V 14:36 全转译（pt_trace_compute 780836 / pt_raygen_ser 1077396 / pt_sharc_train 165820 B）。INSTALL 0 error、UI 脚本 MD5 `a04e1e55e1c850b8a1ba9aee0525b7f3` 一致。
>
> **Build51（Phase 3A 单文件去重，编译通过）**：
> - **两个唯一入口**：`pt_decode_hit_surface`（几何/TBN/UV/材质解包，含 `PtHitSurface`）与 `pt_sample_surface_bsdf`（完整 BSDF 采样，含 `PtBsdfSample`）——贴图/法线/材质读取与散射采样在全管线各只保留一份。
> - **四处收口**：`pt_trace_path` 整体重写、PSR 循环体、Layer T 折射探针循环、`pt_sharc_train_pixel` 循环体全部改调这两个函数；以后材质沸腾/发黑/能量问题改一处，主路径 / PSR / 玻璃透射 / SHaRC 同时生效。
> - **约束遵守**：不新建 `.slangh`、不改 CMakeLists、不动体积雾逻辑、不动 DNA；`hiz_buffer.update()` 仍在 PT early-return 之前（原生 AO 节点保住）。
> - **规模**：`pt_trace_core.slangh` 4120→4028 行；git 单文件 +573/−665（净减 92 行）。
> - **构建产物**：exe SIZE 127255552，MTIME 2026-12-06 15:23:59，MD5 `8970CDC29A4EE08990DFE41DA22AD80B`，`EXITCODE=0` / 0 errors（真链）。SPIR-V 15:22 全转译（pt_trace_compute 815480 / pt_raygen_ser 1124688 / pt_sharc_train 215504 B）。INSTALL 0 error、UI 脚本 MD5 `a04e1e55e1c850b8a1ba9aee0525b7f3` 一致。
>
> **Build52（4 组 bug 修复，编译通过）**：
> - **Film bypass 不再卡死**：`eevee_film.cc` 的 `Film::accumulate(..., bypass)` 不再 `return` 跳过 `swap()`/`copy_ps_`，改成 `data_.use_history=0` + `uniform_data.push_update()` 走完整累积+交换流程（100% 当前帧、0% 历史），`use_history=1` 回写加 `!bypass` 保护。修 Debug View / 1-SPP 切回后视口停在旧帧"卡死"。
> - **display_current 发灰**：`eevee_film.bsl.hh` 输出 `float4(c.rgb, 1.0f - c.a)`——`combined_tx.a` 存的是透射率，须反转成不透明度，修视口露出灰色界面背景。
> - **Bump 法线死黑斑**：`pt_trace_core.slangh` 的 `n` 改可变；`prim_off_n` 对所有表面读 `pre_aux`（无预信息且透射/光滑才 trace ray），`n·prim_off_n<0.2` / `dot(n,wo)<0.05` 温和钳制、`wi_d` 不射入几何背面——DLSS-RR 与无降噪下砖缝/木纹/圆石黑斑消除，保留锐度。
> - **versioning 0 值兜底**：`versioning_503.cc` 补旧文件漫射反弹=4 / NEEAT candidates=4 / caustic grid=256 / volume steps=2 / SHaRC scale=1.0+roughness=0.35，修面板显示 0 异常。
> - **构建产物**：exe SIZE 127259648，MTIME 2026-12-06 18:00:19，MD5 `8ED8A2C816AFAAB01DF0710B71FC852A`，`EXITCODE=0` / 0 errors（真链）。SPIR-V 17:58 重转译。INSTALL 0 error、UI 脚本 MD5 `a04e1e55e1c850b8a1ba9aee0525b7f3` 一致。
>
> **Build53（MC.blend 切场景 OOM 崩溃修复，编译通过）**：
> - **真因**：`MEM_new_uninitialized_aligned` 分配失败返回 nullptr，`StorageArrayBuffer::resize` 不判空就 memcpy → VCRUNTIME140 写 0x0 崩；根因是 end_sync 把几百 MB 临时 Vector 上传 GPU 后一直不释放，切 MC.blend 时提交内存见底。
> - **释放临时数组**：`end_sync` 里 `tri_aux_buf_.push_update()` 后 `primitives_` / `tri_aux_` 立即 `clear_and_shrink()`；`build_light_bvh()` 后清 `instances_` / `emissive_*` / `local_light_bounds_` / `light_bvh_*`（`lights_` 保留，render 还要读太阳方向）。
> - **按需分配**：`render()` 开头加 `extent<=0` 保护；`caustic_buf_` 只在有折射玻璃且开焦散时按全屏分配（否则 1 元素），`sharc_buf_` 同理按特性标志；`data_buf_.caustic_bounds_min.w` 提前同步（在 `data_buf_.push_update()` 之前）；resize 后判 `as_span().data()==nullptr` 防空指针写崩。
> - **构建产物**：exe SIZE 127260672，MTIME 2026-12-06 18:44:58，MD5 `FC659F0DD81350536FBDA534D75AD4F0`，`EXITCODE=0` / 0 errors（真链）。INSTALL 0 error、UI 脚本 MD5 `a04e1e55e1c850b8a1ba9aee0525b7f3` 一致。
>
> **Build54（MC.blend 画质修复批，编译通过；本批不含曝光修复）**：
> - **能量守恒**：`pt_multi_scatter_specular` 改 Fdez-Agüera/Turquin 精确公式（用 `pt_approx_spec_integral_ggx` 算 E_wo，两函数顺序对调）；`pt_eval_bounce_direct` 三处 fres 补多重散射补偿；`pt_trace_pixel` 高光 `ndotl<=0` 时 `roughness>0.25` 走余弦半球挽救不再丢弃能量；SHaRC 的 `sharc_diff` 放宽到 `s.metal<0.25 || s.rough>=0.65`，极粗糙金属也能进缓存。
> - **阴影/Alpha 漏光**：`pt_trace_shadow_trans` 快路径只在全场景无 0x02u 实例时走 0x01u（TLAS mask 是实例级），`max_steps = allow_transparent ? 4 : 2`；不透明材质不再偷读图集 Alpha（`PT_MAT_FLAG_HAS_ALPHA` 守卫 2 处 + 注释），独立 alpha 贴图采样锥钳到 0.02；焦散 oq/vq 射线改 0xFFu + 材质 flags 判断。
> - **NRD / Debug 视图**：`ld_hd`/`ls_hd` 下限降到 0.05、`diff_factor` 下限 0.02→0.05；NRD 解调辐射度钳制到 `max(clamp_indirect*4, 64)`；`ycocg_to_linear` 保色相向灰度轴回拉消 #FF0000；NRD 预模糊半径 30/50→16/30；DLSS-RR 下 debug mode6/8 写 raw，composite 不再读 UNORM_8 阴影图。
> - **DLSS-RR**：关闭 AutoExposure（Blender 曝光/OCIO 在后段完成）、固定 `Pre_Exposure=1.0`（**此项为一致性保障，非曝光修复本轮**）。
> - **构建产物**：exe SIZE 127299072，MTIME 2026-12-06 23:10:14，MD5 `45272706A695A9E60651D1BE55C56627`，5 文件 +135/−42，`EXITCODE=0` / 0 errors（真链）。SPIR-V 23:08 全转译。INSTALL 0 error、UI 脚本 MD5 `a04e1e55e1c850b8a1ba9aee0525b7f3` 一致。
>
> **Build55（MC 图集材质过曝根治，编译通过）**：
> - **真因**：MC 的 122 个共用图集 Opaque 材质节点链里混了 AO / Group / 程序化纹理等未完全支持的节点，`eval_color_socket` 遇到就返回默认 `0.8`；但 `tex_tint = em.base_color / 贴图均值` 仍拿这个假值去除暗贴图，`0.8/0.16≈5` → 整片木头/石头炸亮 3~5 倍发白。
> - **修复**：`eval_color_socket` 加 `bool *out_resolved` 追踪，未解析节点/空 socket/超深/不支持节点一律置 false；Principled/Diffuse/Glossy/Glass/Transparent/Translucent 六处传入状态，MixShader/AddShader 做 `&&` 合并；`tex_tint` 只在 `idx_base>=0 && em.base_color_resolved` 时算比例补偿，且 `std::clamp(..., 0.0f, 1.5f)`。
> - **顺带**：AO (`ShaderNodeAmbientOcclusion`) 与 `ShaderNodeGroup`/`NodeGroupOutput` 在 `eval_color_socket` 和 `find_socket_image` 两处都加了穿透，让原本被误判未解析的链能正确求值；Invert 插槽 `Fac`→`Factor`、BrightContrast `Bright`→`Brightness`（JSON 确认的标识符）。
> - **构建产物**：exe SIZE 127300096，MTIME 2026-12-07 01:09:23，MD5 `670E48E328E7A9589637211F9D9059FF`，1 文件 +78/−20，`EXITCODE=0` / 0 errors（真链）。INSTALL 0 error、UI 脚本 MD5 `a04e1e55e1c850b8a1ba9aee0525b7f3` 一致。
>
> **Build49 构建产物**：SIZE 127428096，MTIME 2026-12-05 18:51:00，MD5 `3C381092C29B3321F01D2CEE54B31024`，`EXITCODE=0` / 0 errors。5 个 SPIR-V 全重转译，含新增 `pt_sharc_train.spv`(168328 B)。**推荐编译方法（用户实测）**：已有 cache 上增量 `cmake --build <build> --config Release --target blender --parallel 2`（15.7GB 内存下 `--parallel 4` 触发 C1060；勿同时开两个构建否则 MSB3491 文件锁；只改 shader 时可删 `gpu_shader_create_info.obj`/`gpu_shader_dependency.obj`）。310.9.16 若报 `LNK2005: NGXProgressCallbackHelper::tls_OriginalCallback` 多重定义，删掉 `vk_dlss_rr.cc` 顶部 `#define NVSDK_NGX_HEADER_ONLY`（当前源码已无）。
>
> 历史修复：视口红弧、间接光近 0 回归、SIGMA 硬阴影、视口 PT 被 `taa_samples` 截断、Debug View 时间累积污染、间接光溢出/青色条纹/点光 firefly/emission 解调、转视角历史被逐帧清空、运动矢量与历史键碰撞、动态实例历史键、间接光越弹越亮、MV 屏幕边界历史误用、build24c GBuffer 提前 release 崩溃。仍需多场景/多 GPU/不同分辨率复验；次级反弹材质、BLAS 索引映射等仍未完成。
>
> **已回退**：动画闪烁/相机修复（PersistentRenderHistory 跨帧缓存、proj_changed）和旧 3A 光追体积雾及其修复（RIS、fwidth 曲率、管线缓存清空）已撤销，不在当前补丁中；Build43 的体积是全新 OBB + HG 实现（VolumeRecord），与旧 3A 无关。

这个仓库只包含**源码补丁、文档、测试脚本和测试场景**，不包含完整 Blender 源码或构建产物。完整 Blender 工作区约 16 GB，不适合直接放进 Git 仓库。

## 功能

- Vulkan `VK_KHR_ray_query` 硬件光线追踪路径追踪
- 多 bounce 间接漫反射
- GGX 金属/电介质双 lobe
- 真实阴影 ray
- SIGMA 太阳软阴影
- 世界背景参与间接光
- 面光 BSDF 高光采样
- NRD 4.17.1 REBLUR diffuse + specular 降噪
- 最终 TAA 时间累积（色度加权误差 + 固定最小权重）
- 视口 PT 无限累积采样，不再被 `taa_samples` 截断
- Debug View 单帧直通，绕过 TAA 与 film 两级累积，切回合成时历史干净重启
- 与 EEVEE 运动矢量同源的历史键（`draw::ObjectKey`）：普通物体、CoW、Alt+D 关联复制、集合实例、几何节点动态增删实例均可正确累积
- 运动矢量统一 Y 轴 top-down、DX `[0,1]` 矩阵与 unjittered 投影；屏幕外进入的像素保留真实越界 MV
- 间接光能量守恒：`(1-F_env)` 漫反射补偿 + 高度相关 Smith GGX G2/G1 高光权重
- 性能优化：主相机射线去重、移除冗余 taa_pass、跳过空栅格、TLAS/depsgraph 缓存
- EEVEE Raytracing 面板中的 `Path Tracing` 方法和参数
- 编辑模式自动回退普通 EEVEE，避免崩溃
- NRD `OUT_VALIDATION` 覆盖层（诊断用）
- 材质记录 dump（`pt_materials.json`）
- 玻璃阴影穿透：全透射物体 `vis_mask=0x02`、阴影射线掩码 `0x01`、主 GI 射线保持 `0xFF`（玻璃可见可折射但不投黑影）
- 单光源随机抽样：bounce≥1 直接光每反弹随机抽 1 盏灯并乘 `light_count` 保持无偏，多灯场景提速
- 次级玻璃折射：Principled Transmission 走折射分支（Fresnel 反射/折射选择，`did_refract` 偏移光线起点）
- HDRI 世界环境间接光：World 节点树解析（Environment Texture + Mapping Rotation + LightPath IsCameraRay），HDRI 降采样上传 GPU，次级反弹 miss 采样；主天空直读原生 `background.render` 输出
- 完整材质节点求值：图片均值（16×16 网格，消除多反弹发白）、Mix/MixRGB/Add、ColorRamp/RGB/Invert/Gamma/BrightContrast/HueSat、Value 节点、贴图均值
- NRD roughness 双 lobe：玻璃/透射用最锐利 lobe，修 NRD 虚拟视差
- 独立 `NRD` 色彩管理 View：Uncharted2 tonemap（与 NRD-Sample 精确一致）+ sRGB，不改 PT 内部链路、不污染 NRD 输入/TAA 域

## 当前状态

| 模块 | 状态 |
| --- | --- |
| Vulkan ray query / BLAS / TLAS | 可用；BLAS 按 `const Mesh*` 共享并按 `sync_id_` 回收，TLAS/depsgraph 缓存 |
| 路径追踪 shader | 可用，覆盖基础 diffuse/specular；间接光能量守恒已修；Build42 新增 NEE-AT 树抽样 + type 5 自发光三角形 + 毛发各向异性 |
| NRD + NRI + TAA | 已接入；红弧、溢出、firefly、历史清空均已修复，build18 稳定；Build42 新增 DLSS-RR 后端（需开 `WITH_EEVEE_PT_DLSS`） |
| SHaRC 时域缓存 | Build42 新增，4×4 分块稀疏复用 + Compute resolve，UI 可开关 |
| BLAS 原地 Refit | Build42 新增，形变网格走 `MODE_UPDATE_KHR` 不再销毁重建；`OB_CURVES` 毛发进 BLAS |
| SER / VKRTPipeline | Build42 新增，Build43 起与 Compute 共用同一份完整 Slang 核心（NEE-AT / SHaRC / 体积 / 光谱焦散）；显式 RAYGEN_SER 时启用，Build46 起 AUTO 默认走更快的 Compute 后端。旧「桥接骨架、画质低于 Compute」的说法已过时，两条后端画质/性能 A/B 待实机验证 |
| 运动矢量 / 历史键 | 已重构；`draw::ObjectKey` + unjittered DX 矩阵 + 越界 MV，Viewport 3 纯黑 |
| 视口 PT 采样 | 已修复；无限累积，不再被 `taa_samples` 截断，RNG 无 8 帧循环 |
| SIGMA 太阳软阴影 | 已接入；0.5°/10° A/B 可见差异 |
| Raytracing UI | 可用 |
| 编辑模式 | 已修复 |
| 首交点全材质节点系统 | build24/25 已接入：首交点走 EEVEE G-Buffer + 全材质节点求值（Principled/Mix/Diffuse/Glossy/Emission/Glass/Thin Glass/Translucent/SSS/Clearcoat，贴图/UDIM/ColorRamp/Noise/Voronoi/Bump/几何节点属性），省掉主相机 Ray Query；运动矢量优先用原生 `vector_tx`（骨骼/布料动态） |
| 次级反弹材质 | build28：次级反射/折射走完整 MaterialRecord（含 transmission/ior）；贴图按图片均值代入，未逐 texel 采样 |
| transmission / emission / volume / hair | 首交点和次级反弹均已覆盖 transmission/emission；Build42 新增毛发各向异性着色 + OB_CURVES 进 BLAS；**Build43 新增硬件光追体积**：OB_VOLUME 与纯体积 Mesh 转 VolumeRecord OBB（binding 14，不再当灰块进 TLAS）+ World Volume + HG 各向异性 + 体积 NEE 上帝光 |
| DeferredLayer 着色分支 | build24：PT 模式下 prepass_add/material_add 折射并入 opaque_layer_，`DeferredLayer::render` 跑完 GBuffer 写入后提前返回（跳过阴影/SSRT/光照/SSS/Combine）；GBuffer release 推迟到 PT submit 之后 |
| 玻璃阴影 / 折射 | build27/28：`vis_mask`+阴影掩码穿透、单光源抽样提速、次级玻璃折射、`nrd_roughness` 双 lobe |
| HDRI 世界环境 | build28：World 节点树解析 + HDRI 上传 + 次级 bounce miss 采样；主天空直读原生世界渲染 |
| 色彩管理 | build28：新增独立 `NRD` View（Uncharted2 SPI1D LUT），在 View 下拉切换，不改 PT 内部链路 |

已知问题：

**Build42 实机未解决（2026-12-02 教室场景测试）：**

- **切 RENDERED 视口崩溃**：加载 `测试场景/classroom/教室.blend`（12 个链接库 blend）后，把 3D View 切到 `RENDERED` 立即 `EXCEPTION_ACCESS_VIOLATION (0xc0000005)`，崩在 `ntdll.dll`，异常读取地址 `0x000028FE000028FD`（高/低 32 位都像像素坐标/索引，疑似 `int2` 越界或脏索引当指针），两次复现地址一致。crash 日志见 `%TEMP%\教室.crash.txt`。崩溃时加载模块列表里**没有** `nvngx_dlssd.dll`，说明发生在 DLSS Init 之前，嫌疑指向 Build42 新增的 `curves_sync` / 形变 BLAS refit / 自发光三角形收集 / LightBVH 构建在库链接场景下的越界；PDB 未加载所以堆栈只有 ntdll，需带符号复现定位。
- **轴向翻转**：教室场景部分导入资产（经 `RuriRipperImporter` 从游戏导入的 mesh）在视口里呈黑/白块、法线与坐标轴朝向异常（见问题截图）。疑似导入器坐标系转换（Y-up↔Z-up）或负缩放导致的面朝向翻转，尚未确认是否由补丁引起；需在原生 Blender 5.3 对照验证。
- **SER 核心（Build43 已升级）**：`pt_trace_core.slangh` 在 Phase 1~5 已移入完整 NEE-AT / SHaRC / 体积 / 光谱焦散逻辑，与 Compute RayQuery 共用同一份核心；旧的“骨架画质低”问题已不存在，但 SER 与 Compute 两条后端的画质/性能 A/B 仍需实机验证。
- **Build43 编译期已通过**（6 份 SPIR-V，含 `pt_trace_compute.spv`），但画质/性能与 DLSS 降噪组合尚未做实机 A/B；教室场景的崩溃与轴向翻转问题需在新产物上复验。

**历史遗留：**

- 首交点已接入全材质节点系统，但次级反弹（bounce≥1）仍走简化 MaterialRecord，未读到完整节点树。
- 多材质或存在隐藏面时，BLAS 与 primitive 表的索引映射仍可能不一致。
- 金属 NRD 反射仍偏糊；BLAS 原地 Refit 虽已实现（`MODE_UPDATE_KHR`），但库链接场景 + 形变同时存在时仍可能 stale（待实机复验）。
- NRD/NRI/libxess 目前是 Windows 原型集成，尚未做成正式的可选模块。
- Headless still 每次从 sample 0 开始，跨帧 TAA history 不连续；跨帧验证需要 GUI viewport 或多 redraw harness。
- build25~28 只做了编译与启动验证（切 PATH_TRACING 不再崩溃），Bistro 发白/酒杯死黑/背面自发光/HDRI 间接光/玻璃阴影与帧率仍需 GUI 复验；NRD View 色调已做数值验证（LUT 逐点零误差、端到端 0/255 差），但未做主观观感复验。

## 快速开始

完整步骤见 `BUILDING.md`。简要流程：

1. 获取 Blender 5.3 源码并切到基线提交 `7463664d`。
2. 应用补丁：

   ```bash
   git apply --3way patches/0001-eevee-pathtracing.patch
   ```

3. 准备 NRD-Sample 4.17.1，并配置 `NRD_SAMPLE_ROOT`。
4. 使用 Visual Studio 2022 和 Vulkan 后端构建。
5. 把 `NRD.dll`、`NRI.dll`、`libxess.dll` 放到 `blender.exe` 同目录。
6. 用 `--gpu-backend vulkan` 启动，Raytracing 面板选择 `Path Tracing`。

## 仓库结构

```text
patches/0001-eevee-pathtracing.patch   # 应用到 Blender 5.3 的源码补丁
docs/ARCHITECTURE.md                   # EEVEE / NRD 数据流与架构
docs/FIX_CHECKLIST.md                  # v3 修复清单、验证与回归命令
docs/REFERENCE_NOTES.md                # 参考实现与许可证边界
docs/STATUS.md                         # 当前验证状态和未决问题
tools/pt_test.ps1                      # 构建/批量渲染测试入口
tools/pt_auto_test.py                  # Blender 内测试 case
tools/create_pt_test_scenes.py         # 生成 room/motion/material 测试场景
tools/render_pt_baseline.py            # 渲染确定性 baseline
tools/run_eevee_pt.bat                 # Vulkan 启动脚本
scenes/pt_test_scene.blend             # 最小测试场景
scenes/pt_test_room.blend              # 房间 + 三种材质球
scenes/pt_test_motion.blend            # 10 帧运动/相机测试
scenes/pt_test_material.blend          # 纹理与程序化材质测试
baseline/                              # motion/room/material 基线
```

## 测试

```powershell
.\tools\pt_test.ps1 -Blender "C:\path\to\blender.exe" `
  -Scene ".\scenes\pt_test_room.blend" -Cases normal,no_history,raw,validation,rr
```

查看所有 case：

```powershell
.\tools\pt_test.ps1 -Blender "C:\path\to\blender.exe" -ListCases
```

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
| `EEVEE_PT_NRD_VALIDATE=1` | NRD validation 覆盖层（等价于勾选面板 `NRD Validation`）|
| `EEVEE_PT_DEBUG_RESET=1` | 输出 `PTDBG` 视口采样/重置日志，用于验证累积 |
| `EEVEE_PT_DUMP_MATERIALS=1` | 写 `pt_materials.json` |

## 许可证

本项目作为 Blender 的衍生工作，按 GNU GPL v2 或更高版本发布，见 `LICENSE`。NRD、NRI、libxess 等第三方组件遵循各自许可证，不包含在本仓库中。

## 参考

- Blender GPU / EEVEE 源码
- [NVIDIA NRD](https://github.com/NVIDIA-RTX/NRD)
- [NVIDIA NRI](https://github.com/NVIDIA-RTX/NRI)
- NRD-Sample 4.17.1
