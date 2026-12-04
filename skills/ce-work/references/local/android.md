<!-- ce-local:start skill=ce-work id=android-workflow anchor=frontmatter-end lang=zh-CN -->
执行 Android 计划时同时落实构建、安装、ADB/真机验证、Jira 证据和 Gerrit 前质量检查。涉及 UI、资源、系统应用或设备行为的改动，没有可复现验证证据就不能标记完成；提交和推送分别交给对应 skill。
若计划指向具体项目或业务，且当前上下文声明了 `CE_PROJECT_CONTEXT_DIR`，先读取其 `CONTEXT.md` 并按计划选择最小 reference；上下文只提供候选约定，不能替代当前仓库 instructions 或现场证据。
<!-- ce-local:end skill=ce-work id=android-workflow -->
