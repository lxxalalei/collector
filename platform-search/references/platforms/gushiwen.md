# 古诗文搜索

## 执行入口

- Adapter：`scripts/gushiwen/adapter.py`
- 搜索脚本：`scripts/gushiwen/gushiwen_search.py`
- 认证：无本地认证要求
- 计划参数：当前只使用关键词和 `max_results`

## 搜索路径

使用古文岛（原古诗文网）公开搜索页：

`https://www.guwendao.net/search.aspx?value={query}`

脚本解析诗文结果块，返回诗文标题、详情页、作者、朝代和正文片段。只做公开页面候选发现，不下载 PDF，不调用收藏、朗读、翻译或注释的动态接口。

## 适用范围

适合古诗文原文、作者、朝代、背诵篇目、注释赏析入口的发现。结果是否适合孩子使用、是否需要权威教材版本对齐，由后续筛选或人工确认。

## 错误

- 安全验证、验证码、风控页：`SEARCH_BLOCKED`
- 请求超时：`NETWORK_TIMEOUT`
- 页面结构变化导致无结果：`SEARCH_NO_RESULTS` 或 `SEARCH_EXECUTION_FAILED`

