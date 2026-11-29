# Repository Workflow

## GitHub Publishing

The user explicitly requests that completed results in this repository be uploaded to GitHub. After verifying a task result, commit and push the task-scoped files to the current branch on `origin` by default.

Stage only files created or changed for the current task. Preserve unrelated modified and untracked files; do not include them in the commit unless they are part of the requested result. Do not submit manuscripts to journals or publish to other services unless separately requested.

# Paper 2 Workspace

The canonical local workspace for paper 2 is D:/wenxian/paper2.
Start with PAPER2_WORKSPACE.md and paper2_workspace/maintenance.md.
The active branch is paper2-stage8-deepening-20261125.
Read paper2_workspace/development_log.md for the migration and subsequent changes.
Preserve the registered review-directory structure and its relative imports when editing.
Use paper2_workspace/local_only for local fulltexts, supplied attachments, historical
worktree variants and inspection caches. Consult its inventories before publishing.
The records in paper2_workspace/catalog.json define categorized entry points.
Update the development log, verify file links and run tools/verify_paper2_workspace.py
after workspace-organization changes.
When editing a manuscript, update the version-specific source and build script together,
then check the rendered PDF and record the resulting version and validation command.
