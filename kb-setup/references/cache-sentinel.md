# `.cache/` sentinel and ignore policy

Create this directory before any skill builds an index, mirror, scan state, or
report. It is an entirely disposable local cache, but its **ignore policy** must
travel with the vault:

```bash
mkdir -p .cache
cat > .cache/.gitignore <<'EOF'
# Derived vault state is local and may be deleted at any time.
# Keep only this sentinel tracked; ignore caches, indexes, mirrors, logs and PID files.
*
!.gitignore
EOF
```

Do **not** ignore `.cache/` outright in the root `.gitignore`: Git then
will not descend into the directory, so it cannot track the sentinel. If an
older vault has that rule, replace it with:

```gitignore
.cache/*
!.cache/.gitignore
```

Prove both halves before committing:

```bash
git check-ignore -q --no-index .cache/index.db
! git check-ignore -q --no-index .cache/.gitignore
```
