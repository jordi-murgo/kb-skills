#!/usr/bin/env bash
# Builds what copytree cannot carry: one self-pointing link and one correct link.
set -e
mkdir -p .claude/skills
ln -s ../../.claude/skills/save .claude/skills/save
ln -s ../../.agents/skills/wiki-lint .claude/skills/wiki-lint
touch -h -t 200001010000 .claude/skills/wiki-lint
