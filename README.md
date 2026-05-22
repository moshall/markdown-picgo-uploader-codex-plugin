# markdown-picgo-uploader-codex-plugin

一个用于 Codex 的 PicGo Markdown 图片上传插件。

它会扫描 Markdown 文件中的本地图片引用，调用本机 PicGo 上传图片，然后把本地路径替换为可直接内嵌到 Markdown 的远程图片 URL。

> 当前版本暂时支持 **PicGo 桌面版配置**。插件默认读取 macOS 上 PicGo Desktop 的配置文件：`$HOME/Library/Application Support/PicGo/data.json`。后续可以再扩展 PicGo-Core、纯 CLI 配置、Windows 和 Linux 路径。

## 能做什么

- 支持标准 Markdown 图片：`![alt](./image.png)`
- 支持 Obsidian 图片嵌入：`![[image.png]]`、`![[image.png|alias]]`
- 自动跳过远程 URL、data URL、锚点和不存在的文件
- 默认跳过 `.git`、`.venv`、`node_modules`、`dist`、`build` 等目录
- 上传前支持 dry-run，先列出会上传哪些图片
- 写入时默认生成 `.bak` 备份
- 输出 JSON 摘要，方便 Codex 读取和汇报

## 前置条件

1. 已安装 PicGo 桌面版，并完成图床配置。
2. 已安装 PicGo CLI，命令为 `picgo`。
3. 当前插件主要在 macOS + PicGo Desktop 配置路径下验证。

检查 PicGo CLI：

```bash
picgo --help
```

如果你的 PicGo 桌面版可以上传，但 CLI 默认 uploader 不一致，本插件会优先使用 PicGo Desktop 的 `data.json`，尽量保持和桌面端当前配置一致。

## 一键安装到 Codex

在仓库目录执行：

```bash
./install.sh
```

安装脚本会：

- 将插件复制到 `~/plugins/markdown-picgo-uploader-codex-plugin`
- 更新 `~/.agents/plugins/marketplace.json`
- 让 Codex 能发现插件和其中的 skill

也可以从 GitHub 一行安装：

```bash
git clone https://github.com/moshall/markdown-picgo-uploader-codex-plugin.git
cd markdown-picgo-uploader-codex-plugin
./install.sh
```

## 在 Codex 中使用

可以直接这样说：

```text
帮我把当前项目 Markdown 里的本地图片通过 PicGo 上传，并替换为远程 URL
```

Codex 会先执行 dry-run：

```bash
python3 scripts/md_picgo_upload.py <path> --dry-run
```

确认后再执行写入：

```bash
python3 scripts/md_picgo_upload.py <path> --write
```

## 直接使用脚本

Dry run：

```bash
python3 scripts/md_picgo_upload.py README.md --dry-run
```

上传并写回：

```bash
python3 scripts/md_picgo_upload.py README.md --write
```

处理目录：

```bash
python3 scripts/md_picgo_upload.py docs --write
```

指定 PicGo 配置：

```bash
python3 scripts/md_picgo_upload.py docs --write --config "$HOME/Library/Application Support/PicGo/data.json"
```

不生成备份：

```bash
python3 scripts/md_picgo_upload.py docs --write --no-backup
```

## 安全说明

本仓库不应该包含任何 PicGo 运行时配置或图床密钥。

请不要提交：

- `data.json`
- `config.json`
- `.env`
- PicGo 日志
- access key / secret / token
- 由脚本生成的 `.bak` 文件

真正上传图片属于向远程图床传输本地文件。Codex skill 中要求先 dry-run，再在用户确认后执行 `--write`。

## 当前限制

- 暂时以 PicGo 桌面版配置为主。
- 默认 PicGo Desktop 配置路径按 macOS 处理。
- URL 解析依赖 PicGo CLI 输出中的远程 URL。
- Markdown 解析覆盖常见图片语法，不是完整 CommonMark AST。

## 许可证

MIT
