#!/usr/bin/env python3
#
# Author: Vituvo ==========================================================
# Date  : December 14, 2026 ===============================================
# Ver   : 1.0 =============================================================
# Name  : read-doc-refresh.py =============================================
# Define: Rebuild PROFILE.md plugin and skill tables from disk. ===========
# =========================================================================
#
# Rewrites the Plugins table, the Skills table, and the existing Cron and
# Brain lines in PROFILE.md. Does not create a missing guide. Does not
# touch "What this is" or the hand-written "What each ..." blocks.
# Safe to re-run. Cron invocation is silent unless --verbose.
#
# Credits:
#   *  Vituvo
# =========================================================================

from __future__ import annotations

import argparse
import difflib
import json
import os
import sys
from pathlib import Path

# === Script 'Constants' ===
HERMES_ROOT = Path.home() / ".hermes"
PROFILES_ROOT = HERMES_ROOT / "profiles"
PLUGINS_ROOT = HERMES_ROOT / "plugins"
MAIN_SKILLS_ROOT = HERMES_ROOT / "skills"
JOBS_PATH = HERMES_ROOT / "cron" / "jobs.json"
PASSIVE = "**Passive**"
ACTIVE = "Active"


class FileShapeError(Exception):
    """The guide does not have the heading or table this script may rewrite."""


# === Parse 'Command-Line' Arguments ===
def parse_args() -> argparse.Namespace:
    """Define and parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog=Path(__file__).name,
        description="Rebuild PROFILE.md plugin and skill tables from disk.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print a diff and write nothing.")
    parser.add_argument("--verbose", action="store_true", help="Print one line per written or skipped file.")
    target = parser.add_mutually_exclusive_group(required=False)
    target.add_argument("--all", action="store_true", help="Refresh main plus every profile. This is the default when no flag is given.")
    target.add_argument("--profile", metavar="NAME", help="Refresh one profile, or main/default.")
    args = parser.parse_args()
    if not args.all and not args.profile:
        args.all = True
    return args


# === YAML 'Subset' ===
def unquote(value: str) -> str:
    """Strip one matching pair of quotes."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def indent_of(line: str) -> int:
    """Return the leading space count."""
    return len(line) - len(line.lstrip(" "))


def next_content(lines: list[str], start: int) -> tuple[str, int] | None:
    """Return the next non-empty, non-comment line and its index."""
    index = start
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped and not stripped.startswith("#"):
            return lines[index], index
        index += 1
    return None


def read_scalar(lines: list[str], start: int, parent_indent: int) -> tuple[str, int]:
    """Read a folded or literal block under a key."""
    parts: list[str] = []
    index = start
    while index < len(lines):
        raw = lines[index]
        if not raw.strip():
            parts.append("")
            index += 1
            continue
        if indent_of(raw) <= parent_indent:
            break
        parts.append(raw.strip())
        index += 1
    return " ".join(part for part in parts if part), index


def read_list(lines: list[str], start: int, item_indent: int) -> tuple[list[str], int]:
    """Read a dash list at a fixed indent, including mapping lines under each dash."""
    items: list[str] = []
    index = start
    while index < len(lines):
        raw = lines[index]
        if not raw.strip() or raw.strip().startswith("#"):
            index += 1
            continue
        if indent_of(raw) < item_indent:
            break
        if indent_of(raw) != item_indent or not raw.strip().startswith("- "):
            break
        items.append(unquote(raw.strip()[2:].strip()))
        index += 1
        while index < len(lines):
            nxt = lines[index]
            if not nxt.strip() or nxt.strip().startswith("#"):
                index += 1
                continue
            if indent_of(nxt) > item_indent:
                index += 1
                continue
            break
    return items, index


def parse_block(lines: list[str], start: int, min_indent: int) -> tuple[dict[str, object], int]:
    """Parse one indent level of the YAML subset this script needs."""
    result: dict[str, object] = {}
    index = start
    block_indent: int | None = None
    while index < len(lines):
        raw = lines[index]
        if not raw.strip() or raw.strip().startswith("#"):
            index += 1
            continue
        current = indent_of(raw)
        if current < min_indent:
            break
        if block_indent is None:
            block_indent = current
        if current != block_indent:
            break
        stripped = raw.strip()
        if stripped.startswith("- ") or ":" not in stripped:
            break
        key, _, rest = stripped.partition(":")
        key = key.strip()
        rest = rest.strip()
        if rest in {">", "|", ">-", "|-", ">+", "|+"}:
            result[key], index = read_scalar(lines, index + 1, current)
            continue
        if rest == "":
            nxt = next_content(lines, index + 1)
            if nxt is None:
                result[key] = ""
                index += 1
                continue
            nraw, nidx = nxt
            nindent = indent_of(nraw)
            if nindent <= current:
                result[key] = ""
                index += 1
                continue
            if nraw.strip().startswith("- "):
                result[key], index = read_list(lines, nidx, nindent)
            else:
                result[key], index = parse_block(lines, nidx, nindent)
            continue
        if rest.startswith("[") and rest.endswith("]"):
            inner = rest[1:-1].strip()
            result[key] = [unquote(part.strip()) for part in inner.split(",") if part.strip()] if inner else []
            index += 1
            continue
        result[key] = unquote(rest)
        index += 1
    return result, index


def parse_document(text: str) -> dict[str, object]:
    """Parse a YAML subset document into nested dicts and lists."""
    data, _ = parse_block(text.splitlines(), 0, 0)
    return data


def mapping(value: object) -> dict[str, object]:
    """Return a dict, or an empty dict when the value is not a mapping."""
    if isinstance(value, dict):
        return value
    return {}


def as_list(value: object) -> list[str]:
    """Return a list of strings."""
    if isinstance(value, list):
        return [str(item) for item in value]
    return []


def load_config(path: Path) -> dict[str, object]:
    """Read the model, plugin, and skill keys this script uses."""
    data = parse_document(path.read_text(encoding="utf-8"))
    model = mapping(data.get("model"))
    plugins = mapping(data.get("plugins"))
    skills = mapping(data.get("skills"))
    return {
        "model.default": str(model.get("default") or ""),
        "model.provider": str(model.get("provider") or ""),
        "model.base_url": str(model.get("base_url") or ""),
        "plugins.enabled": as_list(plugins.get("enabled")),
        "plugins.disabled": as_list(plugins.get("disabled")),
        "skills.external_dirs": as_list(skills.get("external_dirs")),
    }


def load_manifest(path: Path) -> dict[str, object]:
    """Read a plugin.yaml subset or a plugin.json file."""
    if path.suffix == ".json":
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            return loaded
        return {}
    return parse_document(path.read_text(encoding="utf-8"))


def frontmatter(path: Path) -> dict[str, object]:
    """Read the YAML block between the first two --- lines of a SKILL.md."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    return parse_document(text[4:end])


# === Guide 'Facts' ===
def plugin_type(manifest: dict[str, object]) -> str:
    """Return the Type cell. Backend, or hooks with no tools, is passive."""
    tools = as_list(manifest.get("provides_tools"))
    hooks = as_list(manifest.get("provides_hooks"))
    commands = as_list(manifest.get("commands"))
    kind = str(manifest.get("kind") or "")
    if kind == "backend":
        return PASSIVE
    if not tools and hooks and not commands:
        return PASSIVE
    return ACTIVE


def find_manifest(profile_home: Path, name: str) -> dict[str, object]:
    """Return the first plugin manifest found for this name."""
    candidates = [
        profile_home / "plugins" / name / "plugin.yaml",
        profile_home / "plugins" / name / "plugin.json",
        PLUGINS_ROOT / name / "plugin.yaml",
        PLUGINS_ROOT / name / "plugin.json",
    ]
    for path in candidates:
        if path.is_file():
            return load_manifest(path)
    return {}


def first_sentence(text: str, limit: int = 80) -> str:
    """Collapse a description to one short sentence."""
    flat = " ".join(text.split())
    if not flat:
        return ""
    cut = flat.find(". ")
    sentence = flat[: cut + 1] if cut >= 0 else flat
    sentence = sentence.replace("|", "/")
    if len(sentence) <= limit:
        return sentence
    clipped = sentence[:limit].rsplit(" ", 1)[0]
    return clipped or sentence[:limit]


def skill_files_under(root: Path) -> list[Path]:
    """Return SKILL.md files at this dir, one level down, or two levels down."""
    found: list[Path] = []
    if not root.is_dir():
        return found
    own = root / "SKILL.md"
    if own.is_file():
        found.append(own)
    for child in root.iterdir():
        if not child.is_dir():
            continue
        direct = child / "SKILL.md"
        if direct.is_file():
            found.append(direct)
            continue
        for grand in child.iterdir():
            nested = grand / "SKILL.md"
            if grand.is_dir() and nested.is_file():
                found.append(nested)
    return found


def skill_record(path: Path) -> tuple[str, str] | None:
    """Return the skill name and description, or None when the file has no name."""
    meta = frontmatter(path)
    name = str(meta.get("name") or "").strip()
    if not name:
        return None
    return name, str(meta.get("description") or "")


# === Markdown 'Tables' ===
def split_row(line: str) -> list[str]:
    """Split one markdown table row into cells."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_separator(line: str) -> bool:
    """True when the line is a markdown separator row."""
    cells = split_row(line)
    return bool(cells) and all(set(cell) <= set("-: ") and "-" in cell for cell in cells)


def table_span(lines: list[str], heading: str) -> tuple[int, int, int]:
    """Return header index, first data index, and the index after the table."""
    heading_at = None
    for index, line in enumerate(lines):
        if line.strip() == heading:
            heading_at = index
            break
    if heading_at is None:
        raise FileShapeError(f"missing heading {heading}")
    start = None
    for index in range(heading_at + 1, len(lines)):
        stripped = lines[index].strip()
        if stripped.startswith("|"):
            start = index
            break
        if stripped.startswith("## "):
            break
    if start is None:
        raise FileShapeError(f"missing table {heading}")
    end = start
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    if end - start < 2 or not is_separator(lines[start + 1]):
        raise FileShapeError(f"bad table {heading}")
    return start, start + 2, end


def existing_rows(lines: list[str], heading: str) -> list[list[str]]:
    """Return current data rows for a heading, or an empty list when the table is absent."""
    try:
        _header, data_at, end = table_span(lines, heading)
    except FileShapeError:
        return []
    return [split_row(lines[index]) for index in range(data_at, end) if not is_separator(lines[index])]


def command_uses_backticks(rows: list[list[str]]) -> bool:
    """True when an existing Command cell wraps the slash in backticks."""
    for row in rows:
        if len(row) >= 3 and row[2].startswith("`"):
            return True
    return False


def slash_cell(name: str, description: str, backticks: bool) -> str:
    """Return the Command cell, matching the file's backtick style."""
    token = f"/{name}"
    if token not in description:
        return "(none)"
    if backticks:
        return f"`{token}`"
    return token


def render_row(cells: list[str]) -> str:
    """Render one markdown table row."""
    return "| " + " | ".join(cells) + " |"


def replace_data_rows(text: str, heading: str, rows: list[list[str]], expected: int) -> str:
    """Replace only the data rows under a heading. Leave every other line alone."""
    lines = text.splitlines()
    header_at, data_at, end = table_span(lines, heading)
    width = len(split_row(lines[header_at]))
    if width != expected:
        raise FileShapeError(f"bad table {heading}")
    new_lines = [render_row(row) for row in rows]
    rewritten = lines[:data_at] + new_lines + lines[end:]
    suffix = "\n" if text.endswith("\n") else ""
    return "\n".join(rewritten) + suffix


def replace_prefixed_line(text: str, prefix: str, new_line: str) -> tuple[str, bool]:
    """Replace the first line that starts with prefix. Do not insert a missing line."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith(prefix):
            lines[index] = new_line
            suffix = "\n" if text.endswith("\n") else ""
            return "\n".join(lines) + suffix, True
    return text, False


# === Refresh 'One Guide' ===
def cron_line(profile_home: Path) -> str:
    """Return the Cron line from the fleet job, else this profile's job, else Inactive."""
    if JOBS_PATH.is_file():
        payload = json.loads(JOBS_PATH.read_text(encoding="utf-8"))
        for job in payload.get("jobs", []):
            if job.get("name") == "read-doc-refresh-all" and job.get("enabled"):
                schedule = job.get("schedule")
                expr = schedule.get("expr") if isinstance(schedule, dict) else schedule
                if expr:
                    return f"- Cron: Active at {expr}"
    profile_jobs = profile_home / "cron" / "jobs.json"
    if profile_jobs.is_file():
        payload = json.loads(profile_jobs.read_text(encoding="utf-8"))
        for job in payload.get("jobs", []):
            if job.get("name") == "read-doc-refresh" and job.get("enabled"):
                schedule = job.get("schedule")
                expr = schedule.get("expr") if isinstance(schedule, dict) else schedule
                if expr:
                    return f"- Cron: Active at {expr}"
    return "- Cron: Inactive"


def brain_line(config: dict[str, object]) -> str | None:
    """Return the Brain line, or None when config.yaml has no model keys."""
    default = str(config.get("model.default") or "")
    provider = str(config.get("model.provider") or "")
    base_url = str(config.get("model.base_url") or "")
    if not default or not provider or not base_url:
        return None
    return f"- Brain: {default} via provider {provider} -> {base_url}."


def discover_skills(profile_home: Path, external_dirs: list[str], include_main: bool) -> list[tuple[str, str]]:
    """Return skill name and description in discovery order, without sorting."""
    roots = [profile_home / "skills"]
    roots.extend(Path(item) for item in external_dirs)
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for root in roots:
        for path in skill_files_under(root):
            record = skill_record(path)
            if record is None or record[0] in seen:
                continue
            seen.add(record[0])
            found.append(record)
    return found


def skill_rows(lines: list[str], discovered: list[tuple[str, str]]) -> list[list[str]]:
    """Keep existing skill row order, then append skills that are new on disk."""
    current = [row for row in existing_rows(lines, "## Skills") if len(row) >= 4]
    by_name = {name: description for name, description in discovered}
    backticks = command_uses_backticks(current)
    rows: list[list[str]] = []
    seen: set[str] = set()
    for row in current:
        name = row[0]
        if name not in by_name:
            continue
        rows.append([name, row[1], row[2], f"skill_view(name='{name}')"])
        seen.add(name)
    for name, description in discovered:
        if name in seen:
            continue
        when = first_sentence(description) or name
        rows.append([name, when, slash_cell(name, description, backticks), f"skill_view(name='{name}')"])
    return rows


def plugin_rows(profile_home: Path, enabled: list[str], disabled: list[str], lines: list[str], width: int) -> list[list[str]]:
    """Build plugin rows: enabled first (A-Z), then disabled (A-Z). Keep a hand-written Role cell."""
    current = {row[0]: row[1] for row in existing_rows(lines, "## Plugins") if len(row) >= 2}
    enabled_sorted = sorted(enabled, key=str.lower)
    disabled_sorted = sorted(disabled, key=str.lower)
    all_plugins = [(name, "Enabled") for name in enabled_sorted] + [(name, "Disabled") for name in disabled_sorted]
    rows: list[list[str]] = []
    for name, status in all_plugins:
        manifest = find_manifest(profile_home, name)
        role = current.get(name) or first_sentence(str(manifest.get("description") or "")) or name
        if width == 2:
            rows.append([name, role])
        elif width == 3:
            rows.append([name, role, plugin_type(manifest)])
        else:
            rows.append([name, role, plugin_type(manifest), status])
    return rows


def refresh_text(text: str, profile_home: Path, config: dict[str, object], include_main: bool) -> tuple[str, list[str]]:
    """Return the rewritten guide and any non-fatal notes."""
    notes: list[str] = []
    lines = text.splitlines()
    plugin_header, _data_at, _end = table_span(lines, "## Plugins")
    plugin_width = len(split_row(lines[plugin_header]))
    if plugin_width not in {2, 3, 4}:
        raise FileShapeError(f"bad table ## Plugins width {plugin_width}")
    updated = replace_data_rows(
        text,
        "## Plugins",
        plugin_rows(
            profile_home,
            as_list(config.get("plugins.enabled")),
            as_list(config.get("plugins.disabled")),
            lines,
            plugin_width,
        ),
        plugin_width,
    )
    updated = replace_data_rows(
        updated,
        "## Skills",
        skill_rows(updated.splitlines(), discover_skills(profile_home, as_list(config.get("skills.external_dirs")), include_main)),
        4,
    )
    updated, found_cron = replace_prefixed_line(updated, "- Cron:", cron_line(profile_home))
    if not found_cron:
        notes.append("missing line Cron")
    brain = brain_line(config)
    if brain is None:
        notes.append("missing model keys")
    else:
        updated, found_brain = replace_prefixed_line(updated, "- Brain:", brain)
        if not found_brain:
            notes.append("missing line Brain")
    return updated, notes


def target_paths(name: str) -> tuple[Path, Path, bool]:
    """Return config path, guide path, and whether this target includes the main skill catalog."""
    if name in {"main", "default"}:
        return HERMES_ROOT / "config.yaml", HERMES_ROOT / "docs" / "PROFILE.md", True
    home = PROFILES_ROOT / name
    return home / "config.yaml", home / "docs" / "PROFILE.md", False


def profile_names() -> list[str]:
    """Return profile directory names that have a config.yaml, sorted."""
    names: list[str] = []
    if not PROFILES_ROOT.is_dir():
        return names
    for child in PROFILES_ROOT.iterdir():
        if child.is_dir() and (child / "config.yaml").is_file():
            names.append(child.name)
    return sorted(names)


def show_diff(path: Path, old: str, new: str) -> None:
    """Print a unified diff, or one unchanged line."""
    if old == new:
        print(f"unchanged {path}")
        return
    diff = difflib.unified_diff(
        old.splitlines(keepends=True),
        new.splitlines(keepends=True),
        fromfile=str(path),
        tofile=str(path),
    )
    sys.stdout.writelines(diff)
    if not new.endswith("\n"):
        print()


def build_guide(profile_home: Path, config: dict[str, object], include_main: bool) -> str:
    """Build a complete PROFILE.md from scratch."""
    # Gather facts
    enabled = as_list(config.get("plugins.enabled"))
    disabled = as_list(config.get("plugins.disabled"))
    external_dirs = as_list(config.get("skills.external_dirs"))
    
    # Build plugin table (4 columns)
    plugins = plugin_rows(profile_home, enabled, disabled, [], 4)
    plugin_table = "| Plugin | Role | Type | Status |\n|--------|------|------|--------|\n"
    for row in plugins:
        plugin_table += render_row(row) + "\n"
    
    # Build plugin explanations
    enabled_explanations = []
    disabled_explanations = []
    for idx, (name, status) in enumerate([(n, "Enabled") for n in sorted(enabled, key=str.lower)] + [(n, "Disabled") for n in sorted(disabled, key=str.lower)], 1):
        manifest = find_manifest(profile_home, name)
        description = str(manifest.get("description") or name)
        if status == "Enabled":
            enabled_explanations.append(f"{idx}. **{name}**: {description}")
        else:
            disabled_explanations.append(f"{idx}. **{name}**: {description}")
    
    # Build skill table (4 columns)
    skills = discover_skills(profile_home, external_dirs, include_main)
    skill_table = "| Skill | When | Command | Load |\n|-------|------|---------|------|\n"
    for name, description in skills:
        when = first_sentence(description) or name
        command = slash_cell(name, description, False)
        skill_table += f"| {name} | {when} | {command} | skill_view(name='{name}') |\n"
    
    # Build skill explanations
    skill_explanations = []
    for idx, (name, description) in enumerate(skills, 1):
        skill_explanations.append(f"{idx}. **{name}**: {description}")
    
    # Get cron and brain lines
    cron = cron_line(profile_home)
    brain = brain_line(config) or "- Brain: (not configured)"
    
    # Build full document
    guide = f"""# PROFILE.md

**What this is:** Hermes profile guide

---

## Plugins

{plugin_table}
**What each ENABLED plugin does:**

{chr(10).join(enabled_explanations) if enabled_explanations else "(none)"}

**What each DISABLED plugin does:**

{chr(10).join(disabled_explanations) if disabled_explanations else "(none)"}

---

## Skills

{skill_table}
**What each skill does:**

{chr(10).join(skill_explanations) if skill_explanations else "(none)"}

---

**NOTE:**
{cron}
{brain}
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
"""
    return guide


def refresh_one(name: str, dry_run: bool, verbose: bool) -> int:
    """Refresh one guide. Return 0, or 2 when the requested target is unusable."""
    config_path, guide_path, include_main = target_paths(name)
    if not config_path.is_file():
        print(f"missing config {config_path}", file=sys.stderr)
        return 2
    
    config = load_config(config_path)
    
    # Convert to relative path for display
    try:
        relative_path = guide_path.relative_to(HERMES_ROOT)
        display_path = f"~/.hermes/{relative_path}"
    except ValueError:
        display_path = str(guide_path)
    
    if not guide_path.is_file():
        # Create the file from scratch
        if verbose:
            print(f"Creating {display_path}", file=sys.stderr)
        guide_content = build_guide(config_path.parent, config, include_main)
        if dry_run:
            print(f"Would create {display_path}")
            return 0
        guide_path.parent.mkdir(parents=True, exist_ok=True)
        guide_path.write_text(guide_content, encoding="utf-8")
        if verbose:
            print(f"Created {display_path}")
        return 0
    
    original = guide_path.read_text(encoding="utf-8")
    try:
        updated, notes = refresh_text(original, config_path.parent, config, include_main)
    except FileShapeError as exc:
        print(f"bad table {display_path} {exc}", file=sys.stderr)
        return 2
    for note in notes:
        print(f"{note} {display_path}", file=sys.stderr)
    if dry_run:
        show_diff(guide_path, original, updated)
        return 0
    if updated != original:
        temporary = guide_path.with_suffix(".md.tmp")
        temporary.write_text(updated, encoding="utf-8")
        os.replace(temporary, guide_path)
        if verbose:
            print(f"Updating {display_path}")
    else:
        if verbose:
            print(f"Current {display_path}")
    return 0


# === Core 'Logic' ===
def run(args: argparse.Namespace) -> int:
    """Refresh the requested guides and return an exit code."""
    names = ["main", *profile_names()] if args.all else [args.profile]
    code = 0
    for name in names:
        result = refresh_one(name, args.dry_run, args.verbose)
        if result != 0:
            code = result
    return code


# === Main 'Entrypoint' ===
def main() -> int:
    """Parse arguments, run, and return an exit code."""
    args = parse_args()
    try:
        return run(args)
    except KeyboardInterrupt:
        print("Interrupted by user - exiting cleanly", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
