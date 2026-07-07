# 环境与依赖

## 基本原则

skill 目录只保存可分发文件，不默认保存大体积运行依赖。执行搜索前先运行：

```bash
python scripts/search_cli.py doctor --pretty
```

缺少依赖时再按需要安装。安装路径优先级：

1. 命令参数 `--runtime-dir <目录>`；
2. 环境变量 `COLLECTOR_SKILLS_RUNTIME_DIR`；
3. 系统用户缓存目录：
   - Windows：`%LOCALAPPDATA%\collector-skills`
   - macOS：`~/Library/Caches/collector-skills`
   - Linux：`${XDG_CACHE_HOME:-~/.cache}/collector-skills`

## 安装 profile

```bash
python scripts/install_dependencies.py --profile minimal
python scripts/install_dependencies.py --profile wechat
python scripts/install_dependencies.py --profile browser
python scripts/install_dependencies.py --profile douyin
python scripts/install_dependencies.py --profile all
```

- `minimal`：通用 HTTP、解析和配置依赖。
- `wechat`：在共享 runtime 的 `node/node_modules` 安装 `cheerio`。
- `browser`：安装 Playwright Python 包并把 Chromium 放入共享 runtime 的 `playwright-browsers`。
- `douyin`：安装抖音签名、HTTP 和浏览器兼容依赖。
- `all`：安装完整 Python 依赖、微信 Node 依赖和 Playwright Chromium。

可重复传入 `--profile` 组合能力。需要预览安装命令时使用 `--dry-run`。

## Python 依赖

默认把 Python 依赖安装到当前解释器或当前虚拟环境中，便于直接运行：

```bash
python scripts/search_cli.py search "查询词" --group learning --pretty
```

如果希望隔离到共享 runtime 虚拟环境，可安装时使用：

```bash
python scripts/install_dependencies.py --profile minimal --python-scope runtime-venv
```

此模式会在 runtime 下创建 `python/.venv`。调用方需要使用该虚拟环境的 Python 运行 CLI，或由上层 agent/启动器显式选择该解释器。

## Node 与 Playwright

`wechat` 使用 Node.js 和 `cheerio`。安装脚本会执行类似命令：

```bash
npm install --prefix <runtime>/node cheerio@^1.2.0
```

执行搜索时脚本会自动把 `<runtime>/node/node_modules` 加入 `NODE_PATH`。不需要在 skill 目录运行 `npm install`。

Playwright Chromium 默认写入 `<runtime>/playwright-browsers`，脚本会自动设置 `PLAYWRIGHT_BROWSERS_PATH`。如果用户已显式设置该环境变量，则保留用户设置。

## 环境文件和凭证

本地凭证和 API Key 可放在当前目录、`platform-search/` 或项目根目录的 `.env` / `.env.local` 中。默认执行时先读取 `--env-file` 指定的文件（默认 `.env`），再补读 `.env.local`；已有环境变量不会被文件覆盖。

真实 Cookie、Token、请求头和 API Key 不得写入任务 JSON、搜索结果或仓库文件。

## 运行检查

```bash
python scripts/search_cli.py doctor --pretty
python scripts/search_cli.py doctor --platforms generic wechat smartedu douyin --pretty
```

`doctor` 会检查：

- 当前 runtime 路径；
- 平台声明的 Python 模块是否存在；
- Node.js 和 Node 模块是否可用；
- 必需凭证是否至少存在一个；
- 可选凭证哪些已配置、哪些未配置；
- Cookie 内容是否满足平台最低要求。

依赖缺失会返回 `SYSTEM_DEPENDENCY_MISSING`；必需凭证缺失会返回 `AUTH_REQUIRED`。搜索任务本身只携带查询参数，凭证只从本地环境读取。
