# Blender 5.3 EEVEE Path Tracing

> **Geo27t · 2026-12-28 · 实验源码，尚未完成整机编译和全屏验收**。新增分条光追、按需纹理 Mip 换入换出、两级几何簇细化；调整 SHaRC、内置 HDRI 背景和渲染面板。没有证据表明《江南老家》全屏切换故障已解决。
>
> [Geo27t 详细更新日志与测试矩阵](docs/CHANGELOG_GEO27T.md) · [Geo27n 回退提交](https://github.com/zsb1346/blender-eevee-pathtracing/commit/0073cc61fc7b0bce06e487a2dc1954480339cfd0) · [Geo27n 及前序 RR / NRD 实测](docs/CHANGELOG_GEO27N.md)

## Geo27t 入口

渲染属性 → EEVEE → 光线追踪 → Path Tracing。原独立面板已收回原生子面板。在 **Geometry** 里请求「主射线预览」及「纹理流送」「几何簇流送」，默认均关闭。实际是否生效以 Debug 内的 PT 统计和提交日志为准；`Raster` 回退不使用这两项流送。分条光追独立生效，不需要打开实验预览。

这是 Blender 5.3 EEVEE 的 Vulkan 硬件路径追踪**源码补丁**，面向交互视口和动画输出。仓库不包含 Blender 可执行程序、完整 Blender 源码或第三方 SDK。

**历史版本 Geo25g · 2026-12-26**：[与上次发布的详细差异、测量和回退方法](docs/CHANGELOG_GEO25G.md)。新增几何属性读取、材质增量上传和场景资源优化。**ReSTIR PT-E 转镜新露出区域变黑、DLSS-RR 联用稳定性待查**，不是生产稳定版。

上一版反馈：反射质感得到正向反馈，但**转动视角时部分材质沸腾、3D ReGIR Onion 加重闪烁、隔着玻璃看灯光不稳定**仍是阻止发布的问题。静态画质改善不代表时域稳定。请勿将此版视为生产稳定版。

## 应用补丁

只需 [一份全量补丁](patches/0001-eevee-pathtracing.patch)，包含 OCIO 配置和 LUT。基线为 Blender `7463664df92c765ca38722bad0e1636a70979b5a`。**不要在旧 PT 补丁上叠加**。在干净基线中运行以下命令（假设两个仓库是同级目录）：

```sh
git apply --check ../blender-eevee-pathtracing/patches/0001-eevee-pathtracing.patch
git apply ../blender-eevee-pathtracing/patches/0001-eevee-pathtracing.patch
```

[构建与测试步骤](BUILDING.md) · [校验值、实测数据与限制](docs/STATUS.md) · [历史变更日志 DOCX](docs/EEVEE_PT_CHANGELOG.docx)

启动时指定 `--gpu-backend vulkan`，在渲染属性选择 **EEVEE → Raytracing → Path Tracing**，切换到渲染预览或按 F12。首次创建 GPU 管线可能耗时数十秒。支持无降噪、NRD 和可选 DLSS-RR。颜色管理、采样、灯光和降噪选项应保持一致再对比画面。

## Geo25g 更新（历史）

- 命名几何属性、指定 UV、顶点色与简单透明投影；共享材质按网格绑定实际数据。
- 相同程序全量/增量对照中，12 次移动同步没有重传材质表。19 次同步合计逻辑提交量减少 83.14%；**不是 FPS 或 ReSTIR 加速比**。
- 引入几何与实例分段传输、可选视口主射线和资源实验，调整 DLSS-RR 失败回退。安装后不等于所有实验均已开启。

## 2026-12-25 更新（历史对照）

- **粗糙玻璃**：取消粗糙度超过 0.35 就切换为漫透射的逻辑，区分玻璃与显式 Translucent 闭包。玻璃后小规模解析灯在特定透射路径下逐灯求和。
- **材质与透明**：Generated 坐标使用 Blender 纹理空间；扩展 Noise / Wave 参数和链接输入。调整 Alpha 覆盖率、透明染色、次级命中与运动矢量。尚未验证所有节点与 Cycles 一致。
- **追踪后端**：维护 Compute RayQuery，优先 Primary → Prepare Indirect → Bounce → Resolve；按需回退到单体 Compute。保留旧场景的 SER 枚举兼容，不再提供 SER 切换。
- **历史与资源**：调整动画会话释放、ReSTIR PT-E 复用及缓冲重置；耗时同步采样改为 `EEVEE_PT_PROFILE=1` 显式启用。

![上排为修改前，下排为测试版。左、中列为粗糙度 0.349 和 0.351，右列为玻璃后 8 盏彩色点光源。](gallery/glass-comparison.png)

上图为 384×216、100% 追踪、1 SPP、无降噪的专项测试。右列的 8 灯场景可走逐灯求和，**不能证明 Onion 多灯采样稳定**。复测时请同时使用 20 灯、重复转镜和去掉玻璃的对照组，见 [测试命令](BUILDING.md#运动与灯光对照)。

## 范围与文档

- [架构与约束](docs/ARCHITECTURE.md) · [序列渲染面板](docs/SEQUENCE_RENDER_SYSTEM_PANEL.md) · [回归清单](docs/FIX_CHECKLIST.md)
- [开发路线与验收矩阵](docs/ROADMAP.md) · [参考资料](docs/REFERENCE_NOTES.md) · [Ultra+ 差距分析](docs/ULTRA_PLUS_GAP_ANALYSIS.md)
- `tools/` 包含场景生成和回归脚本；`scenes/`、`baseline/` 是已有测试材料，不是本次测试版的全场景验收结果。
- SHaRC、ReGIR、ReSTIR PT-E、Shadow Catcher / Holdout、NPR 和多通道输出需要独立验证。粒子发光、毛发与体积不在本次表面材质验收范围内。

## 许可

Blender 派生代码遵循 GPL-2.0-or-later，见 [LICENSE](LICENSE)。NRD、NRI、DLSS 等第三方组件使用各自的许可。
