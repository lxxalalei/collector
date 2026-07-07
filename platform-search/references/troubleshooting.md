# 排障速查

## 凭证问题

`AUTH_REQUIRED` 通常表示缺少登录态、Cookie 失效或平台返回登录页。

处理：

- 复制 `platform-search/.env.example` 为 `.env`。
- 填入平台注册表中声明的 `auth_any_env` 或平台文档要求的变量。
- Cookie 文件路径使用绝对路径更稳。
- 微博 Cookie 需要包含 `SUB`。

## 依赖问题

`SYSTEM_DEPENDENCY_MISSING` 表示缺少平台声明的 Python、Node 或浏览器依赖。

处理：

```bash
python scripts/search_cli.py doctor --pretty
python scripts/install_dependencies.py --profile minimal
python scripts/install_dependencies.py --profile wechat
python scripts/install_dependencies.py --profile douyin
```

需要指定共享 runtime 位置时，加 `--runtime-dir <目录>` 或设置 `COLLECTOR_SKILLS_RUNTIME_DIR`。其他平台如未声明必需依赖，通常不需要额外安装。

## 网络与验证

`NETWORK_TIMEOUT`、`NETWORK_ERROR`、`SEARCH_BLOCKED`、`SEARCH_RATE_LIMITED` 常见于搜索引擎验证、平台风控、网络不稳定或请求过快。

处理：

- 降低 `--max-concurrency`。
- 减小 `--limit`。
- 等待后重试。
- Anna's Archive 可尝试 `base_url` 或 `auto_base_url=true` 切换镜像。
- 如果错误码是 `AGENT_WEBSEARCH_REQUIRED`，不要安装依赖或重试 CLI；由模型直接使用自身 websearch 服务执行 `generic`。

## 空结果

空结果不一定是失败，可能是查询过窄、平台页面结构变化、接口降级或引擎没有贡献结果。

处理：

- 对 `generic` 方向，模型直接使用 websearch 改写查询、扩大或收窄站点范围。
- 对脚本平台，先检查认证、平台页面变化和查询是否过窄。
- Anna's Archive 返回 `SEARCH_NO_RESULTS` 时，表示直连 Anna 页面没有拿到可解析详情页。

## 调试命令

```bash
python scripts/search_cli.py list --pretty
python scripts/search_cli.py doctor --pretty
python scripts/search_cli.py doctor --platforms generic --pretty
```
