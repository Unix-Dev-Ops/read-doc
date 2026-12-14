# read-doc

[![Hermes Skill](https://img.shields.io/badge/Hermes-Skill-7c3aed?style=flat-square)](https://github.com/NousResearch/hermes-agent)
[![Category](https://img.shields.io/badge/category-productivity-0ea5e9?style=flat-square)](#install)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)

**Version 1.0.0** - open the guide for the active Hermes profile.

![read-doc hero - the active profile guide](docs/assets/read-doc-hero.png)

## What is in this repo

| File | What it is |
|------|------------|
| `skills/productivity/read-doc/SKILL.md` | The rules. `version: 1.0.0` in frontmatter. |
| `scripts/read-doc-refresh.py` | The refresh script. No model. |
| `docs/assets/read-doc-hero.png` | 1536 x 1024 image above. |

```text
skills/productivity/read-doc/
  SKILL.md
scripts/
  read-doc-refresh.py
docs/assets/
  read-doc-hero.png
```

This repo is the skill plus the refresh script. It does not contain profile guides.

A made-up `/read-doc` looks like this. These are real tables, not a code box, so they render the way the guide does.

**PROFILE: lighthouse**
**DESCRIPTION: A small Hermes profile that writes a nightly report.**

## Plugins

| Plugin | Role | Type |
|---|---|---|
| jot | Notes | Active |
| git-autosave | Git snapshots | **Passive** |

**What each plugin does** (numbers match the table):

1. jot - Saves a short note.
   - example: "Jot: report wrote 12 lines."
2. git-autosave - Snapshots the tree before an edit.
   - example: **Passive**. You do not type a slash.

## Skills

| Skill | When | Command | Load |
|---|---|---|---|
| read-doc | This guide | /read-doc | skill_view(name='read-doc') |
| lighthouse | Write the nightly report | /lighthouse | skill_view(name='lighthouse') |

**What each skill does** (numbers match the table):

1. read-doc - Opens this guide. Does not rewrite it unless you say refresh.
   - example: /read-doc
2. lighthouse - Writes the nightly report.
   - example: /lighthouse

**NOTE:**
- Cron: Active at 5 17 * * *
- Brain: local-model via provider local -> http://127.0.0.1:8000/v1.

## Install

```bash
git clone https://github.com/Unix-Dev-Ops/read-doc.git
mkdir -p ~/.hermes/skills/productivity ~/.hermes/scripts/crons
cp -a read-doc/skills/productivity/read-doc \
  ~/.hermes/skills/productivity/
cp -a read-doc/scripts/read-doc-refresh.py \
  ~/.hermes/scripts/crons/
```

That lands at `~/.hermes/skills/productivity/read-doc/`. Load it by name (`read-doc`). Do not also copy it into a Hermes profile. A second copy stops tracking this tree the day either one is edited.

In a Hermes session:

```text
/reload-skills
/read-doc
```

## What it does

`/read-doc` reads only the active profile guide at `$HERMES_HOME/docs/PROFILE.md`. It does not open another profile's guide. If the file is missing, it says so and stops.

| Command | What it does |
|---------|----------------|
| `/read-doc` | Open this profile's guide. |
| `/read-doc refresh` | Rebuild this profile's Plugins table, Skills table, and Cron and Brain lines. |
| `/read-doc refresh all` | Rebuild the main guide plus every profile. |
| `/read-doc cron enable` | Schedule a refresh for this profile. |
| `/read-doc cron disable` | Remove this profile's refresh. |
| `/read-doc cron enable all` | One fleet job that refreshes every profile. |
| `/read-doc cron disable all` | Remove the fleet job. |
| `/read-doc cron status` | Table of every profile: schedule, last run, result, next run. |

Refresh runs `~/.hermes/scripts/crons/read-doc-refresh.py`. It does not ask a model to rewrite the guide. Cron can only run a script that lives under `~/.hermes/scripts/`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Author

**Vituvo** ([@Unix-Dev-Ops](https://github.com/Unix-Dev-Ops))

## License

[MIT](LICENSE) - Copyright (c) 2026 Vituvo
