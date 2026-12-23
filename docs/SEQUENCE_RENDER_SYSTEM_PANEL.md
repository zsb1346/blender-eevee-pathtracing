# Sequence Render System 面板参数（截图 1）

## Sequence Render System 勾选框（pathtracing_seq_enable）

开启后，F12 / Ctrl+F12 正式渲染会脱离默认的 Render Samples（默认 64 采样），改走专门为路径追踪序列优化的多采样、切镜检测与缓存管线。

## Render Mode（pathtracing_seq_mode）

Fast AI Sequence (Post-Denoise)（当前所选）：先降噪（DLSS-RR / NRD）与超分，再进 Film 累积。优点是 1~4 采样就能出非常干净平滑的动画序列，速度极快；适合日常动画出图。

Unbiased Final (Pre-Denoise)：无偏精渲模式。强制 100% 原生分辨率追踪、禁用 SHaRC（避免任何体素偏差）、关闭 AI 降噪时域重投影，纯靠 Samples / Frame 在 Film 中做蒙特卡洛平均。适合最终离线母版、对极细小高光/毛发/折射零失真要求极高的场景（需要较高 Samples / Frame，例如 32~128）。

## Samples / Frame（pathtracing_seq_samples，当前设为 1）

每一帧输出要跑多少个路径追踪子采样：

设为 1：纯靠 DLSS-RR / NRD 跨帧时域累积收敛。速度最快（0.08s/帧），对连续平滑动画很好；但如果遇到极快运动、大量玻璃焦散或高频细线，1 spp 下 AI 降噪可能会有轻微“油画感”或边缘微抖。

设为 2 ~ 4：在 Fast AI 模式下把 2~4 次不同 Halton 亚像素抖动的降噪结果再进 Film 均值混合，能显著稳住亚像素细线和暗部闪烁，耗时大约线性增加到 0.15~0.3s/帧。

## Discard Cold Samples（pathtracing_seq_discard_first，当前设为 0）

在 Fast AI 且 Samples / Frame > 1 时，丢弃每帧最前面 N 个采样不进 Film。因为下面已经有 Cut / Start Warm-up 负责预热了，保持 0 是最合理的（如果设成 1 而 Samples / Frame = 1 反而没意义）。

## Cut / Start Warm-up（pathtracing_seq_warmup，当前设为 5）

仅在动画第 1 帧，或触发下面的硬切镜（Cut）时生效。在正式写入最终图像前，引擎会先在后台静默空跑 5 帧（做光追 + 喂 DLSS-RR/NRD + 填充 SHaRC），让历史缓冲收敛后再记录第 1 帧，不会影响第 2、3…48 帧的单帧耗时。设 4~8 都很稳。

## Cut Distance（2.5 m）与 Cut Angle（35.0°）

相机硬切镜自动检测阈值：相邻两帧之间，如果相机位移超过 2.5 米或旋转超过 35 度（比如剪辑切换机位），系统就判定为“硬切镜”，自动重置 DLSS-RR/NRD 的旧机位历史防止拖影，并重新执行一次 Warm-up。

小提示：如果你的动画是极高速飞行的相机（比如跑车追拍每帧移动超过 2.5 米，或者镜头快速甩动每帧转角超过 35°），记得把这两个阈值调大（例如 50 m / 90°），否则每帧都会误判切镜而反复重置历史、反复做 5 次 Warm-up，画面既会闪烁又会变慢 5 倍。

## GI Cache Policy（pathtracing_seq_sharc_policy，当前为 持续 / PERSISTENT）

控制世界空间间接光辐射缓存（SHaRC）在帧间的行为：

持续 (Persistent)：跨帧完整保留 SHaRC 体素缓存。最稳、完全不会出现 SHaRC 闪烁/沸腾，最适合相机运动、场景几何/光源基本静态的动画。

Cut Reset + Fast Decay：切镜时清零，平时有动态物体/光源移动时衰减历史。适合场景里有开关门、角色拿着手电筒跑动等间接光剧烈变化的场景（但若只有 1 采样且场景很暗，衰减可能带来轻微体素波动）。

Disabled in Sequence：序列渲染中完全关掉 SHaRC，间接光全部靠真实多弹射追踪（绝对没有体素漏光或滞后，但需要更多采样或反弹）。

## Lock Auto-Exposure（pathtracing_seq_lock_exposure，当前开启）

锁定并禁用 DLSS-RR 自带的自动曝光（AutoExposure）。动画渲染强烈建议保持开启，否则画面中哪怕只是走过一个很亮或很暗的物体，DLSS-RR 的自动曝光都会导致整帧亮度来回“呼吸闪烁（Pumping）”。

## Deformation MVs（pathtracing_seq_use_deform_mv，当前开启）

控制是否使用 EEVEE 光栅化阶段提供的逐顶点形变速度（in_vector_tx）：

有骨骼蒙皮动画、布料模拟、形态键（Shape Keys）或几何节点逐帧改拓扑/形变时必须开启，DLSS-RR/NRD 才能准确追踪表面运动；

如果你的场景全都是刚体整体位移/旋转（如截图里的方块平移动画），开着也可以，但前提是前面提过的 gbuf_unpack 里要确保 in_vector_tx == VELOCITY_INVALID 时会安全回退到 instance.prev_object_to_world（否则无速度信息时刚体可能拿到异常 MV）。
