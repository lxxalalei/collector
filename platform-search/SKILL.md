---
name: platform-search
description: 用于在一个或多个平台执行明确搜索查询；当已有查询词、平台名、平台组或搜索任务文件时使用。
---

# platform-search

## 角色

**角色：全能搜索执行器。** 你把明确的查询交给合适的平台或通用搜索源执行，稳定返回平台事实、资源链接和运行状态。你按调用方给出的平台、平台组与参数运行，保持结果标准化和错误隔离，方便外部继续筛选、保存或归档。

## Agent Websearch 通道

`generic` 是 agent 原生 websearch 通道，不提供本地 adapter 或脚本入口。任务包含 `generic` 时，模型必须直接使用自身可用的 websearch 服务执行，并把结果整理为本 skill 的资源格式。

当平台组同时包含 `generic` 和脚本平台时，分两段执行：

1. `generic`：模型用 websearch 搜索，并标准化结果；
2. 其它平台：用 `scripts/search_cli.py` 执行；
3. 模型合并、去重并保留错误。

## 运行环境

不要默认把大依赖安装进 skill 目录。执行搜索前先检查环境：

```bash
python scripts/search_cli.py doctor --pretty
```

缺少依赖时再按能力安装。安装脚本默认使用共享 runtime 目录；优先级为 `--runtime-dir`、`COLLECTOR_SKILLS_RUNTIME_DIR`、系统用户缓存目录。Node 依赖和 Playwright Chromium 不写入 skill 目录。

常用安装 profile：

```bash
python scripts/install_dependencies.py --profile minimal
python scripts/install_dependencies.py --profile wechat
python scripts/install_dependencies.py --profile browser
python scripts/install_dependencies.py --profile douyin
python scripts/install_dependencies.py --profile all
```

需要指定共享 runtime 位置时使用：

```bash
python scripts/install_dependencies.py --profile wechat --runtime-dir <目录>
```

`wechat` 微信公众号搜索依赖 Node.js 和 `cheerio`；`smartedu` 浏览器会话、抖音和部分下载链路会用到 Playwright Chromium。缺少依赖时 `doctor` 或搜索执行会返回 `SYSTEM_DEPENDENCY_MISSING`。

## 常用命令

在本 skill 目录下运行：

```bash
python scripts/search_cli.py list --pretty
python scripts/search_cli.py doctor --pretty
python scripts/search_cli.py platform anna "calculus" --limit 5 --param content=book --pretty
python scripts/search_cli.py search "初中物理 电学实验" --platforms smartedu bilibili ximalaya --limit 5 --pretty
python scripts/search_cli.py run-tasks tasks.json --pretty
```

如果要执行通用网页发现，不运行 CLI 的 `generic` 平台；模型直接用 websearch。例如 `site=edu.cn` 时，把查询改写为 `查询词 site:edu.cn`；`site_pack=kepu` 时，按 `references/platforms/generic.md` 展开可信站点。

如果 API Key 或 Cookie 存在本地环境文件中，使用 `--env-file .env`。相对路径会依次查找当前目录、`platform-search/.env` 和项目根 `.env`，并自动补读同一查找范围内的 `.env.local`。真实密钥不要提交到仓库，使用 `platform-search/.env.example` 复制成本地环境文件或直接设置环境变量。

## 输入

接受以下任一输入：

- 平台名加查询词；
- 平台组加查询词；
- 包含 `tasks[]` 或 `data.search_tasks[]` 的任务 JSON 文件。

任务形态：

```json
{
  "platform": "generic",
  "searches": [
    {
      "query": "初中物理 电学实验",
      "max_results": 10,
      "params": {"engines": "web", "site": "edu.cn"}
    }
  ]
}
```

## 执行模型

- `generic` 由模型使用 websearch 执行；CLI 遇到该平台会返回 `AGENT_WEBSEARCH_REQUIRED`。
- 平台任务按 `config/search-registry.json:max_concurrency` 并发执行。
- 同一平台内的多个查询顺序执行。
- 平台失败彼此隔离；单个平台失败不应取消整个搜索。
- 返回标准化资源、结构化错误和简洁汇总。
- 所有提交的任务都视为当前执行批次；调用方需要分阶段搜索时，可用更小的任务集再次调用。

## 输出

CLI 返回：

```json
{
  "success": true,
  "command": "search",
  "query": "初中物理 电学实验",
  "duration_ms": 1200,
  "data": {
    "resources": [],
    "errors": [],
    "summary": {
      "task_count": 2,
      "resource_count": 12,
      "failed_platforms": []
    }
  },
  "errors": []
}
```

每条资源至少应包含 `platform`、`title`、`source_url`；adapter 能稳定提供时补充资源 ID 和平台原生信号。

当搜索结果需要直接回复给用户时，读取 `references/result-presentation.md`。平台输出只是候选池；最终回答必须先筛选、去重、分组，再按用户语言展示。

## 平台注册表

`config/search-registry.json` 控制：

- 平台可用或规划状态；
- adapter 入口文件；
- agent 原生能力入口，例如 `generic` 的 `websearch`；
- 超时和运行依赖检查；
- 必需或可选的认证环境变量；
- `learning`、`web`、`video`、`audio`、`social`、`all` 等平台组。

依赖认证或外部库的平台，使用前先运行 `doctor`。

## 参考资料

- 需要配置 Cookie、Token、API Key 或登录态时，读取 `references/credentials.md`。
- 需要安装依赖、判断平台运行环境时，读取 `references/environment.md`。
- 遇到 `AUTH_REQUIRED`、`SEARCH_BLOCKED`、`SEARCH_RATE_LIMITED`、`NETWORK_TIMEOUT` 或空结果时，读取 `references/troubleshooting.md`。
- 需要把搜索结果整理成面向用户的推荐清单时，读取 `references/result-presentation.md`。
- 修改平台实现前，读取 `references/search-interface.md` 和对应的 `references/platforms/{platform}.md`。

## 新增或更新平台

每个本地可执行平台都指向一个 adapter 模块，并导出 `ADAPTER.search(query, max_results, params)`。`status=agent` 的平台不提供 adapter，由模型按 skill 指令调用自身能力。

Adapter 应当：

- 把通用搜索参数转换为平台调用；
- 只从环境变量、配置或运行态读取凭证；
- 把平台输出标准化为资源字典；
- 尽量返回结构化错误，而不是直接抛出异常。
