# DECANT · 03　重力倾倒台

Blender 4.5.18 LTS · 物理模拟 · FLIP · 第 1–72 帧 · 24 fps · 3 秒

**打开。** 整包解压，保留 `Decant.blend` 和 `cache/` 的同级关系。用 Blender 4.5.18 LTS 打开工程。先看第 1、38、47、72 帧，播放若有跳帧可切到逐帧同步，或直接看 `preview/Decant.mp4`。第 1–4 张 PNG 来自交付原件，第 5 张来自单独完成限位和重算的对照。视频固定机位，无剪辑或变速。工程内有五台相机和原生灯光。

**工作原理。** 右侧容器接住上杯里的一次性装液。动画只有转轴的六个关键帧，约束对转角封顶。杯和接收器各自有独立碰撞设置。形态、接收器、装液、原生液体域、动效与棚拍陈设都可以分别修改。没有骨架、几何节点或外部插件。原生域保留分辨率 82、时间倍率 0.67、两倍表面网格和完整 All 缓存。三个子目录各 72 帧，分别存放配置、体数据和可见表面。不要单独移动工程或清除原件的烘焙。

| 在 Outliner 搜索 | 用途 |
| --- | --- |
| `01  /  Tilt` | 主转轴，世界空间约束 `Pour limit` |
| `02  /  Pitcher` | 随动上杯，液体碰撞体 |
| `03  /  Basin` | 透明接收器，固定碰撞体 |
| `04  /  Initial fill` | Geometry 初始装液，渲染时隐藏 |
| `DC  /  Liquid` | 域和可见液面，缓存为 `//cache` |

## 可直接用于出题的片段

> 将倾倒演示改成杯口限高测试。只允许改变主转轴已有旋转限制的 Y 轴上限，取 0°–86° 内的整数。要使全程每一帧的杯口最低点都在世界坐标 Z ≥ 267.5 mm，同时让最大倾角尽可能大。杯口由上杯原始控制网格最高一层中半径最大的 72 个顶点定义，在约束求值后测量，忽略倒角。保持原曲线、物体位置、域、碰撞体、初始液量和帧段，重新烘焙并保存。整个过程中液体不得落入接收器。返回编辑后的工程及配套缓存。

只向答题者提供上段文字、原工程和一份独立缓存。答案、对照图、验收程序与 `reference/` 供评测端保留。

## 复现实验

1. 新建空文件夹，只复制 `Decant.blend` 到其中，直接打开这份副本。确认在第 1 帧，液体域的缓存目录为 `//cache`，实际指向副本所在的新文件夹。此时没有旧缓存，液面暂时不可见是预期现象。
2. 在副本里选中域，在物理属性的 Cache 面板使用 Free All 解除已烘焙标记。若已显示 Bake All 则略过。原件和副本禁止共享写入目录。
3. 选转轴，在物体约束面板将 `Pour limit` 的 Maximum Y 调到 **17°**，保留 World Space。不要直接改物体欧拉角或改关键帧。第 44 帧最低点为 268.199 mm。再多 1° 会降至 266.782 mm。87 个候选的结果在 `reference/clearance.csv`。
4. 回第 1 帧，保存副本。选中域执行 Bake All，等进度完成后回到第 1 帧并再次保存。用下方 answer 模式检查副本。只改限位沿用原缓存会被拒绝。

## 验收和读数

以下命令在解压根目录运行。把副本文件夹命名为 `trial`，并按实际安装位置指定 Blender 可执行文件。校验程序只读，可在禁用自动执行时使用。退出码 0 且出现 `DECANT PASS` 才算通过。

```sh
blender -b --factory-startup --disable-autoexec -t 2 Decant.blend --python-exit-code 5 --python verify.py -- source
blender -b --factory-startup --disable-autoexec -t 2 trial/Decant.blend --python-exit-code 5 --python verify.py -- answer
```

| 逐帧抽取指标 | 原件 | 独立重算 |
| --- | ---: | ---: |
| 最大倾角 | 86° | 17° |
| 杯口最低点 | 165.623 mm | 268.199 mm |
| 液面网格最低点 | 21.52 mm | 167.24 mm |
| 最早下区积分大于 1 的帧 | 37 | 无 |
| 上、中、下区同时达阈值的帧数 | 16 | 0 |
| 末帧下区占比 | 82.687% | 0% |

程序读取实际求值的三角面，按世界 Z = 110、149 mm 水平切分，用截断高度的面通量估算几何体积，长度单位毫米，体积代理量按立方厘米计。三段同时达阈值指下区大于 3、中区和上区各大于 6。原件末帧下区比例需超过 65%，对照件全程须无可测下区和中区液体。网格重建和离散步长会影响读数，原件首末帧总体积代理从 329.29 到 343.04。这里检验的是可重算的视觉行为，不能用这些数字计量实际流量或校准容器。跨平台同版本重算也可能出现小幅差异。

`reference/observed.json` 保存两次记录及视频逐帧解码结果。每个交付文件的完整性摘要列在 `SHA256SUMS`。使用范围见 `ORIGIN.md`。

**English quick start.** Extract the entire archive and keep the cache beside Decant.blend. Open in Blender 4.5.18 LTS and play frames 1–72. The cup uses native collision, a finite liquid fill and a world-space rotation stop. For a fresh run, copy only the blend into an empty folder, clear the baked flags in that copy, set the Y stop to 17 degrees, bake all and save. Run the two commands above. No scripts are needed for playback. The second test checks the edited simulation, including all cached surfaces.
