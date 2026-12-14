# Contributing to read-doc

This repo ships a **Hermes skill**, not a profile guide. Keep `SKILL.md` as the law.

## Maintainer

| Role | GitHub |
| --- | --- |
| Author / primary maintainer | [@Unix-Dev-Ops](https://github.com/Unix-Dev-Ops) (Vituvo) |

## Ground rules

1. **Scope** - Open the active profile guide, refresh its tables from disk, and schedule that refresh. No other profile's guide. No secrets. No host names.
2. **Name is load-bearing** - The skill slug must stay `read-doc` so `/read-doc` keeps working.
3. **One concern per PR.**
4. **Verify** - `SKILL.md` stays valid YAML frontmatter (`name`, `description` starting with `Use when`, `version`, `license`). Description must fit Hermes' short index budget.
5. **No em dashes** in skill prose. Use a hyphen.
6. **Paths** - Write `~/.hermes`, never a home-directory username.

## Workflow

```bash
git clone https://github.com/Unix-Dev-Ops/read-doc.git
cd read-doc
git checkout -b feat/short-description
# edit skills/productivity/read-doc/SKILL.md
git add -A
git commit -m "feat: short description"
git push -u origin HEAD
```
