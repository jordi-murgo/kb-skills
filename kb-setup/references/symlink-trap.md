# The self-referential symlink trap

Running that `ln -s` from inside `.agents/skills/` instead of the repo root
produces `.agents/skills/wiki -> ../../.agents/skills/wiki` — a link pointing at
itself. `ls` reports "Too many levels of symbolic links", and the skill silently
never loads. Fifteen skills sat broken in this repo for weeks this way.

Always verify resolution after creating links. A symlink that exists is not a
symlink that works.
