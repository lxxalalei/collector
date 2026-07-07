# 知乎搜索

## 执行入口

- Adapter：`scripts/zhihu/adapter.py`
- 搜索脚本：`scripts/zhihu/zhihu_search.py`
- 认证：必须提供 `ZHIHU_COOKIE`、`ZHIHU_COOKIE_FILE` 或 `ZHIHU_TOKEN`
- 计划参数：当前只使用关键词和 `max_results`

优先保存浏览器请求头中的整段 Cookie；直连知乎搜索 API 至少需要 `z_c0` 和 `d_c0`。单独 `z_c0` 会被 `doctor` 判定为不完整。文件保存原始Cookie字符串。Token可传纯值或完整Bearer值。认证信息只从环境读取。

## 搜索路径

1. 使用认证调用 `https://www.zhihu.com/api/v4/search_v3`。
2. API无结果时尝试知乎搜索页HTML解析。

API单页最多20条，按offset翻页直到达到 `max_results`。直接脚本默认20条。

## 输出和错误

支持文章、回答、问题和话题等类型，输出标题、真实知乎地址、摘要、作者、发布时间，以及点赞、评论等平台信号。

- HTTP 400 且响应包含 `HitLabels`：`AUTH_REQUIRED`，通常表示 Cookie 不完整，先检查是否同时包含 `z_c0` 和 `d_c0`。
- HTTP 401/403：`AUTH_REQUIRED`。
- HTTP 429：`SEARCH_BLOCKED`，允许稍后重试。
- 页面抓取常见403；缺少认证时Platform会在联网前返回`AUTH_REQUIRED`。

## 当前验证状态

2026-06-30使用有效Cookie真实搜索成功。未认证API会返回401/400，页面路径可能403，因此认证接口是当前稳定主路径。Cookie过期后应重新获取，不把降级路径声明为稳定替代。
