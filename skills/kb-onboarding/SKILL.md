---
name: kb-onboarding
description: >
  Build and keep fresh a role's onboarding path: a reading order over the vault's
  consolidated pages (prerequisites first) plus the gaps that block it. Triggers
  on: "onboarding path", "onboard a new developer", "what should a new team
  member read", "check the onboarding path", "kb-onboarding", "camino de
  onboarding". Not for writing knowledge (use `save` or `wiki-consolidate`).
argument-hint: "roles | path <role> | check [role]"
allowed-tools: Read Write Edit Bash Grep Glob
---

# kb-onboarding — role reading paths from consolidated knowledge

```bash
S=.agents/skills/kb-onboarding/scripts/onboarding-path.py
python3 $S roles                    # configured roles (JSON)
python3 $S path <role>              # steps + gaps (JSON)
python3 $S path <role> --markdown   # draft page body on stdout
python3 $S check [<role>]           # freshness gate; all wiki/onboarding/ pages if no role
```

Exit: 0 ok/fresh, 1 stale, 2 error (vault, config). The script never writes files.

## Contract

- **Roles**: only `kb-config.yaml` `onboarding.roles.<role>` with `paths`
  (wiki-relative, must exist) and/or `tags`; in scope = under a path OR a tag.
  A missing section, role or path stops naming the key.
- **Step** = in-scope page with `verification: supported` and `maturity`
  developing|mature|evergreen. `.raw/` and the provisional ledger are never read;
  navigation pages, `wiki/onboarding/` and person entities are never in scope.
- **Order**: a step follows the in-scope steps it links to. Ties: smallest
  wiki-relative path first. Cycle: when every remaining step waits on another,
  break it from inside the cycle — among the steps whose unplaced prerequisites
  all sit in the same cycle, the smallest path goes next, flagged `cycle: true`
  with its `deferred` prerequisites. A step that only waits on a cycle is never
  hoisted before it.
- **Gaps**: in-scope pages that are not eligible (`seed`, `unreviewed`,
  `disputed`, missing field) and in-scope wikilinks to absent pages
  (`missing_page`), each with `linked_from`.
- **Links** resolve like wiki-lint (case-sensitive stem or path; `|alias`,
  `#heading` ignored).
- **Fresh** = every wikilink in the page resolves to an existing, eligible page
  whose `updated` is not after the page's own `updated` (bare date = end of day UTC).

## Write the page

1. Run `path <role> --markdown`. Keep its steps and order; anything you add
   about a step comes from that page only.
2. Write `wiki/onboarding/<role>.md` with the frontmatter of
   `wiki-markdown/references/frontmatter.md`: `type: meta` (the page is about the
   wiki itself), `title: "Onboarding path: <role>"`, tags `onboarding` and the
   role, `maturity: developing`, `verification: unreviewed`, `created`/`updated` today.
   If `layout.type_folders` is configured, `meta` must allow `onboarding`.
3. Every wikilink in the page is a citation `check` verifies: link steps only,
   also in `related`/`sources`. Gaps stay backticked paths, never wikilinks.
4. Update `wiki/index.md`, `wiki/log.md` and `wiki/hot.md` as `save` does.
5. `check <role>` must exit 0. On exit 1: re-run `path`, rewrite, bump `updated`.

## Rules

- Never list people: no names, owners, mentors or contacts. Roles and pages only.
- A gap is not a step, however important it looks. Offer to file gaps with
  `wiki-issues` (push flow, section `vault-content`), one per page or missing
  target; the fix is consolidation (`wiki-consolidate`), not this skill.
