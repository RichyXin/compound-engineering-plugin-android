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

Run with Bash, Python 3, Git and Java. Select the exact inputs:
  -m                 working-tree contents vs HEAD, including untracked, non-ignored Java
  --staged           index contents vs HEAD (including the first commit)
  --range BASE TIP   exact committed snapshots; use EMPTY for the first commit's parent
  -n N               shorthand for --range HEAD~N HEAD

Pass -d <repo> and optionally -- <literal repo-relative paths> to restrict the group.
--config <xml> selects a project Checkstyle config; supporting XML resolves beside it.
All modes scan changed Java lines with the diff checker. The checker sees temporary
before/after files, so unstaged edits cannot replace a staged or committed version.
Exit 0 prints PASS for a checked range or SKIP for no changed Java files.
Violations, invalid revisions or checker errors return nonzero.
