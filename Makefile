# SPDX-License-Identifier: GPL-3.0-or-later
#
# Setting up the repository for the coding agent you work on it with.

.PHONY: claude-skills

# The repository's skills are in .agents/skills; Claude Code looks for them
# in .claude/skills (git-ignored).
claude-skills:
	@if [ -e .claude/skills ] && [ ! -L .claude/skills ]; then \
		echo ".claude/skills exists and isn't a link: move it away first" >&2; exit 1; \
	fi
	mkdir -p .claude
	ln -sfn ../.agents/skills .claude/skills
