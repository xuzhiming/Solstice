# Solstice · Mac 本地接续

解压后保留整个 Solstice 文件夹，包括隐藏的 .git 目录。放在可写的开发目录中。

**Codex 应用** 直接打开这个 Solstice 文件夹，在新会话里发送「读取 AGENTS.md，按 NEXT.md 继续开发」。

**Codex CLI** 在该目录的终端中运行 bash Start.command。此脚本启动新的本地会话并提交 NEXT.md 的任务。需要已安装和登录的 Codex CLI。

**只查看模型** 用 Blender 打开 assets/Solstice_V_Grove.blend。默认识别 /Applications/Blender.app，其他位置可设置 BLENDER_BIN 为实际可执行文件路径。

## 项目结构

- main 与 solstice-v5 对应导出基线。codex/solstice-v6 为新建的本地接续分支，未关联远程仓库。
- assets/ 随 ZIP 提供，包含可直接使用的第五版、原始参考图和渲染结果。SHA256SUMS 用于校验。Git 只跟踪脚本、说明和素材校验值，单独克隆 Git 不会复制大文件。
- tools/ 脚本支持 check、copy、preview、Burl、Scar、full。默认使用已有第六版副本，若没有则读取第五版。可指定相对路径，例如 bash tools/blender.sh preview assets/Solstice_V_Grove.blend。
- out/ 为本地可写输出，需独立备份。
- history/ 为算法参考。更多上下文见 AGENTS.md。

此项目不包含云端会话记录或账户凭据。第五版由 Blender 4.3.2 保存，Mac 上的其他版本需要先做基线渲染。
