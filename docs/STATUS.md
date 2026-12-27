# Geo27t · 流送实验源码 · 2026-12-28

- [详细变更、启用条件、风险与复测矩阵](CHANGELOG_GEO27T.md) · [全量补丁](../patches/0001-eevee-pathtracing.patch) · [离线检查](../tools/pt_stream_checks.py)。
- Blender 基线 `7463664df92c765ca38722bad0e1636a70979b5a`，137 个文件。补丁 SHA-256 `1a2fb8c02f9589c8c98037d6066a0157c8e11e6f35edfaa969ce7ce17205b88f`。
- 在独立 Git 索引上执行 `apply --cached --check`、`apply --cached`、`write-tree`，得到 Blender 源码树 `7152a3a93a09d34f195eda0b2718a447b73da910`，与快照相同。已检查反向应用，`intern/cycles` 无差异。
- **仅部分着色器编译和离线检查完成**。没有本版可执行程序、全屏显存实测、前后帧率结论或生产场景通过记录。不能将下方历史测量归给 Geo27t。

---

# 历史版本 Geo27n · 增量构建检查点 · 2026-12-28

- [更新日志及测试条件](CHANGELOG_GEO27N.md)。[Geo27n 全量补丁](https://github.com/zsb1346/blender-eevee-pathtracing/blob/0073cc61fc7b0bce06e487a2dc1954480339cfd0/patches/0001-eevee-pathtracing.patch) 基于 `7463664df92c765ca38722bad0e1636a70979b5a`，涉及 135 个文件。
- SHA-256 `262d21b7057267bf8a30ae94639e8728da954cd6a80f27056548e5c5e14b79f2`。独立索引应用后 Blender 源码树 `07b90281381b1e372c3c7b086b1a303884a75099`。
- Windows x64 Release 增量构建成功；合成后台验证不代表实际 GUI、正式动画或大场景通过。

---

# 历史版本 Geo25g · 2026-12-26

- [相对 1b7038a 的完整变更说明、回退和测试边界](CHANGELOG_GEO25G.md)。[当时的全量补丁](https://github.com/zsb1346/blender-eevee-pathtracing/blob/c9957c5/patches/0001-eevee-pathtracing.patch) 含 134 个文件，基线 `7463664df92c765ca38722bad0e1636a70979b5a`。
- SHA-256 `6edfec994feda1126345b32e55c06e76caba7fff64f451ad6ebd918d15a30a41`。独立索引复验得到源码树 `3040a653731079e0c6b87715a41046ac37be2da9`。
- 小场景属性与材质同步专项通过。**P0：教室转镜新露出区域变黑、PT-E 与 DLSS-RR 等选项联用仍未验收。** 旧版多灯波动与玻璃后降噪问题也未关闭。

---

# 历史测试版 · 2026-12-25（以下不是当前版本指标）

**未通过时域稳定性验收。** 反射质感获得正向反馈，但用户报告转动视图时部分材质沸腾，3D ReGIR Onion 使一些材质闪烁加重，透过玻璃观察灯光也会沸腾。以下是合成场景测量，不是用户原场景的复现或完整视口测试。

## 源码与构建

- [历史全量补丁](https://github.com/zsb1346/blender-eevee-pathtracing/blob/1b7038a/patches/0001-eevee-pathtracing.patch)，105 个文件，含 OCIO 和 11 个此前未跟踪的 shader 文件。相对仓库 `e27ccb2` 中的旧补丁，应用后的源码有 10 个文件变化。
- Blender 基线：`7463664df92c765ca38722bad0e1636a70979b5a`。补丁 SHA-256：`98e99d8d9a651996450b587c84ce940c5f1ac0d1a7e4a48021a47f725b85152a`。
- 从基线在独立 Git 索引执行 `git apply --check --cached`、`git apply --cached`，`git write-tree` 为 `c74b5d213fecd00da1aa6ae1d218d655331cec60`，等于打包时的 Blender 源码树。源工作区 HEAD `eb0a4bbe` 本身不含全部未提交更改。
- Windows x64 Release，VS 2022，Slang 2024.1.34，NRD 4.18.0，DLSS SDK 310.9.16。重编 `bf_draw`、15 个 PT shader 并链接，最终链接不生成调试符号。CMake 源根与使用的目录链接指向同一棵树。独立全量构建曾因 `bNodeSocket::owner_node()` 的 inline 定义缺失而链接失败，补入 `BKE_node_runtime.hh` 后增量链接通过；未重跑完整干净安装。
- 被测 `blender.exe`：139,592,704 字节，SHA-256 `949FF8AC5D8F87B8DD9DC68FFA44011B7ED81BD49D9579EBBC41C1058C5B51D7`。RTX 4070 Laptop，驱动 621.47。单次冷缓存管线创建耗时约 Primary VM 25.49 s、Bounce VM 3.43 s、SHaRC Train 3.49 s，不是视口帧率。

## 已观察到的改善

- `pt_alpha_motion.py`：67% 追踪、无降噪、SHaRC 开启，8 帧输出、透明度响应和棋盘对比度检查通过。未覆盖深层叠加透明或全部运动矢量情况。
- `pt_glass_sweep.py`：100% 追踪、无降噪、玻璃 IOR 1.45，粗糙度 0.349 → 0.351 的中心区域绿色均值绝对差由 **0.59877 降至 0.00163**。Noise 驱动的 18 档扫描本版为 0.00377。比较基准为本轮玻璃改动前、已含 Generated 坐标修正的版本。
- 同条件下，8 盏静态彩色点光源、选择 REGIR，玻璃后方的 `static_mad` 由 0.17077 降至 0.00670。该用例可走显式逐灯求和，不代表多灯 ReGIR 或运动质量通过。见[对比图](../gallery/glass-comparison.png)。

## P0：20 灯下的画面波动

[复测命令](../BUILDING.md#运动与灯光对照)。384×216，100% 追踪，Fast AI 序列 1 SPP，SHaRC 和 ReSTIR GI 关闭，20 盏彩色点光源。玻璃 IOR 1.45、粗糙度 0.04。半金属接收面 Metallic 0.65、粗糙度 0.32。表中为 PNG 经 Blender 读取的中心 38×126 像素绿色通道平均绝对差，非百分比、非 HDR 辐照度误差。除静态组外均比较两轮相同机位，数值包含蒙特卡洛噪声、采样抖动和历史差异。

| 场景 | 降噪设置 | NEE-AT 关闭 | Global LightBVH | 3D ReGIR Onion |
|---|---|---:|---:|---:|
| 玻璃后漫反射，静止 | NONE | 0.06165 | 0.14388 | 0.14609 |
| 玻璃后漫反射，转镜 | NONE | 0.06183 | 0.14459 | 0.14507 |
| 直接看漫反射，转镜 | NONE | 0.05889 | 0.14694 | 0.14875 |
| 直接看半金属，转镜 | NONE | 0.05346 | 0.18939 | 0.19517 |
| 玻璃后半金属，转镜 | NONE | 0.10361 | 0.17387 | 0.17817 |
| 玻璃后漫反射，转镜 | NRD_SH | 0.06183 | 0.14459 | 0.14507 |
| 直接看半金属，转镜 | NRD_SH | 0.01284 | 0.01243 | 0.01503 |
| 玻璃后漫反射，转镜 | DLSS_RR | 0.00073 | 0.00084 | 0.00171 |
| 直接看半金属，转镜 | DLSS_RR | 0.00466 | 0.00556 | 0.00668 |

**如何解读：**

1. 两个多灯采样模式都可能放大波动，不能只归因于 Onion 或相机重投影。关闭 NEE-AT 仍保留解析直接光。平均亮度也发生变化，需与高采样线性参考对照，不能用更暗、更模糊或冻结噪声换取低帧差。
2. 在玻璃后漫反射转镜测试中，三个模式下选择 NRD_SH 与 NONE 的 19 帧 RGB 分别完全相同。`pt_trace_core.slangh` 对非 DLSS、未被 PSR 替代且透射权重 > 0.5、粗糙度 < 0.15 的路径设有 `bypass_nrd_spec`。应检查透明信号去向，不能推断 NRD 在全部场景失效，也不能直接套用前景表面的运动向量。
3. 下一步核查 `pt_eval_direct()` 两模式共用的候选目标、实际 LightBVH 遍历概率、ReGIR 槽权重、候选失败回退和权重上限。进一步覆盖面光、发光网格、嵌套玻璃和交互视口。当前数据未定位唯一根因。

## 其他未完全验证项

复杂节点与 Cycles 的一致性、EEVEE Material Lighting / Shader to RGB、ReSTIR PT-E、Shadow Catcher 多通道输出与取消渲染、粒子照明、复杂场景帧时和显存均未完成验收。体积与毛发单独规划。见 [路线图](ROADMAP.md) 和 [检查表](FIX_CHECKLIST.md)。
