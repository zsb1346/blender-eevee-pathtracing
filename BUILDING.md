# Building

> 当前状态（2026-12-17）：本文构建步骤有效，当前补丁为 **Material Phase 3**（基于 SmokeRender3.7，Build70 体积分支；编译通过 exe SIZE 150822912 / MD5 `4921bd3ba0b1a0c15f0ca87f3e63f165`；已知问题：转动视角产生裂纹、偶发 ShaderToRGB 渲染错误）；SmokeRender3.7 编译通过、exe 真链成功（0 error）：SIZE 148480000 / MD5 `b41d86cb4f75f2de0e42c00d66d37d8e`（VDB 显存 OOM 根治：FP16/UNORM8 格式压缩、Atlas/Vel 2 槽 Ring + 单槽保护、大纹理子区域上传、6³ 速度场、零画质妥协）（Build70 + 体积画质总修 + 表面/体积硬解耦重构；新增 `eevee_pathtracing_volume_reconstruct.bsl.hh` 与 12³ Brick Atlas，含 7-tap Catmull-Rom / Residual Ratio Tracking / VVL 火焰自照明）。Build70 编译通过、exe 真链成功（0 error）：SIZE 137957376 / MD5 `b1387560bc3be46dd1cbcd221ef0b43b`。**新增文件**：`eevee_pathtracing_volume.cc/.hh` + `shaders/pt_volume.slangh`，改 DNA `pathtracing_volume_mode` 触发全量重编，**首次应用补丁须重新 configure**（Generating done 约 90s）；增量用 `--parallel 1`（Build70 时 C 盘仅剩 2.4GB，2 路并发曾触发 C1060）。Build71 编译通过、exe 真链成功（0 error）：SIZE 155512320 / MD5 `da89552f04c1b0f51cafbe42355700f0`；巨型 spv.c 需在 PowerShell 里设 CL 环境变量为 /Zm1000 提升编译器堆（Git Bash 里设会把斜杠当路径转换报错）；链接期 LNK1102 需保证提交内存充足（关 Chrome 或重试）。Build69 = 纯 Shader 热修复（SHaRC NaN/Inf 自愈 + uint32 溢出防护 + 窄缝 disocc 收紧 + 6-SPP 无损传给 ReSTIR GI + DLSS 螺旋半径/深度阈值收紧）：SIZE 128060928。Build68 = 里程碑 A/B/C（SHaRC 五大 Bug 修复 + Bounded VNDF + ReGIR 1.3 Onion + 世界空间 ReGIR GI + DLSS 曝光接管 + 自适应 SPP + ReSTIR-PT-Enhanced 单向大核矢量借光 + 单射线限幅根治后退偏暗，exe SIZE 128047104）。Build67 = NEE-AT 可见性降权收敛到 2× + 首跳解析灯阈值 16 + SHaRC level±2 & 粗级回退 + Disocclusion auto-cap + 极小 Albedo 归零（exe SIZE 127929856）。Build66 = HDRI 重要度 NEE/MIS + NVIDIA sqrt(3) 门控 + hit_p 预热 + 6 主轴向/双 CAS + 暗色不丢漫反射 + AutoExposure 环境变量开关（其 exe 曾因 C 盘空间耗尽 LNK1102 未重链，Build67 已解决）。之前 Build65 期成功链接的 exe SIZE 127779840 / MD5 `dbe2466fc759dc5fd60173e0b66c5f33`（0 error 真链）。Build64 = 可见性感知 3D ReGIR + UI 切换 + SHaRC 级联 + RenderGraph 串行 + Film TAA 边框 + DLSS-RR AutoExposure。Build63 = DLSS-RR MV Y 双重反转/半透明 BSDF/Spec HitDist 修复 + NEE-AT WRS 权重封顶。Build62 = SHaRC 变暗根治 + 曝光归一化/蓝噪 + ReSTIR RTXDI 去相关（默认关闭）。Build61 = 引入 ReSTIR GI（有已知 Bug）。Build60 = SHaRC 稳定性 + 暗部补采样 + README 重构。Build54 + MC 图集材质过曝根治：base-color 节点链 out_resolved 追踪、未解析不做 tex_tint 补偿、钳到 1.5、AO/Group 穿透；exe SIZE 127300096 / MD5 `670E48E328E7A9589637211F9D9059FF`，0 error 真链 + INSTALL 0 error）。Build54 = Build53 + MC.blend 画质批：能量守恒多散射修复、阴影/Alpha 实例级 mask 漏光修复、不透明图集 Alpha 守卫、NRD hit-distance/YCoCg 防护、焦散可见性、DLSS-RR debug 路由；**本批不含曝光修复**；exe SIZE 127299072 / MD5 `45272706A695A9E60651D1BE55C56627`，0 error 真链 + INSTALL 0 error）。Build53 = Build52 + MC.blend 切场景 OOM 修复：end_sync 上传后 clear_and_shrink 释放数百 MB 临时 Vector、caustic/sharc buffer 按需分配 + 空指针防御；exe SIZE 127260672 / MD5 `FC659F0DD81350536FBDA534D75AD4F0`，0 error 真链 + INSTALL 0 error）。Build52 = Build51 + 4 组 bug 修复：Film bypass 走完整 accumulate+swap 不再卡死、display_current alpha 反转修发灰、Bump 法线几何钳制消 DLSS-RR/无降噪黑斑、versioning 0 值兜底；exe SIZE 127259648 / MD5 `8ED8A2C816AFAAB01DF0710B71FC852A`，0 error 真链 + INSTALL 0 error）。Build51 = Build50 + Phase 3A 单文件去重：`pt_trace_core.slangh` 四个光路的材质解包/BSDF 采样收口到 `pt_decode_hit_surface` + `pt_sample_surface_bsdf` 两个唯一入口，不新建 .slangh/不动体积/不动 DNA，HiZ update 仍在 PT early-return 之前；exe SIZE 127255552 / MD5 `8970CDC29A4EE08990DFE41DA22AD80B`，0 error 真链 + INSTALL 0 error）。Build50 = Build49 + Phase 1 性能与管理优化：HiZ update 保留在 PT early-return 之前（原生 AO 节点依赖）、gbuf_unpack 按需 snap_q（原生分辨率+静态像素跳过）、Bindless 硬件非一致采样（NonUniformResourceIndex + spvShaderNonUniformEXT，去 WaveReadLaneFirst 串行）、材质按 Material* 去重缓存、主表面与 PSR 虚像合并为单次 pt_eval_primary_direct、Hair/SSS/SHaRC 能量守恒修复）。exe SIZE 127123968 / MD5 `A2DD8919FDEC157AEC6F8BD2B73B627C`（0 error 真链，INSTALL 0 error）。**链接须先确认无 blender.exe 占用 exe（否则 LNK1104）、C 盘留约 8GB（否则 LNK1102「内存不足」实为磁盘临时空间不足）；回退后大量 .cc 变更触发全量重编时 `--parallel 2` 易 C1060/PDB 争抢，改 `--parallel 1` 补漏。**（Build49 = Build48 + SHaRC 独立 W/4×H/4 训练 compute pass（寄存器节点栈、无全局 scratch）+ SER 主内核剥离训练代码/spec_ilist[2]/哑光第二高光 + gbuf snap_q 单次化 + EEVEE_PT_FAST_SHADERS(-O1) + SHaRC 级联扩到 level 12）。**推荐增量编译**：`cmake --build <build> --config Release --target blender --parallel 2`（15.7GB 内存下 `--parallel 4` 触发 C1060；勿并发两个构建否则 MSB3491；只改 shader 时可删 `gpu_shader_create_info.obj`/`gpu_shader_dependency.obj`）。310.9.16 若报 `LNK2005: NGXProgressCallbackHelper::tls_OriginalCallback` 多重定义，删 `vk_dlss_rr.cc` 顶部 `#define NVSDK_NGX_HEADER_ONLY`（当前源码已无）。Build48 =（Build47 + DLSS 4.5 RR2/Preset F + SDK 310.9.16 + HDR-safe RCAS 5tap + 相机矩阵 SetVoidPointer/AutoExposure/MV.Scale + Halton Jitter + gbuf_unpack 亚像素对齐 + RayCone/材质 LOD + 无偏 NEE/SHaRC MIS + 合成器判空）。Build47 = Build46 + nrd_shutdown 闭环 + 0xFFu 单射线阴影 + SHaRC binding15 Scratch SSBO + Sobol 稀疏引入后关闭恢复 100% 全采样 + AUTO 50/67/75/100 清晰分档 + volume_fac 任意倍率零射线 WRS 体积 NEE + LightCluster 无条件展开/Tile-Global wrsMIS + DLSS-RR 亮度护栏/金属白斑与虚拟 MV 修复 + 调灯不沸腾。**DLSS SDK 升级**：需 310.9.16（含 Preset_F=6 RR2），`DLSS_ROOT_DIR` 探测顺序 310.9.16→310.9.1→310.5.3；若 `CMakeCache.txt` 已缓存旧路径会跳过探测，须手动更新 cache 或删 cache 重 configure。运行时 `nvngx_dlssd.dll` 用 SDK 的 `lib/Windows_x86_64/rel/` 版（310.9.16，48MB，NVIDIA 签名）。Build46 = Build45 + NRD 黄色描边修复 + 非太阳局部光并入 NRD REBLUR + 1-SPP UI 恢复 + SHaRC/SSS/MV/NaN 修复 + DLSS-RR shutdown。Build45 = Build44 + SER 混合后端/内联 RayQuery、7→1 路径合并、Hero Wavelength 连续色散、焦散 6 硬伤 + HDRI 热点联动、Reverse-Z 斜条纹/CPU Mipmap/空指针等崩溃与画质修复。**链接必须用 64 位工具链**：`cmake --build <build> --target blender --config Release -- /m:1 /p:PreferredToolArchitecture=x64` —— 32 位 MSBuild 的 Link task 是托管代码、上限约 2GB，会在 `CanonicalError.Parse` 处 `System.OutOfMemoryException`（与系统空闲内存无关）；若链接 OOM 留下残缺 ~2MB 的 blender.exe，MSBuild 会误判 up-to-date 跳过链接报假成功，须把该 exe **及** `source/creator/blender.dir/Release/blender.tlog/link.*.1.tlog` 一起移走或删除后才强制真正重链（**注意**：仅把 tlog 截断成 0 字节无效——MSBuild 会把空 tlog 当作「无需链接」，报 BUILD_EXIT=0 假成功但根本不生成 exe；必须让 tlog 文件从路径上消失）。Build47 实测多次 OOM 后，关掉占用 exe 的 Blender 进程并移走 exe+tlog，第一次重试即真链成功。Build44 = Build43 + PT 启动加速 + 1-SPP Realtime + 运行时可调参数 + 4 折叠面板 + Guide Debug View。Build43 为（Build42 + Phase 1~5：统一 Compute RayQuery / SER RayGen 核心、OpenPBR/Principled 全材质 + Bindless 原生 Mipmap 贴图、Volume 节点/PSR/DLSS-RR 引导、NEE-AT LightCluster + SHaRC 规范化、Compute 焦散 + 硬件光追体积）。Build42 为（Build41 + SHaRC 时域缓存、BLAS 原地 Refit + 毛发、LightBVH/NEE-AT、DLSS-RR、SER RayGen 管线 + G-Buffer 解包桥接）。Build42 新增构建开关：`-DWITH_EEVEE_PT_DLSS=ON -DDLSS_ROOT_DIR=<NGX SDK>`；SER 由 `WITH_EEVEE_PT_SER`（slangc 自动探测）控制。DLSS 需把 `nvngx_dlssd.dll` 放到 blender.exe 同目录。Build41 基础：画质修复（关闭曲面金属 PSR 交 `is_delta_mirror`、局部/面光直接光绕过 NRD 交 EEVEE Film 累积、Smith G2、面光 area_spread、L1 缓存移到 Alpha 测试后并收紧、Emission/Blackbody/MixRGB 节点解析、World Reroute/TexSky 兜底）。Build40 基线含：Build29 NRD RenderGraph + Build32/33/34 稳定性修复 + **Build35–40 玻璃/焦散全链路**：前向光子焦散 pass、PSR、L1 重投影、Post-NRD 确定性透明、`abs(viewZ)` 符号修复、真实直接光着色、节点树穿透解析、磨砂玻璃回 Pass 1、GGX 微扰、实心玻璃太阳影子轮廓、Sloan CIE 1931 连续光谱色散、确定性出射消噪）。新 shader `shaders/eevee_pathtracing_caustics.bsl.hh` 已注册进 `source/blender/draw/CMakeLists.txt`，首次应用补丁后须重新 configure 才会生成该 shader 的编译规则。`D:\build_windows_x64_vc17_Release\bin\Release\blender.exe`，MTIME `2026-12-02 19:43:15`，SIZE 128298496，MD5 `5ABDF409FD4BDA63D38C32D675240B7A`，EXITCODE=0 / 0 errors（Build44）。推荐编译策略：`/m:2` 快速推进 + `--parallel 1` 补漏（bf_draw 全量重编时 `/m:2` 易 C1060，单线程补漏零错误）。动画/相机修复与 3A 光追体积雾已回退，不在当前补丁中。新增 `vk_nrd_denoise_node.hh` 会触发 CMake 重新 configure（Generating done 约 231s）。增量构建前须确认无 Blender 进程占用 exe，并注意大小写重复的代理环境变量（`HTTP_PROXY`/`http_proxy`、`HTTPS_PROXY`/`https_proxy`）会导致 MSBuild `MSB6001: 已添加项`——PowerShell 的 `Remove-Item Env:` 因 machine/user 级注入清不掉，须用 Bash 的 `env -u Path -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY -u no_proxy -u NO_PROXY PATH="/c/Windows/System32:/c/Windows"` 包住 cmake.exe 启动干净环境——**`-u Path` 是关键**：WorkBuddy shell 同时注入 `Path` 与 `PATH`，MSBuild 的 `ProcessStartInfo` 会报 `MSB6001: 已添加项`/字典关键字 `Path` 冲突（Build43 实测）。cmake.exe 路径用 Windows 格式 `D:/...`（Git Bash 中中文路径 `/d/下载` 不可识别，须用 `D:/下载`）；用 `--parallel 1`（而非 `-- /m:1`，后者未生效仍并行）避免 C1060 编译器堆不足。

> **Phase 3.11（补丁 0006）**：修 `VkPipelineCache` 本地头部 padding 未清零导致的缓存永远 MISS（改为逐字段比对、显式 `memset` + 显式 magic），新增 `[PT_PROF] PipelineCache HIT/MISS`、`vkCreateComputePipelines`/`vkCreateRayTracingPipelinesKHR` JIT 耗时、`[EEVEE_PROF] static_shaders ... took ... ms`、`[PT_PROF] active_rt=...` 打点。仅改 3 个 `.cc`（`eevee_pathtracing.cc`、`eevee_shader.cc`、`vk_rt_pipeline.cc`），不含 shader/DNA 变更，增量编译即可。
>
> **Phase 3.12（补丁 0007）**：逐 Pass 真实 GPU 耗时探针，仅改 2 个 `.cc`。`eevee_pathtracing.cc` 在 `render()` 主作用域声明 `do_prof`（`sample_index%30==5` 自动每 30 帧测 1 帧，或 `EEVEE_PT_PROFILE=1` 常开），五处 `GPU_finish()` 打点打印 `[PT_PROF] GPU_ms: unpack/sharc_neeat/rt/denoise/comp | pt_total`；`eevee_view.cc` 在 `ShadingView::render()` 测 prep/deferred/pt/film，仅 `EEVEE_PT_PROFILE=1` 打印 `[PT_PROF] VIEW_ms`，并补 `<cstdio>/<cstdlib>/BLI_time.hh/GPU_state.hh` 依赖。增量编译即可。

> **Phase 3.13（补丁 0008）**：材质系统加固补丁 A~I（跨 11 文件、+467/−282 行）——16 寄存器 VM、Generated 真实包围盒、coat_n/bsdf_scale 全链路 + MIS 修复、DLSS-RR `roughness>=0.35` 单路径无偏二选一、gbuf/阴影单次 `0xFFu` 射线、binding37 `mat_tex_meta_buf` 去 `GetDimensions`、Alpha 阴影黑影修复、Motion ping-pong 零拷贝、sRGB LUT、19 种 Mix、Noise Fac 单通道、体积 `[noinline]`/`[loop]`、切分辨率不清空 SHaRC；`EEVEE_PT_FAST_SHADERS` 默认改 OFF 走 `-O2`（spv `compute_fast` 3.69M→1.70M、`ser_fast` 4.98M→2.67M，exe 145M→136M；注意 2024.1.34 的 slangc 会忽略 `[noinline]`，spv 仍 `OpFunction=1` 全内联，根治需升级 slangc 或源码级调用点剥离）；探针改为按真实时间每 20 秒自动打 1 行（`EEVEE_PT_PROFILE=1` 仍每帧）。首次用新 spv 启动须删 `Cache/vk-pipeline-cache/*.bin` 让驱动重编，否则 hash 对不上必 MISS。全量重编已验证通过（exe MD5 `6f6dba124ac804132fd030b482a54431`）。

> **Phase 4 / 第二管线（补丁 0009）**：非SER（Compute RayQuery）后端拆成 primary / bounce / resolve 三段多 Pass 管线。新增 `pt_primary.slang`（`PT_PRIMARY_PASS`）、`pt_bounce.slang`（`PT_BOUNCE_PASS`）、`pt_resolve.slang`（`PT_RESOLVE_PASS`）三个 compute shader，各按 VM/体积开关编译出 `pt_primary_fast/vm/vol`、`pt_bounce_fast/vm/vol`、`pt_resolve` 共 7 个 spv；`pt_trace_core.slangh` 新增 `PtPrimaryKeep` / `PtRayJob` / `PtBounceOut` 结构和 binding 44~48 的 job / keep / out / counter buffer，并加 `PT_ENABLE_VOLUME` 宏把体积路径包进条件编译；`want_ser` 判定扩展为可按 new pipeline 选路；`rna_scene.cc` 新增 3 个调试显示项（DEBUG_CLAY_NO_SKY / DEBUG_NO_SKY / DEBUG_CLAY_MAT）。跨 15 文件（12 改 + 3 新增）。基于补丁 0008（Phase 3.13）的增量，须先 apply 0001~0008 再 apply 本层。
>
> **ReSTIR PT-E / Stage C2（补丁 0010）**：以 4-Pass 结构引入 Reservoir 重分布路径追踪增强，取代旧 BSL 屏幕空间 ReSTIR GI（仅留 1 槽占位省显存）。新增 `pt_prepare_indirect.slang` + `pt_rpte_common.slangh` + `pt_rpte_passes.slangh` 与 4 个 compute pass：`pt_rpte_dupmap`（重复图去重）、`pt_rpte_temporal`（时域重投影）、`pt_rpte_spatial`（空间复用）、`pt_rpte_resolve`（Paired MIS + Vector Shading），编译出 `pt_prepare_indirect` 与 4 个 `pt_rpte_*` spv。`pt_trace_core.slangh` 新增 `PtRpteShiftOut` 与 `pt_rpte_eval_shift()`（含 Jacobian / MIS 校验），`PT_RPTE_DUPMAP/TEMPORAL/SPATIAL/RESOLVE_PASS` 宏切分 4 段；`eevee_pathtracing.cc` 新增 5 条 pipeline 和 res[2]/shift/temporal/dup_map/dual_mv/pairing buffer（尺寸变化即清零重分配、pairing 表只上传一次），render 按 dup→temporal→spatial→resolve 顺序 dispatch。跨 24 文件（17 改 + 7 新增，+2344/−303）。基于补丁 0009 的增量，须先 apply 0001~0009 再 apply 本层。新增 5 个 spv，首次启动须删 `Cache/vk-pipeline-cache/*.bin` 让驱动重编。

> **对标 NRD-Sample 提速（补丁 0012）**：在 0011 之上做 4 文件增量（+54/−37）。`eevee_pathtracing_gbuf_unpack.bsl.hh` 几何吸附点 `uv_src→uv_trace`（消除 50% 下采样 +0.25px 偏心抖动）；`eevee_view.cc` Halton 周期 `64u→16u`；`eevee_pathtracing.cc` 新增 `EEVEE_PT_DLSS_JITTER_MODE` 环境变量（1=`(-x,+y)` 默认 / 2=`(-x,-y)` NRD-Sample 官方 / 3=`(+x,-y)` / 4=`(+x,+y)`）与 `EEVEE_PT_BOUNCE_FAST` 开关（强制 bounce 走 FAST 内核测性能上限）；`pt_trace_core.slangh` 单瓣二选一阈值 `0.35→0.15`（pt_trace_pixel + pt_primary_pixel 两处）、`use_fast_bounce` 条件放开 `!path_is_delta`、`pt_bounce_job` 的 RR 改 `b>=1` + 线性概率 `clamp(luma*1.5,0.05,0.95)`、SHaRC 查询换官方公式版（`lobe_tan=a/(1+a)` + `footprint_norm` 随机概率切入 + `j_amp=(1-footprint_norm)*1.5*q_vsz` 3D 抖动 + `req_samp=16`，删掉零抖动回退与 `q_lvl+2` 大方块回退）。`pt_trace_pixel`（SER 后端）那份 RR 与 SHaRC 未同步（变量名与文档骨架对不上，Compute 路径已全覆盖）。基于补丁 0011 的增量，须先 apply 0001~0011 再 apply 本层。编译通过：exe SIZE 141241344 / MD5 `6bf666f66689aceeec1a70e721663a16`。
>
> **性能与画质修复（补丁 0011）**：在 0010 之上做 6 文件增量（+314/−80）。`CMakeLists.txt` 给三处 `pt_bounce_*.spv` 加 `-DPT_ENABLE_BUMP=0` 把 Bump 从 bounce 内核编没；`pt_trace_core.slangh` 加 `PT_ENABLE_BUMP` 宏 + `PT_BUMP_PASS0`，3-pass Bump 只在主表面执行，新增 `PT_MAT_FLAG_BOUNCE_FAST_OK` 让次级弹射走 `pt_decode_fast_guide_surface`，`pt_primary_pixel` 单层不透明主表面直接复用 EEVEE G-Buffer（跳过 VM/Bump），`pt_eval_direct` 的 Hit 0 多盏局部解析灯改 1-sample WRS（阴影射线 10→1），`pt_bounce_job` 的 SHaRC 改 3D 跨体素抖动 + 删零抖动/大体素回退 + `req_samp=20` + `b>=2` 才进；`eevee_pathtracing.cc` 补 MixShader 属性回写、`find_fast_socket_image` Mix 穿透、VM 分支保留贴图代理 + 标注 `BOUNCE_FAST_OK`、DLSS jitter 默认符号改 -1；`eevee_pathtracing_gbuf_unpack.bsl.hh` 的 MV 改为始终用 instance `prev_object_to_world` 解析重投影（消转动黑影）；`pt_rpte_passes.slangh` 的 temporal/resolve/spatial 去掉 `desc_misc.z<0` 判定、零贡献样本保留 M=1/W=0。基于补丁 0010 的增量，须先 apply 0001~0010 再 apply 本层。编译通过：exe SIZE 141240832 / MD5 `1c66969398ab0cabbd60c19082cd2d0b`。注意 `pt_trace_pixel`（SER 后端）那份 SHaRC 块未同步改动，Compute 路径已全覆盖。

## 1. 获取 Blender 源码

补丁基于 Blender 5.3 release 基线提交 `7463664d`。

```bash
git clone https://projects.blender.org/blender/blender.git
cd blender
git checkout 7463664d
```

如果网络无法访问 projects.blender.org，也可以使用 GitHub 上的 Blender 镜像，但必须确保检出的是同一基线提交。

## 2. 应用补丁

```bash
git apply --3way /path/to/blender-eevee-pathtracing/patches/0001-gpu-vulkan-ghost-base.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0002-dna-rna-versioning-ui-data.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0003-eevee-pathtracing-core.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0004-ocio-colormanagement.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0005-eevee-pt-phase3.1-to-3.10.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0006-eevee-pt-phase3.11.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0007-eevee-pt-phase3.12.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0008-eevee-pt-phase3.13.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0009-eevee-pt-compute-multipass.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0010-eevee-pt-restir-pte.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0011-eevee-pt-perf-bugfix.patch
git apply --3way /path/to/blender-eevee-pathtracing/patches/0012-eevee-pt-sharc-jitter-perf.patch
```

补丁包含新增的 EEVEE 路径追踪模块、shader、Vulkan/NRD 集成、DNA/RNA 和 UI 修改。

## 3. 准备 NRD / NRI

需要 NRD-Sample 4.17.1：

- `External/NRD/Include`
- `External/NRD/Integration`
- `External/NRIFramework/External/NRI/Include`
- `_Bin/Release/NRD.lib`
- `_Bin/Release/NRI.lib`

将 NRD-Sample 根目录传给 CMake：

```powershell
cmake -S . -B ..\build_windows_x64_vc17_Release `
  -G "Visual Studio 17 2022" -A x64 `
  -DWITH_VULKAN_BACKEND=ON `
  -DNRD_SAMPLE_ROOT="D:/path/to/NRD-Sample-4.17.1"
```

如果 CMake 报 `NRD_SAMPLE_ROOT is not set`，说明路径没有传进去。

> 版本兼容：文档与 README 以 4.17.1 为准；当前实际构建用的是 `D:/下载/nrd418/root`（NRD 4.18）+ NRI，4.17.1 与 4.18 的 API 互相兼容。NRD-Sample 4.17.1（旧固定版）与 `NRD-Sample-main`（面向 4.18 API）都在本地，后者更适合逐帧 dispatch 对照。

## 4. 构建

```powershell
cmake --build ..\build_windows_x64_vc17_Release `
  --target blender --config Release --parallel 1
```

Windows 上建议先用 `--parallel 1`。并行编译在内存较小的机器上容易 OOM。

## 5. 运行依赖

把以下 DLL 放到 `blender.exe` 同目录：

- `NRD.dll`
- `NRI.dll`
- `libxess.dll`（NRI 的运行时依赖）

如果系统找不到 Vulkan ICD，可显式指定 NVIDIA 的 ICD：

```powershell
$env:VK_ICD_FILENAMES = "C:\Windows\System32\DriverStore\FileRepository\<nvidia-icd>\nv-vk64.json"
```

## 6. 启动

```powershell
.\blender.exe --gpu-backend vulkan
```

启动后：

1. Render Properties 中选择 `EEVEE`（内部 ID 为 `BLENDER_EEVEE`）。
2. 打开 Raytracing。
3. 在 Raytracing 面板选择 `Path Tracing`。
4. 视口切到 Rendered，或按 F12。

## 7. 调试环境变量

| 变量 | 作用 |
| --- | --- |
| `EEVEE_PT_NO_TAA=1` | 关闭最终 TAA history |
| `EEVEE_PT_NO_NRD=1` | 跳过 NRD 降噪 |
| `EEVEE_PT_NO_NRD_HISTORY=1` | 每帧重置 NRD history |
| `EEVEE_PT_DEBUG_RESET=1` | 打印采样/history 重置日志 |
| `EEVEE_PT_DEBUG_VIEW=<n>` | 输出 debug 通道 |
| `EEVEE_PT_DEBUG_MOTION=1` | 在 TAA 阶段输出 motion 可视化 |
| `EEVEE_PT_DEBUG_FLAGS=8` | 把 motion 强制清零，用于隔离重投影问题 |
| `EEVEE_PT_NRD_VALIDATE=1` | NRD validation 覆盖层（等价勾选面板里的 `NRD Validation`） |

NRD validation 覆盖层的开关在 Raytracing 面板的 `Channels → NRD Validation`（场景属性 `pathtracing_use_validation`），默认关闭；上面的环境变量是给自动化测试用的 override，两者任一为真即开启。它显示的是 NRD 的**历史健康度染色**（见 NRD `OUT_VALIDATION`），不是图像内容通道，可叠加在任意 Debug View 之上。

Debug View（`pathtracing_debug_view` / `EEVEE_PT_DEBUG_VIEW`）现在是**单帧直通**的：TAA 阶段不再对 debug 通道做时间累积，Raw / Hit Distance 等视图显示的就是当帧原始信号；切回 `Composite` 时 TAA 历史会干净重启。

`EEVEE_PT_DEBUG_VIEW` 主要取值：

- `1`：NRD denoised diffuse
- `2`：NRD denoised specular
- `3`：raw diffuse
- `4`：raw specular
- `5`：diffuse hit distance
- `6`：specular hit distance
- `7`：denoised diffuse + specular
- `8`：direct only
- `0`：正常合成

## 8. 测试场景

`scenes/pt_test_scene.blend` 是一个最小场景，包含一个平面、一个红色球体、一个太阳光和一个相机。测试脚本默认使用该场景。
