# 日曜林境 · Solstice

[进入三维漫游](https://xuzhiming.github.io/Solstice/) · [查看高清渲染与对照](https://xuzhiming.github.io/Solstice/gallery.html)

沿溪流穿过林间光球，步行进入远林，或飞到树冠上方。场景由 Blender 建模，浏览器用 Three.js 实时渲染。首次加载需下载约 46 MiB 场景数据、高清图和溪床贴图。请使用支持 WebGL 2 和 DecompressionStream 的浏览器。

| 操作 | 按键 |
| --- | --- |
| 移动与加速 | WASD、Shift |
| 环顾 | 鼠标拖动或方向键 |
| 跳跃 | 空格 |
| 起飞、降落或取消降落 | F |
| 上升与下降 | 空格或 E、Q |
| 切换原机位、返回起点 | C、R |
| 静音或恢复声音 | M 或右上角扬声器 |

触屏可用摇杆、跳跃和升降按钮。按住画面拖动即可环顾。左下角小地图上方为北，白色箭头表示相机位置和朝向，浅蓝扇形表示水平视野，金点表示光球。

点击画面或按移动键启用声音。脚步随实际步速和落脚处的水位变化，起跳和飞行时停止，落地时恢复。流水声随距离、朝向和飞行高度变化。切到后台会暂停声音。

音效使用 [CC0](https://creativecommons.org/publicdomain/zero/1.0/) 录音制作，随网页本地提供。草地脚步来自 [Fantozzi 的脚步合集](https://opengameart.org/content/fantozzis-footsteps-grasssand-stone)（qubodup 整理），涉水声来自 [ChristopherJngs 的浅水脚步实录](https://freesound.org/people/ChristopherJngs/sounds/861369/)。两组录音经剪辑和滤波后合为 `steps.wav`。溪流来自 [Thimras 的公园河流录音](https://opengameart.org/content/park-ambiences)，经滤波、交叉淡化后制成循环的 `brook.mp3`。

## 从 GitHub 克隆后运行

仓库已包含完整静态站点。在项目根目录运行以下命令，打开 [本地预览](http://127.0.0.1:8765/)。

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs
```

网页源码位于 `walk/`。修改后运行 `python3 tools/build_pages.py`，将源码和生成的 `docs/` 一起提交到 GitHub 的 `main` 分支。Pages 从 `/docs` 发布。公开版画廊独立维护在 `docs/gallery.html`。Three.js 许可见 [LICENSE](docs/lib/LICENSE)。

公开仓库不含 Blender 工程、原始参考照片和本地工作目录。下文的建模步骤需要完整的本地项目。重新导出场景、渲染和对照图后，运行 `python3 tools/build_pages.py --assets` 刷新公开资源，需要 ImageMagick。网站中的 `grove.bin` 保留原始 gzip 压缩，由网页解压。

## 完整项目的 Mac 本地接续

解压后保留整个 Solstice 文件夹，包括隐藏的 .git 目录。放在可写的开发目录中。

**Codex 应用** 直接打开这个 Solstice 文件夹，在新会话里发送「读取 AGENTS.md，按 NEXT.md 继续开发」。

**Codex CLI** 在该目录的终端中运行 bash Start.command。此脚本启动新的本地会话并提交 NEXT.md 的任务。需要已安装和登录的 Codex CLI。

**只查看模型** 用 Blender 打开 assets/Solstice_V_Grove.blend。默认识别 /Applications/Blender.app，其他位置可设置 BLENDER_BIN 为实际可执行文件路径。

## 项目结构

- 本地基线标签为 solstice-v5，开发分支为 codex/solstice-v6，GitHub 主分支为 main。
- assets/ 随 ZIP 提供，包含可直接使用的第五版、原始参考图和渲染结果。SHA256SUMS 用于校验。Git 只跟踪脚本、说明和素材校验值，单独克隆 Git 不会复制大文件。
- tools/ 脚本支持 check、copy、preview、Burl、Scar、full。默认使用已有第六版副本，若没有则读取第五版。可指定相对路径，例如 bash tools/blender.sh preview assets/Solstice_V_Grove.blend。
- out/ 为本地可写输出，需独立备份。
- history/ 为算法参考。更多上下文见 AGENTS.md。

此项目不包含云端会话记录或账户凭据。第五版由 Blender 4.3.2 保存，Mac 上的其他版本需要先做基线渲染。

## 第六版 · 本机复现

在 Blender 5.2.2 LTS 上验证。可直接打开 `out/Solstice_VI.blend`，无需运行脚本。集合 18 保留四棵树可编辑的 `Scars`、`Pith` 属性与翘皮厚度修改器，`COL_21` 包含攀藤、朽木、蕨丛和草本。主图为 `out/Solstice_VI_full.png`（3360 × 1440，Cycles 24 / Scatter 6，7 次反弹，降噪开启）。

以下命令从第五版重新构建，不包含后来手工编辑的内容。若目标工程已存在，脚本默认停止；要替换请先另存备份，再在构建命令末尾加 `-- --replace-vi`。单独重渲染只需运行 `bash tools/blender.sh full`，无需重建。

```bash
export BLENDER_BIN=/Applications/Blender.app/Contents/MacOS/Blender
shasum -a 256 -c SHA256SUMS
"$BLENDER_BIN" -b --factory-startup assets/Solstice_V_Grove.blend --python-exit-code 1 -P tools/solstice_vi.py
bash tools/blender.sh check
bash tools/blender.sh full
"$BLENDER_BIN" -b --factory-startup --python-exit-code 1 -P tools/compare_vi.py
bash tools/boards.sh
```

`compare_vi.py` 只读打开两版工程，以相同的 12 / 4 采样、降噪和合成设置渲染主镜头、树瘤、纵裂与右岸裁切，输出到 `out/proofs/`。`boards.sh` 使用 ImageMagick 及 macOS 冬青黑体拼出 `Solstice_VI_compare.jpg` 和 `Solstice_VI_detail.jpg`。再次运行会覆盖同名图片。`out/baseline/` 和 `out/pass1/` 至 `out/pass3/` 是开发时的低采样检查图，不作为同设置比较依据。

## 第七版 · 林间雾光、溪流与树皮纤维

直接打开 `out/Solstice_VII.blend`。本版使用本机 Blender 5.2.2 LTS，主场景 `01 • Solstice VII`，Cycles 24 / Scatter 10，7 次反弹。第六版仍是 `blender.sh` 的默认输入；操作第七版时必须传第二个参数。

- 溪面为 `Amber brook` 的起伏网格，材质 `Sun track`；九块新浅滩石在 `VII • Shale shelves`，与水面和河床都有交叠。
- 雾体仅在 Scatter 层生效，材质 `Rosewater • mist` 控制密度。远景幼树在 `VII • Saplings in haze`。共享节点组 `VII • Filtered sunlight` 控制局部斑驳光和岩石亮边。
- 集合 18 的四个 `Cambial folds` 保存 `VII_Flow` 纹理方向场，树皮材质同时保留第六版的 `Scars`、`Pith`。

从项目根目录运行。只需出图时跳过构建命令；构建脚本会拒绝覆盖已有第七版，请先另存或移走目标工程。重渲会覆盖同名图片。

```bash
export BLENDER_BIN=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER_BIN" -b --factory-startup out/Solstice_VI.blend --python-exit-code 1 -P tools/solstice_vii.py
bash tools/blender.sh check out/Solstice_VII.blend
bash tools/blender.sh full out/Solstice_VII.blend
"$BLENDER_BIN" -b --factory-startup --python-exit-code 1 -P tools/compare_vi.py -- --vii
bash tools/boards.sh vii
```

主镜头三联图 `out/Solstice_VII_compare.jpg` 和树皮对照 `out/Solstice_VII_detail.jpg` 使用 `out/vii/proofs/` 中两版同设置的 12 / 4 采样图。雾光和水面对照 `out/Solstice_VII_water.jpg` 直接裁自两版 3360 × 1440 正式渲染（第六版 Scatter 6、第七版 Scatter 10），需保留 `out/Solstice_VI_full.png`。开发预览在 `out/vii/pass1/` 到 `out/vii/pass4/`。

## 第七版 · 本地三维漫游

Mac 上运行 `tools/Walk.command`，或解压 `out/Solstice_VII_Walk.zip` 后运行其中的 `Walk.command`。需要 Python 3 和支持 WebGL 2、DecompressionStream 的浏览器。启动器在回环地址选择空闲端口并打开浏览器，终端按 Ctrl+C 停止。手动运行可用 `python3 -m http.server 8765 --bind 127.0.0.1 --directory out/preview`，访问 `http://127.0.0.1:8765/walk/`。不要直接双击 HTML。

- WASD 移动、Shift 奔跑、空格跳跃、方向键或拖动环顾。C 在原机位和当前位置间切换，R 回到溪流起点。小屏可用摇杆和跳跃按钮。
- 按 F 或点击「飞行」自动升高约 3 米。WASD 水平飞行，空格或 E 上升、Q 下降，Shift 加速，松开悬停。小屏可按住升降按钮。飞行可以穿过枝叶和树干。再按 F 自动寻找附近的可走地面降落，途中按 F 可取消降落。R 退出飞行并回到起点。
- `walk/` 是网页源码，`out/preview/walk/` 链接这些文件，并包含 Three.js 0.180.0 的本地模块及 MIT 许可。网页还需要 `out/preview/VII.png`（第七版高清图）。打包时要跟随符号链接。
- 重建场景数据：从项目根目录运行 `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup out/Solstice_VII.blend --python-exit-code 1 -P tools/export_walk.py`。脚本只读打开第七版，更新 `out/preview/walk/grove.bin.gz`。模型按区域分块；网格坐标和地形高度均沿用 Blender 的 Z 轴朝上。
- 从溪流起点按住 W 穿过光球下方，约 8 秒进入远林。漫游范围为东西 72 米、南北 80 米。两岸均可探索，抵达外围会有提示。
- 网页溪水由 `walk/water.js` 绘制。加载时从地形和石块取样水深，漫游时按视角更新林木倒影。脚步声和涉水涟漪使用同一次落脚事件，静音时仍能看到涟漪。
- 溪床贴图已随网页提供。需要重做时，在项目根目录运行 `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P tools/walk_gravel.py`。脚本用 Cycles 渲染一块 2.6 米见方的卵石床，在 `out/` 保存工程和原图，并用 ImageMagick 输出 `walk/gravel.jpg`。
- 网页使用实时着色器和原机位参考图投影，与 Cycles 渲染有差异。导出时沿原溪岸接出新地形，复用第七版的远树模型，并把溪道中的几棵远树移到岸边。扩展仅用于网页，原工程保持不变。碰撞按 8 厘米间隔采样地面、树干等，细枝和草叶可以穿过。
- 导出脚本调用 `tools/walk_foliage.py`，根据第七版原网格的顶点顺序重建树冠、灌木和地被。新叶片的第四个颜色通道用 8 至 199 编码叶面坐标，用于近处叶脉和远树简化。若更改源网格拓扑，需要同步检查树木和叶簇的分组。
- 枝叶对照使用漫游包里的同一株树，固定机位和中性照明。保留 `out/web-build/grove-before-foliage.bin.gz` 后用 Blender 在空场景运行 `tools/compare_walk_leaves.py`，生成 `out/web-build/leaves-before.png` 和 `leaves-after.png`。
- `tools/walk_branches.py` 在网页分块前对齐四组上层枝叉，为断开的横枝和垂藤补接短枝。补枝两端按网页顶点精度检查相交。用 Blender 后台打开 `out/Solstice_VII.blend`，运行 `-P tools/compare_walk_leaves.py -- --branches` 可重建 `out/web-build/branches-before.png` 和 `branches-after.png`。对照图隐藏叶片，以橙色标出东侧古树的上层枝叉。
