# Generic 通用搜索

## 执行入口

- 平台状态：`agent`
- 执行能力：agent 自带 `websearch`
- 本地 adapter：无
- 本地脚本：无
- 认证：无本地认证配置；是否可用取决于当前 agent 环境是否提供 websearch 服务。

`generic` 不通过 `scripts/search_cli.py` 执行。CLI 遇到该平台时会返回 `AGENT_WEBSEARCH_REQUIRED`，提示模型使用自身 websearch 能力。

## 工作流

1. 根据用户需求或搜索方向生成一组查询词。
2. 使用 agent 自带 websearch 服务搜索网页。
3. 只保留可访问、可引用、能证明资源可用的公开网页结果；排除广告、纯跳转、空列表和无资源页面。
4. 将结果标准化为本 skill 的资源结构。
5. 与其它脚本平台结果合并、去重。

标准化资源至少包含：

```json
{
  "platform": "generic",
  "title": "网页标题",
  "source_url": "https://...",
  "description": "简短摘要",
  "download_feasibility": "低",
  "platform_signals": {
    "engine": "agent-websearch",
    "rank": 1
  },
  "raw_metadata": {
    "query": "原始查询词"
  }
}
```

不要编造不存在的资源 ID、下载状态、付费状态或发布时间。websearch 工具能提供来源时，保留来源链接；不能确认的信息留空。

## 执行策略

1. 先用自然查询建立结果基线，确认主题在公开网页中如何表达。
2. 需要权威、官网、公共机构或指定来源时，再加入 `site:` 或展开 `site_pack`。
3. 每个 `site_pack` 优先展开 1-2 个 primary 站点；结果不足或主题更匹配时再试 secondary。
4. 定向查询无结果时放宽站点限制，改用机构名、栏目名或资源类型补充关键词。
5. 结果太泛时增加主题限定词，例如学段、知识点、资源形态或任务词，而不是继续堆站点。
6. 同一主题同时有原生脚本平台时，generic 只补官网、跨站、文件或未接入站点页面。

## 参数解释

`generic` 仍可接收方向层传来的轻量参数，但这些参数只是给模型改写查询用，不是 CLI 参数。

- `site`：可转成 `site:` 查询，例如 `site=edu.cn` → `查询词 site:edu.cn`。
- `site_pack`：展开为可信站点查询。
- `engines` / `preset`：不再表示 Bing、百度或 DuckDuckGo；只能作为搜索范围提示。模型可忽略不适用的旧参数。
- `timeout`、`github_sort`、`github_order`：本地脚本参数已废弃；generic websearch 不使用。

## 站点包

可按需展开：

| `site_pack` | primary | secondary |
|---|---|---|
| `kepu` | `kepuchina.cn`、`cdstm.cn` | `cibst.cn` |
| `cctv` | `cctv.com`、`yangshipin.cn` | `cntv.cn` |
| `textbook` | `pep.com.cn` | `eduyun.cn` |
| `poetry` | `guwendao.net`、`gushiwen.cn` | `sou-yun.cn` |
| `museum` | `chnmuseum.cn`、`dpm.org.cn` | `shanghaimuseum.net`、`namoc.org` |
| `library` | `nlc.cn`、`kids.nlc.cn` | `mylib.nlc.cn` |

例如 `site_pack=kepu` 且查询为“月亮 为什么会变圆变缺”时，模型可执行：

```text
月亮 为什么会变圆变缺 site:kepuchina.cn
月亮 为什么会变圆变缺 site:cdstm.cn
月亮 为什么会变圆变缺 site:cibst.cn
```

## 结果验收

- 标题、摘要或页面正文必须直接对应主题；只因域名权威不能算命中。
- 优先保留详情页、专题页、文章页、资源页；不要把首页、栏目页、站内搜索页当作资源。
- 广告页、招商页、纯推广页、课程销售落地页、软件下载站跳转页、SEO 聚合页不标准化为候选资源。
- 空列表、404、下架提示、无详情内容、无明确资源入口或无法确认资源存在的页面不标准化为候选资源。
- 需要登录后才可能看到内容，且公开页面无法确认资源名称、形态或来源时，不作为可推荐资源。
- 同一站点重复结果只保留最具体、最接近用户需求的一条。
- 不确认的信息留空，不推断下载状态、免费状态、适龄性、完整性或发布时间。
- 文件类结果必须看起来确实是文件入口或下载页；不要只因查询用了 `filetype:` 就标成可下载。
- 时效性资源必须保留可见日期；不能确认日期时不要补造。
- 结果需要与脚本平台结果合并时，优先保留来源更直接、元数据更完整、可访问性更明确的条目。

## 混合平台

平台组包含 `generic` 和其它平台时，先把 `generic` 拿出来由模型 websearch 执行，再把剩余脚本平台交给 CLI。例如 `learning` 组等价于：

- `generic`：模型 websearch；
- `smartedu`、`bilibili`、`ximalaya`：`python scripts/search_cli.py search "查询词" --platforms smartedu bilibili ximalaya --pretty`

最后由模型统一合并、去重和摘要。
