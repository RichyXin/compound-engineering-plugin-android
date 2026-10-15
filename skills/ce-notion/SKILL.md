---
name: ce-notion
description: 发布、读取、评论、搜索或编辑 Notion 中的 Markdown 页面。用于把计划、方案、复盘、Jira/Gerrit 分析、验证记录或其他 Markdown 文档同步到 Notion；也用于从 Notion 页面读取上下文、追加更新、处理评论和拉回本地。
allowed-tools:
  - Bash
  - Read
  - Write
---

# Notion - 协作文档与知识库

Notion 是用户工作流里的协作文档和知识库。`ce-notion` 是 Android 工作流版的协作文档发布与编辑入口：把本地 Markdown 文档发布到 Notion，读取 Notion 页面，添加评论，更新页面内容，并在明确要求时把 Notion 页面拉回本地 Markdown。

默认语义是 **单向发布**：本地 Markdown 文件仍然是 canonical source；发布到 Notion 只是创建一个可阅读、评论、分享的副本。除非用户明确要求“从 Notion 同步回本地”，否则不要把 Notion 内容写回磁盘。

## 一句话摘要

| 问题 | 答案 |
| --- | --- |
| 它做什么？ | 把本地 Markdown 发布到 Notion，读取 Notion 页面，搜索 Notion，评论页面，追加或更新页面内容 |
| 什么时候用？ | “发布到 Notion”、“同步到 Notion”、“把这个计划放到 Notion”、“读取这个 Notion 页面”、“回复 Notion 评论” |
| 它产出什么？ | Notion 页面链接、页面内容摘要、评论/更新结果，或显式同步回本地的 Markdown 文件 |
| 主要接口 | Notion MCP：`notion_create_pages`、`notion_fetch`、`notion_update_page`、`notion_create_comment`、`notion_get_comments`、`notion_search` |
| 同步方向 | 默认本地 -> Notion；Notion -> 本地必须是单独、明确、可确认的动作 |

## 入口

支持这些调用形状：

- `/ce-notion "publish docs/plans/foo.md to Notion"`
- `/ce-notion "把刚才生成的方案发布到 Notion"`
- `/ce-notion <Notion page URL>`，读取页面并总结或按用户要求评论/修改
- `/ce-notion "search Notion for <topic>"`
- 上游 skill 交接：`ce-brainstorm`、`ce-plan`、`ce-ideate`、`ce-explain` 生成 Markdown artifact 后，调用本 skill 发布到 Notion

如果用户没有给出目标父页面、数据库或 teamspace，就创建为当前 Notion 账号下的 private standalone page，除非项目当前上下文已经明确约定了 Notion 目标位置。

## Notion MCP 使用原则

优先使用 Notion MCP 工具，不要用浏览器自动化模拟 Notion UI。

- `notion_fetch`：读取页面、数据库、data source 或 `self`。读取页面内容时可以设置 `include_discussions: true`。
- `notion_create_pages`：创建页面。发布本地 Markdown 时优先使用这个工具。
- `notion_update_page`：更新页面属性、追加内容、局部替换内容、整页替换、应用模板或 verification。
- `notion_create_comment`：添加页面评论、锚定内容评论，或回复 discussion。
- `notion_get_comments`：读取页面 discussion/comment。
- `notion_search`：搜索 Notion workspace 或连接源。
- `notion_create_database` / `notion_create_view`：只有用户明确要数据库或视图时才使用。

在创建或更新 Notion 页面内容前，尽量读取 Notion MCP resource `notion://docs/enhanced-markdown-spec`。不要把这个 URI 传给 `notion_fetch` 或 WebFetch；它是 MCP resource，不是页面 URL。如果当前客户端无法读取 MCP resource，就使用普通 Markdown 的保守子集：标题、段落、列表、代码块、链接、表格，避免猜测 Notion 专有语法。

## 身份与归因

Notion MCP 的写入会由当前连接的 Notion 用户执行，不像 Proof 那样有 `by: "ai:compound-engineering"` 字段。为了避免审计信息丢失：

- 先用 `notion_fetch {"id":"self"}` 确认连接的 workspace 和用户；失败不阻塞，但要在结果里说明无法确认 Notion 身份。
- 对显著的自动更新，优先在页面末尾追加一条简短的 “AI update” 小节或添加页面级评论，说明本次写入来自 `ce-notion`，包含来源文件路径或上游 skill 名称。
- 不要伪造人工身份，不要把代理身份写成 Notion 用户名。

## 发布本地 Markdown 到 Notion

### 1. 确认来源

如果用户给了文件路径，读取该文件全文。只发布 Markdown。HTML artifact 不直接上传为 HTML；如果用户明确要发布 HTML 结果，先生成 Markdown 摘要副本或让用户选择“保留本地 HTML，只在 Notion 写摘要和链接”。

如果没有明确路径，从最近上下文里找刚生成或刚编辑的 Markdown artifact。仍然不确定时，问用户一个短问题：要发布哪个文件？

发布前做一次安全检查：

- 不上传 token、账号密码、cookie、私钥、内部不可外发凭证。
- Android/Jira/Gerrit 场景下，检查 logcat、截图路径、录屏说明中是否包含用户隐私、车机 VIN、账号、地理位置等敏感信息。
- 不确定是否敏感时，先指出风险并让用户确认。

### 2. 决定 Notion 目标位置

按优先级选择父位置：

1. 用户明确给出的 Notion 页面 URL、page id、数据库 URL 或 data source id。
2. 当前项目上下文已经约定的 Notion workspace / page / database。
3. 没有目标时，创建 private standalone page。

如果目标是数据库：

- 必须先用 `notion_fetch` 读取数据库或 data source schema。
- 使用返回的 `<data-source url="collection://...">` 作为 `data_source_id`。
- 用 schema 中真实 title property 名称设置标题；不要猜 `title` 一定存在。

### 3. 创建页面

使用 `notion_create_pages`。

普通页面：

```json
{
  "pages": [
    {
      "properties": {"title": "Plan: <title>"},
      "content": "<markdown body without duplicating the title>"
    }
  ]
}
```

父页面下创建：

```json
{
  "parent": {"page_id": "<parent-page-id>"},
  "pages": [
    {
      "properties": {"title": "Plan: <title>"},
      "content": "<markdown body>"
    }
  ]
}
```

数据库 / data source 下创建：

```json
{
  "parent": {"data_source_id": "<collection-id>"},
  "pages": [
    {
      "properties": {"<title property>": "Plan: <title>", "Status": "Draft"},
      "content": "<markdown body>"
    }
  ]
}
```

不要把页面标题重复放在 content 顶部；Notion 会根据 properties 显示页面标题。若源 Markdown 的第一行是 H1，可把它用作页面 title，并从 content 中去掉这一行。

### 4. 返回结果

输出 Notion 页面标题、URL 或 page id，以及来源文件路径。明确说明：

- 本地文件仍然是 canonical。
- Notion 页面是发布副本，不会自动同步回本地。
- 如果用户想把 Notion 上的评论或修改拉回本地，需要显式执行 pull-to-local。

## 读取 Notion 页面

当用户给出 Notion URL 或 page id：

1. 用 `notion_fetch` 读取页面；需要评论上下文时设置 `include_discussions: true`。
2. 如果用户只是要概览，给出短摘要、关键 sections、未解决评论数量。
3. 如果用户要求同步/修改，先说明将要修改的范围，再使用对应的更新工具。

不要把长页面全文直接贴回聊天，除非用户明确要求。优先给摘要、目录、关键引用和下一步建议。

## 评论与讨论

读取评论：

- 用 `notion_fetch` 加 `include_discussions: true` 查看 discussion anchor。
- 用 `notion_get_comments` 获取完整 discussion。默认不读 resolved；用户要求审计历史时再带 `include_resolved: true`。

添加评论：

- 页面级评论：`notion_create_comment` 只传 `page_id` 和 `markdown`。
- 锚定内容评论：使用 `selection_with_ellipsis`，格式为开头约 10 字 + `...` + 结尾约 10 字。
- 回复已有 discussion：传 `discussion_id`。

评论内容使用 Notion-flavored Markdown 的 inline 能力。不要在评论里使用大段 block-level Markdown；Notion 评论更适合简短、可定位的讨论。

## 更新 Notion 页面

默认选择最小可行更新，不要整页替换：

1. **追加更新**：用 `notion_update_page` 的 `insert_content`，位置默认末尾。适合添加验证结果、Jira 更新、Gerrit 链接、复盘补充。
2. **局部替换**：先 `notion_fetch` 页面，找到精确 `old_str`，再用 `update_content`。适合修正文案、替换一节、更新状态说明。
3. **属性更新**：数据库页面先 fetch schema，再用 `update_properties`。日期、checkbox、number、place 等类型必须按工具 schema 格式传。
4. **整页替换**：只在用户明确要求重写整页，或局部更新无法表达时才用 `replace_content`。

使用 `replace_content` 或 `update_content` 时，如果工具提示会删除 child page 或 database，不要自动设置 `allow_deleting_content: true`。先把将被删除的内容列给用户，得到确认后才继续。

## 从 Notion 拉回本地

这是独立动作。只有用户明确要求“把 Notion 当前内容写回本地”时才执行。

流程：

1. 用 `notion_fetch` 读取页面 Markdown。
2. 确认目标本地路径。若路径已存在且用户没有明确要求覆盖，先询问。
3. 原子写入：先写同目录临时文件，再 `mv` 到目标路径。

```bash
TMP="${LOCAL}.notion-sync.$$"
printf "%s" "$MARKDOWN" > "$TMP" && mv "$TMP" "$LOCAL"
```

写入后报告目标路径和 Notion 页面来源。不要把拉回动作与发布动作混在一次隐式流程里。

## 搜索 Notion

当用户要查找背景、历史方案、会议纪要或知识库内容：

- 用 `notion_search`，一次查询一个主题。
- 控制 `page_size`，默认 5-10 条；需要深挖时再扩大。
- 找到候选页面后，用 `notion_fetch` 读取最相关页面全文。
- 汇总时保留 Notion 页面标题和 URL / id，方便用户回查。

Android 工作流中，常见查询包括 Jira 需求背景、历史缺陷复盘、模块方案、车机验证记录、Gerrit 合入说明、自动化测试结论。

## 数据库和视图

只有当用户明确要把内容放入 Notion database，或要创建任务/项目/验证记录视图时，才使用 database 能力。

- 创建数据库：`notion_create_database`，优先使用用户给出的 schema；没有 schema 时先问清楚字段。
- 写入数据库页面：先 `notion_fetch` database，拿到 data source 和 property schema，再 `notion_create_pages`。
- 创建视图：先 fetch database / data source，再用 `notion_create_view`。不要凭名字猜 `data_source_id`。

## 上游 skill 交接约定

`ce-brainstorm`、`ce-plan`、`ce-ideate`、`ce-explain` 交给 `ce-notion` 时，传入：

- **source file**：本地 Markdown artifact 绝对路径
- **doc title**：例如 `Plan: <title>`、`Ideation: <topic>`、`Explainer: <subject>`
- **target**：可选 Notion parent page、database、data source 或 workspace 约定
- **context**：上游 skill 名称、artifact readiness、Jira/Gerrit 相关编号（如有）

`ce-notion` 创建页面并返回 URL / page id。上游本地 artifact 不变，菜单状态不需要因为 Notion 发布而重新计算。

## 失败处理

- Notion MCP 不可用：说明当前会话没有 Notion 能力，保留本地文件路径，并建议用户在有 Notion MCP 的会话中重试。
- Markdown 转换失败：退回普通 Markdown 子集，或让用户选择只发布摘要。
- 创建或更新失败：重试一次；仍失败时报告失败原因和本地 artifact 路径。
- 数据库 schema 不匹配：不要猜字段；展示可用字段并询问映射。
- 权限不足：说明当前 Notion 用户没有该页面 / 数据库权限，要求用户换目标位置或授权。

## 输出格式

发布成功时：

```text
Published to Notion: <title>
Notion: <url or page id>
Source: <absolute local markdown path>

Local file remains canonical; Notion will not sync back unless you ask.
```

更新成功时：

```text
Updated Notion: <title or page id>
Change: <brief description>
```

读取成功时：

```text
Notion page: <title>
Summary:
- ...

Open questions / comments:
- ...
```

不要自动创建 Jira、Gerrit、commit 或 PR。`ce-notion` 只处理 Notion 文档层。
