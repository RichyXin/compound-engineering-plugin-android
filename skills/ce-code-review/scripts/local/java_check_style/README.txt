1. diff-checkstyle.jar

https://github.com/yangziwen/diff-checkstyle

2. google_checks.xml

2b7b0c2
https://github.com/checkstyle/checkstyle/blob/master/src/main/resources/google_checks.xml

Why keep this file?

The google_checks.xml doesn't be used to check code style, it's used to compare the
MegaOS modification.

3. megaos-java-checks.xml

MegaOS modified version based on google_checks.xml to satisify MegaOS platform code
review demand.

4. diff-checkstyle.sh

Scripts to execute the diff checkstyle for specific git directory.

Two modes:
  -n head_depth   检查最近 N 次提交（HEAD~(N)..HEAD）的新增/修改代码（仅检查 diff 行）
  -m              检查当前工作区（含暂存区）未提交修改的 Java 文件；因 diff-checkstyle
                  不支持 working tree 增量 diff，该模式按完整文件检查

Compatibility:
  The script is compatible with macOS's system Bash 3.2. Do not replace the
  file collection loop with Bash 4+ builtins such as mapfile/readarray.

Examples:

  # 检查最近 3 次提交
  ./diff-checkstyle.sh -n 3 -d /path/to/git/repo

  # 检查当前未提交的修改（staged + unstaged，按完整文件检查）
  ./diff-checkstyle.sh -m -d /path/to/git/repo

Return value:
  0  - no failed checks or no Java files to check
  1  - checkstyle found violations or the checker failed

If you want to silent some rules, use annotation like @SuppressWarnings({"RegexpSinglelineJava"})
