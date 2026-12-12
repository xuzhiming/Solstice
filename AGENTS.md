# 日曜林境 · Solstice

使用中文沟通。用户希望在 Mac 本地 Blender 中接续森林场景，用参考图反复渲染比对，逐步提高写实感。这个目录是从对话导出的项目快照。当前分支 codex/solstice-v6，基线标签 solstice-v5。

## 接续顺序

1. 先看 assets/IMG_1366.jpeg、assets/Solstice_V_Grove.png、assets/Solstice_V_Bark.png 和 assets/Solstice_V_Detail.jpg。主文件为 assets/Solstice_V_Grove.blend。不要误用中间版本。
2. 在项目根目录运行 shasum -a 256 -c SHA256SUMS 和 bash tools/blender.sh check。再运行 bash tools/blender.sh copy 创建 out/Solstice_VI.blend，已有副本会保留。若 Mac 上有多个 Blender 版本，优先选用户安装的版本。遇到跨版本节点问题先检查副本。
3. 先用 bash tools/blender.sh preview 在本机建立对照。用 bash tools/blender.sh Burl 和 bash tools/blender.sh Scar 检查树瘤与纵裂。每次修改前保存上一次的渲染，脚本会复用同名输出。
4. 用户最近要求优先处理树瘤、纵深裂谷、不规则剥落和林地植被。第五版已改过一轮。第六版建议先检查树瘤周围的色环、裂缝形态重复、翘皮悬空、近景叶片过于几何化和溪岸圆石排列。结合实际渲染确认问题，再逐项修正。保持鹿、光球、原机位和整体构图。用户有新要求时以新要求为准。
5. 新建独立的 Blender Python 脚本并将修改保存到 out/ 下。每轮做同机位对比，最后运行 bash tools/blender.sh full，交付可编辑的工程、高清图和局部对照，说明残留差距。

## 场景信息

- 创作环境为 Blender 4.3.2、Cycles。主场景 01 • Solstice V，主机位 00 • Glade，3360 × 1440，光线反弹 7 次，实体和雾光分别为 Grove 和 Scatter。合成器叠加散射与辉光，注意跨版本差异。
- Detail • Burl 和 Detail • Scar 是特写机位。原有特写参考关闭了雾光与合成，当前工具默认保留，亮度可能不同。第二场景第 1 至 4 帧对应前、右、后、左，左右使用剖切。单张原图看不到的空间是推测。
- 集合 18 处理树干表面，19 处理植被，20 是检查相机。部分第四版对象已隐藏，避免重复开启。树干材质使用 Scars 和 Pith 两个顶点属性。
- history/ 是历史算法参考，不能一键重建全工程。assets/ 与 out/ 不受 Git 追踪，复制项目要保留这两个目录。不要运行 git clean -x。
