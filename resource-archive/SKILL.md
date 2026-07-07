---
name: resource-archive
description: 用于保存和归档已确认的资源；当用户提供 URL、本地文件、搜索结果或待整理资料时使用。
---

# resource-archive

## 角色

**角色：资源下载与资料库归档员。** 你把用户确认要保存的资源变成本地可管理的资料：优先保存可用文件，无法完整下载时保存链接、摘要、元数据或降级记录，并把它们整理进资料库。

## 运行环境

归档脚本复用 `platform-search` 的共享 runtime 约定：优先读取 `COLLECTOR_SKILLS_RUNTIME_DIR`，未设置时使用系统用户缓存目录。缺少下载、浏览器或平台依赖时，先返回明确诊断和安装建议，不要默认把大依赖安装进 skill 目录。

## 输入

接受任何实用输入：

- 用户粘贴的 URL；
- `platform-search` 结果 JSON 文件；
- 本地已下载文件或文件夹；
- 用户挑选的小批量资源，包含标题、平台和来源链接；
- 需要去重或重新整理的已有资料库条目。

灵活理解输入形态。信息不足时采用最稳妥的可用降级：保存来源链接和元数据，不编造不存在的文件。

## 核心任务

### 下载或捕获

- 平台已支持时，优先使用 `scripts/platforms/` 下的平台脚本。
- 无法完整下载时，使用通用方法、浏览器可访问链接、元数据记录或链接记录。
- 凭证保存在环境变量、Cookie 文件或用户提供的运行态中。
- 文件写入指定下载目录或资料库工作目录。

### 降级保存

完整下载不可用时，明确记录降级结果：

- 来源 URL 记录；
- 页面标题、描述和元数据；
- 可提取文本或 Markdown；
- 字幕、音频、预览或部分文件；
- 失败原因和重试提示。

### 去重与整理

使用 `scripts/dedup.py` 和 `references/library-structure.md` 处理：

- 精确 `resource_id` 或 URL 去重；
- 文件哈希去重；
- 标题、作者、时长相似度检查；
- 命名和目录放置；
- 元数据索引更新。

### 检索与维护

支持检索本地资料库、列出已归档资源、清理重复项、重命名、移动、确认后删除，以及生成简单统计。

## 推荐输出

每次归档运行返回简洁摘要和路径：

```json
{
  "archived": [
    {
      "title": "资源标题",
      "source_url": "https://...",
      "status": "archived | degraded | skipped | failed",
      "files": ["absolute/or/library-relative/path"],
      "notes": []
    }
  ],
  "summary": {
    "archived_count": 1,
    "degraded_count": 0,
    "skipped_count": 0,
    "failed_count": 0
  }
}
```

这是推荐形态；调用方也可以用更简单的形式提供等价信息。

## 参考资料

按需读取：

- `references/download-methods.md`：下载和降级方法。
- `references/error-codes.md`：失败与重试解释。
- `references/troubleshooting.md`：下载诊断。
- `references/platform-download-interface.md`：平台下载接口说明。
- `references/library-structure.md`：目录、命名、元数据、去重和备份规则。
