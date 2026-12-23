# Git and GitHub command reference and troubleshooting

A practical command reference for day-to-day engineering, pull-request workflows, and recovering from common Git problems. Commands assume a shell with Git installed; GitHub CLI examples require \`gh auth login\`.

> **Safety first:** inspect repository state before changing history. Prefer \`git revert\` for commits already shared with others. Commands such as \`reset --hard\`, \`clean -fd\`, force-push, and branch deletion can permanently discard work. Read the examples and verify the target before running them.

## 1. The mental model

- **Working tree:** files currently checked out and being edited.
- **Index/staging area:** the exact changes prepared for the next commit.
- **Commit:** a snapshot identified by a SHA.
- **Branch:** a movable reference to a commit.
- **Remote:** another repository location, commonly named \`origin\`.
- **Pull request (PR):** a GitHub review and merge workflow; it is not a Git primitive.

Typical flow:

\`\`\`text
edit files -> git add -> git commit -> git push -> open PR -> review/CI -> merge
\`\`\`

## 2. First commands to run in any repository

| Goal | Command |
|---|---|
| Show current branch and working-tree state | \`git status --short --branch\` |
| Show current branch | \`git branch --show-current\` |
| Show local branches | \`git branch -vv\` |
| Show remotes and URLs | \`git remote -v\` |
| Show recent commits | \`git log --oneline --decorate -n 15\` |
| Show graph of all branches | \`git log --oneline --graph --decorate --all -n 30\` |
| Show unstaged changes | \`git diff\` |
| Show staged changes | \`git diff --cached\` |
| Show changed file names | \`git diff --name-only\` |
| Show ignored files | \`git status --ignored --short\` |
| Show a commit | \`git show <commit-sha>\` |
| Find a commit that changed a line | \`git blame -L <start>,<end> -- <file>\` |

Start with \`git status\` before every recovery operation. If the state is unclear, do not run a destructive command.

## 3. Everyday Git commands

### Clone, configure and inspect

\`\`\`bash
# Clone over HTTPS or SSH
git clone https://github.com/ORG/REPO.git
git clone git@github.com:ORG/REPO.git
cd REPO

# Configure identity (usually once per machine)
git config --global user.name "Your Name"
git config --global user.email "you@example.com"

# Inspect configuration and Git version
git config --list --show-origin
git --version
\`\`\`

Use the email associated with your GitHub account if you want commits linked to that account. Do not put access tokens in remote URLs or shell history.

### Branches

\`\`\`bash
git switch main
git switch -c feature/my-change
git branch
git branch -vv
git branch -m old-name new-name
git branch -d feature/my-change
\`\`\`

- \`git switch -c\` creates and checks out a branch.
- \`git branch -d\` refuses to delete an unmerged branch in normal circumstances.
- Use \`git branch -D\` only after confirming that the branch's work is no longer needed.

### Stage and commit

\`\`\`bash
git add <file>
git add -p                 # interactively stage selected hunks
git add -A                 # stage all additions, changes and deletions
git diff --cached          # inspect exactly what will be committed
git commit -m "docs: explain Git recovery commands"
git commit --amend         # amend latest commit; changes its SHA
\`\`\`

Avoid \`git add .\` or \`git add -A\` without checking for secrets, generated files, local configuration and unrelated changes. Never commit credentials, tokens, private keys, kubeconfigs or production data.

### Synchronize with a remote

\`\`\`bash
git fetch origin
git fetch --prune origin
git pull --ff-only
git push -u origin feature/my-change
git push
\`\`\`

- \`fetch\` downloads remote refs without changing the checked-out branch.
- \`pull\` fetches and integrates; \`--ff-only\` refuses to create an unexpected merge commit.
- \`push -u\` publishes a new branch and sets its upstream.
- Fetch before deciding whether local and remote branches have diverged.

### Compare branches and commits

\`\`\`bash
git diff main...HEAD
git log --oneline main..HEAD
git log --oneline HEAD..origin/main
git diff --stat origin/main...HEAD
git merge-base main HEAD
\`\`\`

The three-dot diff shows changes introduced on the topic branch since its merge base with the target branch.

### Stash temporary work

\`\`\`bash
git stash push -m "temporary work before rebase"
git stash list
git stash show -p stash@{0}
git stash apply stash@{0}
git stash pop
\`\`\`

Prefer \`apply\` when uncertain: it keeps the stash until you verify the restored files. \`pop\` applies and then drops the stash if successful. Stashes are local; they are not backups or shared commits.

## 4. Common GitHub CLI commands

Install GitHub CLI (\`gh\`) and authenticate with \`gh auth login\`. Check authentication with \`gh auth status\`.

\`\`\`bash
# Repository and PR overview
gh repo view
gh repo view ORG/REPO --web
gh pr status
gh pr list
gh pr list --state open
gh pr view 123
gh pr view 123 --web

# Create and inspect PRs
gh pr create --base main --head feature/my-change \\
  --title "docs: add Git troubleshooting guide" \\
  --body "Adds common Git commands and recovery procedures."
gh pr diff 123
gh pr checks 123
gh pr review 123 --approve
gh pr review 123 --comment --body "Please clarify the rollback steps."
gh pr merge 123 --squash

# Issues and Actions
gh issue list
gh issue view 42
gh run list
gh run view <run-id>
gh run view <run-id> --log-failed
gh run watch <run-id>
\`\`\`

Review the PR, required checks, merge strategy and repository policy before merging. Do not approve your own PR if organizational policy requires independent review. A PR review command submits a real review.

## 5. Common problems and safe resolutions

### A. \`fatal: not a git repository\`

**Cause:** The current directory is not inside a Git working tree, or the repository was not cloned/initialized.

\`\`\`bash
pwd
ls -la
cd /path/to/repository
git status
\`\`\`

If this is a new project, initialize intentionally with \`git init\`; do not initialize a random parent directory.

### B. \`nothing to commit, working tree clean\`

**Cause:** No tracked changes exist, changes were already committed, or the file is ignored/untracked elsewhere.

\`\`\`bash
git status --short
git diff
git diff --cached
git check-ignore -v <file>
git ls-files <file>
\`\`\`

If the file is intentionally ignored, understand why before using \`git add -f\`. Do not force-add secrets or build output.

### C. \`remote: Repository not found\` / authentication failed

Check the remote and authentication method:

\`\`\`bash
git remote -v
gh auth status
ssh -T git@github.com
\`\`\`

For HTTPS, use Git Credential Manager or GitHub CLI authentication; GitHub does not accept account passwords for Git operations. For SSH, confirm the public key is added to the correct GitHub account and that the remote uses the expected SSH URL. Confirm the repository exists and your account has access. Never paste a PAT into a command, ticket or chat.

### D. \`src refspec <branch> does not match any\`

**Common causes:** branch name is wrong, no commit exists yet, or the branch has not been created.

\`\`\`bash
git branch --show-current
git status
git log -1 --oneline
git switch -c feature/my-change
# After making and committing changes:
git push -u origin feature/my-change
\`\`\`

A branch with no commit cannot be pushed as a normal branch. Verify spelling and current branch before pushing.

### E. Push rejected: \`non-fast-forward\`

**Cause:** the remote branch has commits not present locally.

\`\`\`bash
git fetch origin
git status -sb
git log --oneline --graph --decorate --left-right HEAD...origin/<branch>
# If it is safe to replay your local commits on the updated remote:
git rebase origin/<branch>
# Resolve any conflicts, then:
git push
\`\`\`

Do not immediately force-push. If this is a shared branch, coordinate with collaborators. If history was intentionally rewritten, use \`--force-with-lease\` only after checking the remote state and confirming that overwriting the remote commits is intended.

### F. Local and remote branches have diverged

Inspect both sides first:

\`\`\`bash
git fetch origin
git status -sb
git log --oneline --graph --decorate --left-right HEAD...@{upstream}
\`\`\`

Choose one integration strategy deliberately:

\`\`\`bash
# Replay local commits on top of upstream (often suitable for a private topic branch)
git rebase @{upstream}

# Or create a merge commit (often suitable when preserving shared branch topology)
git merge @{upstream}
\`\`\`

Do not configure a global pull strategy just to silence the message without understanding your team's workflow.

### G. Merge or rebase conflict

**Cause:** both sides changed overlapping lines or Git cannot safely combine file changes.

\`\`\`bash
git status
# Open each conflicted file; resolve conflict markers and retain the intended content.
git diff
git add <resolved-file>
\`\`\`

Then continue the operation that is in progress:

\`\`\`bash
git merge --continue
git rebase --continue
\`\`\`

Use the applicable command only. To abandon the operation and return to its pre-operation state:

\`\`\`bash
git merge --abort
git rebase --abort
\`\`\`

Do not blindly choose “ours” or “theirs”; their meaning differs between merge and rebase contexts. Run tests and inspect the final diff after resolving.

### H. Accidentally committed to the wrong branch

If the commit is local and has not been pushed, preserve it on a new branch first:

\`\`\`bash
git branch rescue/my-work
git switch <correct-branch>
git cherry-pick <commit-sha>
\`\`\`

Verify the new branch and tests before deciding whether to remove the accidental commit from the original branch. If already pushed or shared, coordinate before rewriting history; a revert may be safer.

### I. Undo changes: choose the right command

| Situation | Safer approach | Effect |
|---|---|---|
| Discard unstaged edits to one file | \`git restore -- <file>\` | Permanently discards those edits |
| Unstage a file, keep edits | \`git restore --staged -- <file>\` | Removes it from index |
| Undo a local commit, keep changes staged | \`git reset --soft HEAD~1\` | Moves branch pointer; keeps index |
| Undo a local commit, keep changes unstaged | \`git reset HEAD~1\` | Moves branch pointer; keeps working-tree edits |
| Undo a shared commit | \`git revert <commit-sha>\` | Creates a new inverse commit |

Before \`restore\` or \`reset\`, inspect \`git status\` and \`git diff\`. Avoid \`git reset --hard\` unless you explicitly intend to discard all affected staged and working-tree changes. For shared history, prefer \`revert\` rather than reset plus force-push.

### J. Accidentally staged a secret or sensitive file

If it has **not** been committed:

\`\`\`bash
git restore --staged -- <secret-file>
# Add a suitable ignore rule, then verify:
git status --short
\`\`\`

If it was committed or pushed, removing it in a later commit does not erase it from history. Revoke/rotate the exposed credential immediately, notify the appropriate security owner, and follow the organization's history-cleanup procedure. Do not attempt ad-hoc history rewriting on a shared repository.

### K. Cherry-pick conflict or duplicate commit

\`\`\`bash
git status
# Resolve files, then:
git add <resolved-file>
git cherry-pick --continue

# Or abandon the cherry-pick:
git cherry-pick --abort
\`\`\`

If Git reports an empty cherry-pick, inspect whether the change is already present before using \`git cherry-pick --skip\`.

### L. Detached HEAD

**Cause:** a commit or tag was checked out directly rather than a branch.

\`\`\`bash
git status
git switch -c rescue/my-work
\`\`\`

Create a branch before making further commits if you want to keep work made in detached HEAD state. Otherwise, switching away may make those commits difficult to find later.

### M. File is missing from commit or PR

Check whether it is ignored, staged, or included in the branch diff:

\`\`\`bash
git status --short
git check-ignore -v <file>
git ls-files <file>
git diff --name-only origin/main...HEAD
git diff --cached --name-only
\`\`\`

Add the intended file, commit it, and push the same PR branch. Check case sensitivity in file paths; Linux CI is case-sensitive even if a local filesystem is not.

### N. Line-ending changes (\`LF\` vs \`CRLF\`)

Use a repository-level \`.gitattributes\` policy where appropriate. Inspect before normalizing:

\`\`\`bash
git config --get core.autocrlf
git check-attr -a -- <file>
git diff --ignore-space-at-eol
\`\`\`

Avoid running \`git add --renormalize .\` casually on a large repository; review the resulting diff and coordinate a normalization commit.

### O. Large file rejected / Git LFS issue

GitHub enforces file-size limits for ordinary Git objects. For suitable large binary assets, use Git LFS:

\`\`\`bash
git lfs install
git lfs track "*.psd"
git add .gitattributes <large-file>
git lfs ls-files
\`\`\`

Check whether LFS is enabled and permitted for the repository. Do not use LFS as a place to store secrets, generated build artifacts or arbitrary datasets without an agreed retention policy.

### P. Submodule appears empty or points to an unexpected commit

\`\`\`bash
git submodule status
git submodule update --init --recursive
git -C <submodule-path> status
\`\`\`

A submodule records a specific commit pointer, not “the latest” commit on its default branch. Update the pointer intentionally and commit the parent repository change.

### Q. GitHub Actions fails although local Git commands work

Inspect the exact failed run and logs:

\`\`\`bash
gh run list --workflow <workflow-file>
gh run view <run-id> --log-failed
\`\`\`

Common causes include missing repository/environment secrets, insufficient token permissions, branch protection, unpinned or unavailable actions, case-sensitive paths, different tool versions, and workflow filters that exclude the branch. Diagnose the failing step; do not broaden token permissions or expose secrets as a quick fix.

## 6. A safe feature-branch and pull-request workflow

\`\`\`bash
# 1. Start from an updated target branch
git switch main
git fetch origin
git pull --ff-only

# 2. Create a focused branch
git switch -c docs/my-topic

# 3. Make changes and inspect
git status --short
git diff
git diff --check

# 4. Stage only intended files and inspect staged content
git add docs/path/to/file.md
git diff --cached

# 5. Commit and publish
git commit -m "docs: add my topic"
git push -u origin docs/my-topic

# 6. Open and inspect the PR
gh pr create --base main --head docs/my-topic
gh pr checks
gh pr diff
\`\`\`

After review feedback, make another focused commit or amend only when appropriate for the team's workflow. Push updates to the same branch; GitHub updates the existing PR automatically.

## 7. Recovery checklist before destructive operations

1. Run \`git status --short --branch\`.
2. Inspect \`git diff\` and \`git diff --cached\`.
3. Identify whether the commit is local, pushed, or shared.
4. If work matters, create a rescue branch: \`git branch rescue/before-recovery\`.
5. Prefer reversible operations: stash, cherry-pick, or revert.
6. Avoid \`reset --hard\`, \`clean -fd\`, and force-push until the target and consequences are clear.
7. Re-run tests, inspect the final diff, and verify the remote/PR state.

## 8. Quick interview prompts

- **Fetch vs pull?** Fetch downloads remote refs; pull fetches and integrates into the current branch.
- **Merge vs rebase?** Merge preserves branch topology and may create a merge commit; rebase replays commits onto a new base and changes their SHAs.
- **Reset vs revert?** Reset moves a branch pointer and is primarily for local history; revert adds a new commit that reverses an earlier change.
- **Why \`--force-with-lease\` instead of \`--force\`?** It checks that the remote ref is still at the value the local repository expects, reducing the chance of overwriting someone else's new work. It is still a history rewrite and must be coordinated.
- **What is the index?** The staging area that defines the next commit's content.
- **Why use a PR?** Review, automated checks, traceability, controlled integration and policy enforcement.

## 9. Official references

- [Git documentation](https://git-scm.com/docs)
- [Git book: Getting started](https://git-scm.com/book/en/v2/Getting-Started-About-Version-Control)
- [GitHub CLI manual](https://cli.github.com/manual/)
- [GitHub: About pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests)
- [GitHub: Troubleshooting connectivity](https://docs.github.com/en/get-started/using-github/troubleshooting-connectivity-problems)
- [GitHub: Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

---

**Operational principle:** inspect first, preserve work, choose the least destructive recovery, then verify the resulting history and working tree.
