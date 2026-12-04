<!-- ce-local:start skill=ce-plan id=android-workflow anchor=frontmatter-end lang=zh-CN -->
Android implementation-ready 计划必须列出模块/文件、构建与设备验证矩阵、资源/权限风险和回滚边界。计划正文新增内容用简体中文；前端任务保留对应的浏览器或前端验证，不把 Android 命令硬套到前端。
若任务依赖具体项目、车型、仓库或业务约定，且当前上下文声明了 `CE_PROJECT_CONTEXT_DIR`，读取其 `CONTEXT.md` 和相关最小 reference；计划中区分上下文提供的历史约定与本轮实际证据。
<!-- ce-local:end skill=ce-plan id=android-workflow -->
