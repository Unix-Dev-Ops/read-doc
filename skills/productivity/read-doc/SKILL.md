---
name: read-doc
description: "Use when /read-doc or the user asks for this profile's guide. Read only $HERMES_HOME/docs/PROFILE.md."
version: 1.0.0
author: Vituvo
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [docs, profile, guide]
    category: productivity
---

# read-doc

Open the guide for the **active** Hermes profile only.

## Path

`$HERMES_HOME/docs/PROFILE.md`

HERMES_HOME is this session's profile home. Do not hardcode `~/.hermes` or another profile under `profiles/`.

## Steps

1. Resolve HERMES_HOME from the environment.
2. Check if `docs/PROFILE.md` exists.
3. If the file is missing:
   - Resolve HERMES_HOME to the `~/.hermes` relative path (e.g., `~/.hermes/profiles/<profile>`)
   - Show: "Guide file not found at ~/.hermes/profiles/<profile>/docs/PROFILE.md. Creating it now..." (replace `<profile>` with the actual profile name)
   - Run the refresh script to create it: `python3 ~/.hermes/scripts/crons/read-doc-refresh.py --profile <name> --verbose`
   - Read and present the newly created file.
4. If the file exists:
   - `read_file` that `docs/PROFILE.md` path.
   - Present the guide. Do not summarize away the command tables unless the user asks for a short version.

## Commands

`/read-doc commands` shows only the COMMANDS section from the current profile's PROFILE.md.

1. Resolve HERMES_HOME from the environment.
2. Read `docs/PROFILE.md`.
3. Extract the section starting with `**COMMANDS:**` and display only that section.
4. Do not show any other sections (Plugins, Skills, NOTE, etc.).

## Never

- Do not read `~/.hermes/profiles/<other>/docs/PROFILE.md`.
- Do not search other profiles for a guide.

## Refresh

`/read-doc refresh` and `/read-doc refresh all` do not explore. Run one script and stop. Do not read plugin trees. Do not call `write_file` on PROFILE.md. Do not call `execute_code`. No model rebuild.

Script: `~/.hermes/scripts/crons/read-doc-refresh.py`

- This profile only: `python3 ~/.hermes/scripts/crons/read-doc-refresh.py --profile <name> --verbose`
- Main plus every profile: `python3 ~/.hermes/scripts/crons/read-doc-refresh.py --all --verbose`

`<name>` is `main` when HERMES_HOME is `~/.hermes`. Otherwise it is the profile directory name.

Paste the script stdout. If the exit code is not 0, paste stderr and stop. Do not retry by hand.

The script rewrites the Plugins table, the Skills table, and the existing Cron and Brain lines. It does not touch "What this is". It does not write a `~/.bash_aliases` line. It creates a missing PROFILE.md from scratch if one does not exist. The script verifies that each file was actually created on disk before counting it as successful, preventing silent failures from being reported as successful creations.

**Output format (verbose mode, single profile):**

The script outputs one of three messages for single profile refresh:

```
Guide status:
- Verified `~/.hermes/profiles/<profile>/docs/PROFILE.md` is current

Result: 1 guide already current.
```

Or if the file was updated:

```
Guide status:
- Updated `~/.hermes/profiles/<profile>/docs/PROFILE.md`

Result: 1 guide updated successfully.
```

Or if the file was created:

```
Guide status:
- Created `~/.hermes/profiles/<profile>/docs/PROFILE.md`

Result: 1 guide created successfully.
```

Paths are always shown relative to `~/.hermes`, never as full absolute paths.

**Output format (verbose mode, --all):**

When running with `--all --verbose`, the script outputs a summary instead of per-file messages:

```
All N PROFILE.md guides created successfully.

- `~/.hermes/docs/PROFILE.md`
- `~/.hermes/profiles/<profile>/docs/PROFILE.md`
...

Result: N guides created successfully.
```

Or if no changes are needed:

```
All N PROFILE.md guides are current. No updates needed.

- `~/.hermes/docs/PROFILE.md`
- `~/.hermes/profiles/<profile>/docs/PROFILE.md`
...
```

Or if files were updated:

```
All N PROFILE.md guides updated successfully.

- `~/.hermes/docs/PROFILE.md`
- `~/.hermes/profiles/<profile>/docs/PROFILE.md`
...

Result: N guides updated successfully.
```

**Output format (verbose mode):**

# Profile Documentation Refresh

Refreshing PROFILE.md guides across all profiles. The script rebuilds Skills, Plugins, and Brain sections from config.yaml and plugin metadata.

**Files written:**
- `~/.hermes/docs/PROFILE.md`
- `~/.hermes/profiles/<profile>/docs/PROFILE.md`
- ...

**Result:** N guides updated successfully.

If no changes are needed:

# Profile Documentation Refresh

All N PROFILE.md guides are current. No updates needed.

**Checked:**
- `~/.hermes/docs/PROFILE.md`
- `~/.hermes/profiles/<profile>/docs/PROFILE.md`
- ...

**Important**: The Plugins section must come BEFORE the Skills section in the output.

### Plugins

Pull the plugin list from that profile's `config.yaml` under `plugins.enabled` and `plugins.disabled`. For each plugin, read its `plugin.yaml` if it exists. Use the `description` field for the Role column. Add a Type column: if the plugin is passive (no slash command, runs on its own), mark it as `**Passive**`; otherwise mark it as `Active`. Add a Status column: `Enabled` for plugins in `plugins.enabled`, `Disabled` for plugins in `plugins.disabled`.

Order the table: enabled plugins first (sorted A-Z), then disabled plugins (sorted A-Z).

Split the explanations into two sections:
- **What each ENABLED plugin does** (numbers match the table): list enabled plugins in the same order as the table
- **What each DISABLED plugin does** (numbers match the table): list disabled plugins in the same order as the table

### Skills

Pull the skill list from three sources:
1. That profile's `skills/` folder.
2. Any shared skill dirs named in that profile's `config.yaml` under `skills.external_dirs`.
3. Skills Hermes always ships (bundled).

For each skill, read its `SKILL.md`. Use the `name` field for the Skill column. Use the `description` field for the When column. If the skill has a slash command, put it in the Command column. If not, put `(none)`. The Load column is always `skill_view(name='<skill-name>')`.

### Brain line

Read `model.default`, `model.provider`, and `model.base_url` from that profile's `config.yaml`. Write the Brain line as:

```
Brain: <model.default> via provider <model.provider> -> <model.base_url>.
```

### NOTE section

Add a section header `**NOTE:**` followed by the Cron status line, the Brain line, and the no-sudo rule:

```
**NOTE:**
- Cron: <status>
- Brain: <model.default> via provider <model.provider> -> <model.base_url>.
- No sudo, package installs, or tree moves without a yes in that turn.

**COMMANDS:**
- Type `/read-doc` anytime to reopen this file.
- Type `/read-doc refresh` to rebuild the Skills and Plugins sections for this profile only.
- Type `/read-doc refresh all` to rebuild main plus every profile under ~/.hermes/profiles/.
- Type `/read-doc cron enable` to enable a nightly refresh for this profile.
- Type `/read-doc cron disable` to disable the nightly refresh for this profile.
- Type `/read-doc cron enable all` to enable nightly refresh for all profiles.
- Type `/read-doc cron disable all` to disable nightly refresh for all profiles.
- Type `/read-doc cron status` to show the cron status of all profiles.
```

**Cron status line format:**
- If cron is enabled: `- Cron: Active at <time>`
- If cron is disabled: `- Cron: Inactive`

**How to determine cron status:**
1. Check if a cron job named `read-doc-refresh` exists for this profile: `hermes cron list | grep "read-doc-refresh"`
2. If found and enabled: extract the schedule time and the last run result from the job. Do not show a model. Result is `OK` or `Failed`.
3. If found but paused/disabled: show as Inactive
4. If not found, check if the fleet-wide job `read-doc-refresh-all` exists in the default profile: `hermes -p default cron list | grep "read-doc-refresh-all"`
5. If the fleet-wide job exists and is enabled: show this profile as Active (the fleet-wide job refreshes all profiles)
6. If not found: show as Inactive

### Cron status command

`/read-doc cron status` shows the cron status of all profiles.

**Output format:**

```
**CRON STATUS**

Summary: <N> profiles active, <M> profiles inactive

| Profile | Status | Schedule | Last Run | Result | Next Run |
|---------|--------|----------|----------|--------|----------|
| <current-profile> | <status> | <schedule> | <last-run> | <OK, Failed, or -> | <next-run> |
| <other-profiles-alphabetically> | <status> | <schedule> | <last-run> | <OK, Failed, or -> | <next-run> |

Status: <summary>
<If current profile is active:>
To disable cron for this profile: `/read-doc cron disable`
To enable cron for all profiles: `/read-doc cron enable all`
To enable cron for specific profiles: `/read-doc cron enable <profile-name>`
<If current profile is inactive:>
To enable cron for this profile: `/read-doc cron enable`
To enable cron for all profiles: `/read-doc cron enable all`
To enable cron for specific profiles: `/read-doc cron enable <profile-name>`
```

**Important:** Do not add extra sections beyond what is specified in the output format. Only show the summary line, the table, and the appropriate status/enable/disable commands based on the current state. Do not add fleet-wide job details or any other information not in the spec.

**Status values:**
- If enabled: `Active`
- If disabled: `Inactive`

**Schedule/Last Run/Result/Next Run:**
- If enabled: show the actual values from the cron job.
- If disabled: show `-` for all fields.
- Do not show a model column.
- Result is `OK` when the last run succeeded, `Failed` when it did not, and `-` when there has been no run.
- Write Last Run and Next Run as `Dec 14, 2026 @ 5:05 P.M.` Never show an ISO timestamp, seconds, or a timezone offset. Month is a 3-letter abbreviation. Day and hour have no leading zero. Use `A.M.` or `P.M.`

### Cron enable/disable implementation

**`/read-doc cron enable`** (single profile):
1. Check if a cron job named `read-doc-refresh` exists: `hermes cron list | grep "read-doc-refresh"`
2. If found (already active), show the status table and ask if they want to modify it:
   ```
   **Status:** This profile already has an active read-doc refresh cron job.
   
   Would you like to modify the schedule?
   Yes
   No
   ```
   - If "Yes": Ask for the new schedule using the clarify tool, then update the cron job. Do not ask for a model.
   - If "No": Show the status table and stop
3. If not found, continue with the enable flow. Do not ask for a model. Do not read provider_models_cache.json.
   - Ask the user for the schedule frequency using the clarify tool:
     - Frequency: show "Daily" and "Weekly" options
   - If "Daily": ask for the schedule time using the clarify tool:
     - Schedule: show common cron expressions (3am, 2am, 4am) plus "Other (specify)" for free-text input
   - If "Weekly": ask for the day of the week using the clarify tool:
     - Day: show Sunday, Monday, Tuesday, Wednesday, Thursday, Friday, Saturday
   - Then ask for the time for that specific day using the clarify tool:
     - Schedule: show common cron expressions (3am, 2am, 4am) plus "Other (specify)" for free-text input
   - Verify the cron expression is valid (5 fields: minute hour day month weekday)
   - Create it: `hermes cron create "<schedule>" --name "read-doc-refresh" --script "crons/read-doc-refresh.py" --no-agent "python3 ~/.hermes/scripts/crons/read-doc-refresh.py --profile <profile>"`
   - Show the cron status table (same output as `/read-doc cron status`)

**`/read-doc cron disable`** (single profile):
1. Check if a cron job named `read-doc-refresh` exists: `hermes cron list | grep "read-doc-refresh"`
2. If found, remove it: `hermes cron remove read-doc-refresh`
3. Confirm to the user that cron is disabled for this profile
4. If not found, check if the fleet-wide cron job `read-doc-refresh-all` exists in the default profile: `hermes -p default cron list | grep "read-doc-refresh-all"`
5. If the fleet-wide job exists, show the status message in the chat reply with proper markdown formatting, then ask if they want to disable it using the clarify tool:
   
   Chat reply:
   ```
   **Status:** <N> active, <M> inactive
   The fleet-wide cron job is active - this one cron updates each profile's document stored at:
   - `~/.hermes/docs/PROFILE.md`
   - `~/.hermes/profiles/<profile-name>/docs/PROFILE.md`
   
   If you want to disable the cron for this profile, then the fleet-wide cron job will be disabled. Once it is disabled, you can enable the cron job for individual profiles with `/read-doc cron enable <profile-name>`
   ```
   
   Then use the clarify tool with a simple question:
   ```
   Would you like to disable the fleet-wide cron job now?
   Yes
   No
   ```
6. If they choose "Yes", remove the fleet-wide job: `hermes -p default cron remove read-doc-refresh-all`
7. If they choose "No", remove the fleet-wide job anyway: `hermes -p default cron remove read-doc-refresh-all`
8. Show the cron status table with all profiles inactive and this message at the bottom:
   ```
   **Status:** <N> inactive
   To enable cron for this profile: `/read-doc cron enable`
   To enable crons for all profiles: `/read-doc cron enable all`
   To enable a cron for a specific profile: `/read-doc cron enable <profile-name>`
   ```

**`/read-doc cron disable <profile-name>`** (specific profile):
1. Check if a cron job named `read-doc-refresh` exists for the specified profile: `hermes -p <profile-name> cron list | grep "read-doc-refresh"`
2. If found, remove it: `hermes -p <profile-name> cron remove read-doc-refresh`
3. Confirm to the user that cron is disabled for the specified profile

**`/read-doc cron enable all`** (fleet-wide):
1. Check if a cron job named `read-doc-refresh-all` exists in the default profile: `hermes -p default cron list | grep "read-doc-refresh-all"`
2. If found and enabled: show the cron status table (same output as `/read-doc cron status`) and stop
3. If not found or disabled, continue:
   - Check if any individual profile crons exist: loop through every directory under `~/.hermes/profiles/` and check for `read-doc-refresh` jobs
   - If any exist, remove all individual profile crons automatically: for each profile with a job, run `hermes -p <profile> cron remove read-doc-refresh`
   - Do not ask for a model. Do not read provider_models_cache.json.
   - Ask the user for the schedule frequency using the clarify tool:
     - Frequency: show "Daily" and "Weekly" options
   - If "Daily": ask for the schedule time using the clarify tool:
     - Schedule: show common cron expressions (3am, 2am, 4am) plus "Other (specify)" for free-text input
   - If "Weekly": ask for the day of the week using the clarify tool:
     - Day: show Sunday, Monday, Tuesday, Wednesday, Thursday, Friday, Saturday
   - Then ask for the time for that specific day using the clarify tool:
     - Schedule: show common cron expressions (3am, 2am, 4am) plus "Other (specify)" for free-text input
   - Verify the cron expression is valid (5 fields: minute hour day month weekday)
   - Create the fleet-wide job in the default profile: `hermes -p default cron create "<schedule>" --name "read-doc-refresh-all" --script "crons/read-doc-refresh.py" --no-agent "python3 ~/.hermes/scripts/crons/read-doc-refresh.py --all"`
   - Show the cron status table (same output as `/read-doc cron status`)

**`/read-doc cron disable all`** (fleet-wide):
1. Check if the fleet-wide job exists: `hermes -p default cron list | grep "read-doc-refresh-all"`
2. If found, remove it: `hermes -p default cron remove read-doc-refresh-all`
3. Confirm to the user that fleet-wide cron is disabled

### Never

- Do not write a `~/.bash_aliases` line.
- Do not touch "What this is".
- Do not invent slash commands. Confirm from that skill's `SKILL.md`.
- Do not sort anything. Keep the order from the source list.

### Scope

`/read-doc refresh` rebuilds only the active profile. `/read-doc refresh all` rebuilds main plus every profile under `~/.hermes/profiles/`.
