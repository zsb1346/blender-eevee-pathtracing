# 构建与复测（Windows x64）

> Geo27t 是待完整编译的源码候选，下面是复现步骤，不是构建通过声明。[更新日志](docs/CHANGELOG_GEO27T.md) 说明了启用条件和验收方法；需已增量构建的历史源码时请取 [Geo27n](https://github.com/zsb1346/blender-eevee-pathtracing/commit/0073cc61fc7b0bce06e487a2dc1954480339cfd0)。

## 1. 从干净的 Blender 基线应用

本仓库只有一份全量源码补丁，包含 OCIO、UI、新增 Slang 和 BSL 文件。不要叠加旧版补丁。如果原有 Blender 工作区已经修改，请另用干净的 clone 或 worktree。以下 PowerShell 示例从本补丁仓库根目录执行：

```powershell
$pt = (Get-Location).Path
$patch = Join-Path $pt 'patches/0001-eevee-pathtracing.patch'
$base = '7463664df92c765ca38722bad0e1636a70979b5a'
$src = 'D:/dev/blender'
$build = 'D:/dev/blender-pt-build'
git clone https://projects.blender.org/blender/blender.git $src
git -C $src switch --detach $base
if ($LASTEXITCODE -ne 0 -or (git -C $src status --porcelain)) { throw 'Use a clean base checkout' }
Get-FileHash -Algorithm SHA256 $patch
git -C $src apply --check $patch
if ($LASTEXITCODE -ne 0) { throw 'Patch check failed' }
git -C $src apply $patch
if ($LASTEXITCODE -ne 0) { throw 'Patch application failed' }
python -B "$pt/tools/pt_stream_checks.py" --source $src
if ($LASTEXITCODE -ne 0) { throw 'Geo27t offline check failed' }
```

补丁 SHA-256 与应用后的 Git tree 见 [STATUS](docs/STATUS.md)。准备与基线匹配的 [Blender Windows 构建依赖](https://developer.blender.org/docs/handbook/building_blender/windows/)，不要将已打补丁的源码自动更新到最新主线。

## 2. 配置和构建

实测工具链：Visual Studio 2022 x64、Vulkan、Slang 2024.1.34、NRD 4.18 + NRI、可选 DLSS SDK 310.9.16。自行准备 SDK，并将下列路径改成实际位置。`NRD_SAMPLE_ROOT` 要包含 `External/NRD/{Include,Integration}`、`External/NRIFramework/External/NRI/Include`、`_Bin/Release/{NRD,NRI}.lib`。不用 DLSS 时将 `WITH_EEVEE_PT_DLSS` 设为 `OFF`。

```powershell
cmake -S $src -B $build -G 'Visual Studio 17 2022' -A x64 `
  -DWITH_VULKAN_BACKEND=ON -DWITH_MESHOPTIMIZER=ON -DEEVEE_PT_FAST_SHADERS=OFF `
  -DSLANGC_EXECUTABLE='D:/sdk/slang/bin/slangc.exe' `
  -DNRD_SAMPLE_ROOT='D:/sdk/nrd418/root' `
  -DWITH_EEVEE_PT_DLSS=ON -DDLSS_ROOT_DIR='D:/sdk/DLSS-310.9.16'
if ($LASTEXITCODE -ne 0) { throw 'Configure failed' }
cmake --build $build --config Release --target INSTALL --parallel 1 -- /p:PreferredToolArchitecture=x64 /p:CL_MPCount=1
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
$exe = Join-Path $build 'bin/Release/blender.exe'
```

确认 `SLANGC_EXECUTABLE` 未落到 `NOTFOUND`，构建日志应包含 PT 的 15 个 SPIR-V 变体（首次构建）。如果自定义了安装目录，调整 `$exe`。检查 Blender 资源、启动脚本、`NRD.dll`、`NRI.dll` 及其运行时依赖（如 `libxess.dll`）；启用 RR 时还需匹配的 `nvngx_dlssd.dll`。SDK、DLL 和编译产物不入库。

务必同时更新 `properties_render.py`、`space_view3d.py`、BSL 元数据和 Slang 产物。几何簇实验依赖 `WITH_MESHOPTIMIZER=ON`。不要混用旧 UI、旧管线缓存和新 EXE。日志中的 `wave_rows` 与 `studio_transmittance` 可在生成的 BSL `.info` 中核查。

历史成功记录是 **Release 增量编译并重新链接**，最终链接未生成调试符号；不是以上全新 `INSTALL` 流程通过的声明。若出现 C1060、C1033 或 LNK1318，请检查可用提交内存、临时目录空间、并发编译数和 PDB。不要把旧 exe 当作本次构建结果。

## 3. 运行与基础回归

在支持 Vulkan RayQuery 的 GPU 上运行。`--factory-startup` 用于隔离用户配置，下面的脚本会创建测试场景，不要额外传入工作中的 `.blend`。

```powershell
& $exe --gpu-backend vulkan
$out = Join-Path $pt ('test_results/' + (Get-Date -Format yyyyMMdd-HHmmss))
$bg = @('-b', '--factory-startup', '--gpu-backend', 'vulkan', '--python-exit-code', '1')
$glass = Join-Path $pt 'tools/pt_glass_sweep.py'
& $exe @bg --python "$pt/tools/pt_alpha_motion.py" -- --out "$out/alpha" --scale 67 --denoiser NONE
& $exe @bg --python $glass -- --out "$out/glass" --sweep
& $exe @bg --python $glass -- --out "$out/noise" --sweep --noise
& $exe @bg --python $glass -- --out "$out/static8" --lights 8 --sampling REGIR
```

## 运动与灯光对照

先运行上面的 PowerShell 变量定义。对同一镜头逐项切换，使用全新的输出目录。`OFF` 表示关闭 NEE-AT，**不是关闭所有直接光**。

```powershell
foreach ($mode in 'OFF','LIGHT_BVH','REGIR') {
  foreach ($variant in 'static','glass','open','metal','metal-glass') {
    $opts = @('--lights','20','--sampling',$mode)
    if ($variant -ne 'static') { $opts += '--orbit' }
    if ($variant -in 'open','metal') { $opts += '--no-glass' }
    if ($variant -in 'metal','metal-glass') { $opts += '--glossy' }
    & $exe @bg --python $glass -- --out "$out/$variant-$mode" @opts
    if ($LASTEXITCODE -ne 0) { throw "Render failed: $variant $mode" }
  }
}
```

`--orbit` 在 3 帧引入后两次运行同一段 8 帧相机运动。`metrics.json` 的 `repeat_mad` 逐像素比较第 4–11 帧与第 12–19 帧的对应机位，避免把正常高光位移算成闪烁。静态组报告 `static_mad`。`PT_LIGHT_MEASURED` 仅表示完成测量，不表示时域质量合格。无降噪的 1 SPP 结果包含蒙特卡洛噪声；请另测 `--denoiser NRD_SH`、`--denoiser DLSS_RR`、实际交互视口和参考积累图。
