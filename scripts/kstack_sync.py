"""Daily sync of kstack with its upstream authors.

See INSTALL.md for the sync and reviewed installation workflow.
"""

from __future__ import annotations

import datetime
import fnmatch
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import kstack

OVERRIDE = "user-invocable-only"
EXEMPT_KEY = "agent_invocable"
BRANCH_PREFIX = "kstack-sync/"
GENERATED_CHANGE_LINES = ("kstack adds only this file.", "kstack adds this file. kstack also puts the ")

Runner = Callable[[list[str], Path | None], str]


def run(command: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def upstream_url(source: str) -> str:
    return source if source.startswith("/") else f"https://github.com/{source}.git"


def installed_name(name: str) -> str:
    """Return the folder name that `npx skills` gives a skill name."""
    return re.sub(r"[^a-z0-9._-]+", "-", name.lower()).strip("-.")


# Sources ----------------------------------------------------------------------


@dataclass
class Source:
    name: str
    label: str
    optional_family: str | None
    entries: list[dict]

    @property
    def optional(self) -> bool:
        return self.optional_family is not None


@dataclass
class SourceResult:
    source: Source
    head: str | None = None
    updated: list[dict] = field(default_factory=list)
    new: list[dict] = field(default_factory=list)
    held: list[str] = field(default_factory=list)
    gone: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    error: str | None = None
    repo: Path | None = None
    reports: list[dict] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.updated or self.new)


def collect_sources(manifest: dict) -> tuple[list[Source], list[str]]:
    """Group tracked skills by upstream source.

    A family source without a wildcard that tracks no skill is checked too,
    with no entries. Return the sources and the wildcard family patterns
    that match no tracked source, because sync cannot list those repositories.
    """
    sources: dict[tuple[str, str | None], Source] = {}
    for skill in manifest["skills"]:
        if skill["source"] == manifest["repository"]:
            continue
        family = kstack.family_for(manifest, skill["source"])
        if family is None:
            raise SystemExit(f"error: {skill['name']} has a source outside every family")
        key = (skill["source"], None)
        sources.setdefault(key, Source(skill["source"], family["name"], None, [])).entries.append(skill)
    for skill in manifest.get("optional", []):
        key = (skill["source"], skill["family"])
        label = skill["source"].split("/")[0]
        sources.setdefault(key, Source(skill["source"], label, skill["family"], [])).entries.append(skill)
    tracked = {source for source, _ in sources}
    untracked = []
    for family in manifest["families"]:
        for pattern in family["sources"]:
            if pattern == manifest["repository"] or any(fnmatch.fnmatchcase(s, pattern) for s in tracked):
                continue
            if any(char in pattern for char in "*?["):
                untracked.append(pattern)
            else:
                sources[(pattern, None)] = Source(pattern, family["name"], None, [])
    return list(sources.values()), untracked


# Change detection -------------------------------------------------------------


def fetch_source(target: Path, url: str, head: str, commits: set[str]) -> set[str]:
    """Fetch HEAD and each recorded commit with depth 1. Return the commits that failed."""
    if not (target / ".git").is_dir():
        target.mkdir(parents=True, exist_ok=True)
        kstack.git("-C", str(target), "init", "-q")
        kstack.git("-C", str(target), "remote", "add", "origin", url)
    kstack.git("-C", str(target), "fetch", "-q", "--depth", "1", "origin", head)
    kstack.git("-C", str(target), "checkout", "-q", "--detach", head)
    failed: set[str] = set()
    for commit in sorted(commits - {head}):
        try:
            kstack.git("-C", str(target), "fetch", "-q", "--depth", "1", "origin", commit)
        except subprocess.CalledProcessError:
            failed.add(commit)
    return failed


def tree_id(repo: Path, commit: str, path: str) -> str | None:
    result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "-q", f"{commit}:{path}"],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def is_adapted(root: Path, name: str) -> bool:
    """Return True when UPSTREAM.md records a kstack change to the upstream copy."""
    note = root / "skills" / name / kstack.UPSTREAM_NOTE
    if not note.is_file():
        return False
    lines = note.read_text(encoding="utf-8").splitlines()
    generated = (
        len(lines) > 4
        and lines[3].startswith(GENERATED_CHANGE_LINES)
        and lines[4] == "Report problems with the skill upstream."
    )
    return not generated


def check_source(
    root: Path,
    manifest: dict,
    source: Source,
    workspace: Path,
    url_for: Callable[[str], str] = upstream_url,
) -> SourceResult:
    result = SourceResult(source)
    url = url_for(source.name)
    try:
        line = kstack.git("ls-remote", url, "HEAD")
        result.head = line.split()[0] if line else None
    except subprocess.CalledProcessError as error:
        result.error = f"cannot read HEAD: {error.stderr.strip() or error}"
        return result
    if not result.head:
        result.error = "upstream has no HEAD"
        return result
    commits = {entry["commit"] for entry in source.entries if entry.get("commit")}
    repo = workspace / source.name.replace("/", "__")
    try:
        failed = fetch_source(repo, url, result.head, commits)
    except subprocess.CalledProcessError as error:
        result.error = f"cannot fetch: {error.stderr.strip() or error}"
        return result
    result.repo = repo

    for entry in source.entries:
        new_tree = tree_id(repo, result.head, entry["path"])
        if new_tree is None or tree_id(repo, result.head, f'{entry["path"]}/SKILL.md') is None:
            result.gone.append(entry["name"])
            continue
        old_commit = entry.get("commit")
        old_tree = tree_id(repo, old_commit, entry["path"]) if old_commit and old_commit not in failed else None
        licence_changed = False
        if old_commit and old_commit not in failed:
            ancestors = {str(parent) for parent in Path(entry["path"]).parents}
            paths = kstack.git("-C", str(repo), "diff", "--no-renames", "--name-only", old_commit, result.head).splitlines()
            licence_changed = any(
                str(Path(path).parent) in ancestors
                and kstack.is_license_name(Path(path).name)
                for path in paths
            )
        license_id, _ = kstack.skill_license(repo, repo / entry["path"])
        if new_tree == old_tree and not licence_changed and license_id == entry.get("license"):
            continue
        if not source.optional and license_id in kstack.REDISTRIBUTABLE and is_adapted(root, entry["name"]):
            result.held.append(entry["name"])
        else:
            result.updated.append(entry)

    baseline = None
    if source.entries:
        baseline = Counter(entry.get("commit") for entry in source.entries).most_common(1)[0][0]
        if not baseline or baseline in failed:
            result.skipped.append("new-skill check (baseline commit not fetchable)")
            report_changes(result, failed, None)
            return result
    taken = {skill["name"] for skill in manifest["skills"] + manifest.get("optional", [])}
    for path in new_skill_paths(repo, result.head, baseline, [entry["path"] for entry in source.entries]):
        name = Path(path).name
        if name in taken:
            result.skipped.append(f"{name} (name already in kstack)")
            continue
        taken.add(name)
        entry = {"name": name}
        if source.optional:
            entry["family"] = source.optional_family
        entry.update({"source": source.name, "path": path})
        result.new.append(entry)
    report_changes(result, failed, baseline)
    return result


RISK_WORDS = re.compile(r"\b(?:push|force|merge|rebase|reset|delete|close|deploy|migration)\w*\b|\bwithout\s+(?:approval|asking)\b|\bskip\s+confirmation\b|\bbypass\w*\b|(?<!\w)--yes\b|\bauto[- ]approve\w*\b|\bdangerously\b", re.IGNORECASE)
SCRIPT_EXTENSIONS = {".sh", ".bash", ".zsh", ".py", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".ps1"}


def report_changes(result: SourceResult, failed: set[str], baseline: str | None) -> None:
    """Capture reports before applying updates changes the manifest entries."""
    repo, head = result.repo, result.head
    entries = result.updated + [e for e in result.source.entries if e["name"] in result.held or e["name"] in result.gone] + result.new
    if repo is None or head is None:
        return
    shallow = kstack.git("-C", str(repo), "rev-parse", "--is-shallow-repository") == "true"
    history_error = None
    if shallow:
        try:
            kstack.git("-C", str(repo), "fetch", "-q", "--unshallow", "origin")
        except subprocess.CalledProcessError:
            history_error = "Upstream history unavailable. Commit subjects may be incomplete."

    for entry in entries:
        is_new = entry in result.new
        old, path = (baseline if is_new else entry.get("commit")), entry["path"]
        report = {"name": entry["name"], "old": old, "head": head, "flags": ["deleted upstream"] if entry["name"] in result.gone else [], "subjects": [], "size": None}
        result.reports.append(report)
        if (not old and not is_new) or old in failed:
            report["error"] = "Old pin unavailable. Changes and risk flags could not be checked."
            continue
        try:
            git = lambda *args: kstack.git("-C", str(repo), *args)
            # A non-ancestor pin cannot produce a complete old-to-new commit list.
            ancestor = not old or subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", old, head]).returncode == 0
            report["error"] = history_error or (None if ancestor else "Old pin is not an ancestor of HEAD. Commit subjects may be incomplete.")
            report["subjects"] = git("log", "--format=%s", f"{old}..{head}" if old else head, "--", path).splitlines()
            if not old:
                old = subprocess.run(["git", "-C", str(repo), "mktree"], input="", capture_output=True, text=True, check=True).stdout.strip()
            numstat = git("diff", "--no-renames", "--numstat", old, head, "--", path).splitlines()
            added = removed = 0
            binary = False
            for line in numstat:
                plus, minus, _ = line.split("\t", 2)
                if plus == "-" or minus == "-":
                    binary = True
                else:
                    added += int(plus)
                    removed += int(minus)
            report["size"] = f"{len(numstat)} files, +{added} / -{removed}" + (" (binary files excluded from line counts)" if binary else "")
            def description(revision):
                content = subprocess.run(["git", "-C", str(repo), "show", f"{revision}:{path}/SKILL.md"], capture_output=True, text=True)
                return kstack.frontmatter_value(content.stdout, "description") if content.returncode == 0 else None
            if description(old) != description(head):
                report["flags"].append("description changed")
            patch = git("diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--unified=0", old, head, "--", path)
            words = set()
            for line in patch.splitlines():
                if line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                    words.update(match.group(0).lower() for match in RISK_WORDS.finditer(line[1:]))
            if words:
                report["flags"].append("changed lines mention: " + ", ".join(sorted(words)))
            added_paths = git("diff", "--no-renames", "--diff-filter=A", "--name-only", old, head, "--", path).splitlines()
            for added_path in added_paths:
                mode = git("ls-tree", head, "--", added_path).split(maxsplit=1)[0]
                if Path(added_path).suffix.lower() in SCRIPT_EXTENSIONS or "scripts" in Path(added_path).parts or mode == "100755":
                    report["flags"].append("new script or executable")
                    break
            if "new script or executable" not in report["flags"]:
                raw = git("diff", "--raw", "-z", "--no-renames", old, head, "--", path).split("\0")
                if any(fields[0] != ":100755" and fields[1] == "100755"
                       for record in raw[::2] if (fields := record.split()) and len(fields) >= 2):
                    report["flags"].append("new script or executable")
            changed_paths = git("diff", "--no-renames", "--name-only", old, head).splitlines()
            if any(kstack.is_license_name(Path(p).name) for p in changed_paths):
                report["flags"].append("licence file changed")
        except (subprocess.CalledProcessError, ValueError, IndexError):
            report["error"] = "Upstream changes could not be fully checked."

    for old in sorted({e.get("commit") for e in result.source.entries if e.get("commit")} - failed):
        try:
            paths = kstack.git("-C", str(repo), "diff", "--no-renames", "--name-only", old, head).splitlines()
            licences = [p for p in paths if kstack.is_license_name(Path(p).name)]
            if licences:
                subjects = kstack.git("-C", str(repo), "log", "--format=%s", f"{old}..{head}", "--", *licences).splitlines()
                result.reports.append({"name": "licence files", "old": old, "head": head, "flags": ["licence file changed"], "subjects": subjects, "size": f"{len(licences)} files"})
        except subprocess.CalledProcessError:
            result.reports.append({"name": "licence files", "old": old, "head": head, "flags": [], "subjects": [], "size": None, "error": "Licence changes could not be checked."})


def new_skill_paths(repo: Path, head: str, baseline: str | None, tracked: list[str]) -> list[str]:
    """List skill folders anywhere in the repository that are new since baseline.

    A skill folder holds a SKILL.md file. Skip the repository root, folders
    inside another skill folder, and folders that existed at baseline. With no baseline, every untracked skill folder is new.
    """
    files = kstack.git("-C", str(repo), "ls-tree", "-r", "--name-only", head).splitlines()
    folders = sorted({str(Path(f).parent) for f in files if Path(f).name == "SKILL.md"} - {"."})
    found: list[str] = []
    covered = list(tracked)
    for path in folders:
        if any(path == other or path.startswith(other + "/") for other in covered):
            continue
        covered.append(path)
        if not baseline or tree_id(repo, baseline, path) is None:
            found.append(path)
    return found


# Apply ------------------------------------------------------------------------


def apply_results(root: Path, manifest: dict, results: list[SourceResult]) -> None:
    pending = dict(manifest, skills=list(manifest['skills']), optional=list(manifest.get('optional', [])))
    discoveries = {}
    for result in results:
        if result.changed and result.repo is not None:
            accepted = []
            for entry in result.new:
                if result.source.optional:
                    license_id, _ = kstack.skill_license(result.repo, result.repo / entry['path'])
                    if license_id not in kstack.REDISTRIBUTABLE:
                        result.skipped.append(f"{entry['name']} (licence {license_id} does not allow redistribution)")
                        continue
                    key = (entry['name'], entry['source'], entry['path'], result.head)
                    if key in discoveries:
                        shared = discoveries[key]
                        family = entry['family']
                        if family not in kstack.optional_families(shared):
                            shared.setdefault('additional_families', []).append(family)
                        continue
                    entry.update({'commit': result.head, 'license': license_id})
                    body = kstack.git('-C', str(result.repo), 'show', f"{result.head}:{entry['path']}/SKILL.md")
                    entry['summary'] = kstack.first_sentence(kstack.frontmatter_value(body, 'description') or 'Read the upstream skill.')
                    discoveries[key] = entry
                accepted.append(entry)
            result.new = accepted
            pending['optional' if result.source.optional else 'skills'].extend(accepted)
    kstack.validate_optional_destinations(pending)
    with kstack.staged_refresh(root, manifest) as skills_dir:
        for result in results:
            if not result.changed or result.repo is None:
                continue
            if result.source.optional:
                for entry in result.updated:
                    license_id, _ = kstack.skill_license(result.repo, result.repo / entry["path"])
                    entry["commit"] = result.head
                    entry["license"] = license_id
                    body = kstack.git("-C", str(result.repo), "show", f"{result.head}:{entry['path']}/SKILL.md")
                    entry["summary"] = kstack.first_sentence(kstack.frontmatter_value(body, "description") or "Read the upstream skill.")
                optional = manifest["optional"]
                for entry in result.new:
                    last = max(i for i, skill in enumerate(optional) if skill["source"] == entry["source"])
                    optional.insert(last + 1, entry)
            else:
                for entry in result.updated:
                    kstack.vendor_skill(skills_dir, entry, result.repo)
                for entry in result.new:
                    kstack.vendor_skill(skills_dir, entry, result.repo)
                    manifest["skills"].append(entry)
    kstack.render(root)


# Summary ----------------------------------------------------------------------


def summary_lines(results: list[SourceResult], untracked: list[str]) -> list[str]:
    labels: dict[str, list[SourceResult]] = {}
    for result in results:
        labels.setdefault(result.source.label, []).append(result)
    lines = []
    for label, group in labels.items():
        held = sorted(name for r in group for name in r.held)
        counts = [
            (sum(len(r.updated) for r in group), "updated"),
            (sum(len(r.new) for r in group), "new"),
            (len(held), f"held for manual refresh ({', '.join(held)})"),
            (sum(len(r.gone) for r in group), "deleted upstream"),
            (sum(1 for r in group if r.error), "sources failed"),
        ]
        parts = [f"{count} {word}" for count, word in counts if count]
        lines.append(f"{label}: {', '.join(parts) or 'unchanged'}")
    if untracked:
        lines.append(f"Not checked (wildcard matches no tracked source): {', '.join(untracked)}")
    return lines


def pr_body(results: list[SourceResult], untracked: list[str]) -> str:
    lines = ["Daily upstream sync from `python3 scripts/kstack.py sync`.", "", "## Risk flags", ""]
    flagged = [(r.source.name, report) for r in results for report in r.reports if report["flags"] or report.get("error")]
    for source, report in flagged:
        flags = report["flags"] + ([report["error"]] if report.get("error") else [])
        lines.append(f"- `{source}` / `{report['name']}`: " + "; ".join(flags))
    if not flagged:
        lines.append("- No risk flags detected.")
    lines += ["", "## Summary", ""]
    lines += [f"- {line}" for line in summary_lines(results, untracked)]
    details = []
    for result in results:
        if not (result.changed or result.held or result.gone or result.error or result.skipped or result.reports):
            continue
        details.append(f"### {result.source.label}: `{result.source.name}` at `{(result.head or '?')[:7]}`")
        details.append("")
        for title, names in (
            ("Updated", [e["name"] for e in result.updated]),
            ("New", [e["name"] for e in result.new]),
            ("Held for manual refresh (kstack adaptations in UPSTREAM.md)", result.held),
            ("Deleted upstream", result.gone),
            ("Skipped", result.skipped),
        ):
            if names:
                details.append(f"- {title}: " + ", ".join(f"`{name}`" for name in names))
        for report in result.reports:
            old, head = report["old"], report["head"]
            details.append(f"\n#### `{report['name']}`")
            if old:
                url = f"https://github.com/{result.source.name}/compare/{old}...{head}"
                details.append(f"- Range: [`{old}` to `{head}`]({url})")
            else:
                details.append(f"- No prior pin. Upstream HEAD: `{head}`")
            details.append(f"- Diff: {report['size'] or 'unavailable'}")
            details.append("- Upstream commits touching this folder:")
            details.extend(f"  - {subject}" for subject in report["subjects"])
            if not report["subjects"]:
                details.append("  - None available.")
            if report.get("error"):
                details.append(f"- {report['error']}")
        if result.error:
            details.append(f"- Error: {result.error}")
        details.append("")
    if details:
        lines += ["", "## Changes", ""] + details
    return "\n".join(lines).rstrip() + "\n"


# Install and overrides ----------------------------------------------------------


def installed_kstack_skills(manifest: dict, agents_home: Path, root: Path, results: list[SourceResult] = (),
                            candidates: set[str] | None = None) -> dict[str, str]:
    """Map installed folders with a matching receipt or upstream pin."""
    skills_dir = agents_home / "skills"
    entries = manifest["skills"] + manifest.get("optional", [])
    found = {}
    repos = {result.source.name: result.repo for result in results if result.repo}

    def matches(folder: Path, entry: dict, direct: bool = False) -> bool:
        if not folder.is_dir() or folder.is_symlink():
            return False
        files = {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file() and not p.is_symlink()}
        if any(p.is_symlink() for p in folder.rglob("*")):
            return False
        reference = root / "skills" / entry["name"]
        if reference.is_dir() and not direct:
            expected = {str(p.relative_to(reference)): p.read_bytes() for p in reference.rglob("*") if p.is_file() and not p.is_symlink()}
            return files == expected and not any(p.is_symlink() for p in reference.rglob("*"))
        repo = repos.get(entry["source"])
        if not repo or not entry.get("commit"):
            return False
        result = subprocess.run(["git", "-C", str(repo), "ls-tree", "-rz", entry["commit"], "--", entry["path"]], capture_output=True)
        if result.returncode:
            return False
        expected = {}
        prefix = (entry["path"] + "/").encode()
        for record in result.stdout.split(b"\0"):
            if not record:
                continue
            metadata, path = record.split(b"\t", 1)
            mode, kind, oid = metadata.split()
            if kind != b"blob" or mode not in (b"100644", b"100755") or not path.startswith(prefix):
                return False
            blob = subprocess.run(["git", "-C", str(repo), "cat-file", "blob", oid.decode()], capture_output=True)
            if blob.returncode:
                return False
            expected[os.fsdecode(path[len(prefix):])] = blob.stdout
        if not expected:
            return False
        if not direct:
            for directory in (Path(entry["path"]), *Path(entry["path"]).parents):
                treeish = f"{entry['commit']}:{directory}" if str(directory) != "." else entry["commit"]
                tree = subprocess.run(["git", "-C", str(repo), "ls-tree", "-z", treeish], capture_output=True)
                if tree.returncode:
                    continue
                licences = []
                for record in tree.stdout.split(b"\0"):
                    if not record:
                        continue
                    metadata, name = record.split(b"\t", 1)
                    mode, kind, oid = metadata.split()
                    if kind == b"blob" and mode in (b"100644", b"100755") and kstack.is_license_name(os.fsdecode(name)):
                        licences.append((os.fsdecode(name), oid.decode()))
                if licences:
                    texts = []
                    for _, oid in sorted(licences):
                        blob = subprocess.run(["git", "-C", str(repo), "cat-file", "blob", oid], capture_output=True)
                        if blob.returncode:
                            return False
                        texts.append(blob.stdout.decode("utf-8"))
                    license_id = kstack.detect_license(texts[0])
                    license_text = "\n\n".join(text.rstrip() for text in texts)
                    expected[kstack.UPSTREAM_NOTE] = kstack.upstream_note(entry, entry["commit"], license_id, license_text, []).encode("utf-8")
                    break
            else:
                return False
        return files == expected
    for entry in entries:
        folder = skills_dir / entry["name"]
        note = folder / kstack.UPSTREAM_NOTE
        commit = entry.get("commit")
        if commit and note.is_file():
            expected = f"from [{entry['source']}](https://github.com/{entry['source']}/tree/{commit}/{entry['path']})"
            if expected in note.read_text(encoding="utf-8") and matches(folder, entry):
                found[entry["name"]] = entry["name"]
    by_path = {(entry["source"], entry["path"]): entry for entry in entries}
    by_name = {entry["name"]: entry for entry in entries}
    lock_path = agents_home / ".skill-lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8")).get("skills", {}) if lock_path.is_file() else {}
    for key, item in lock.items():
        path = str(Path(item.get("skillPath", "")).parent)
        entry = by_path.get((item.get("source"), path))
        if item.get("source") == manifest.get("repository"):
            entry = by_name.get(Path(path).name)
            if entry and path != f"skills/{entry['name']}":
                entry = None
        direct = item.get("source") != manifest.get("repository")
        folder = installed_name(key)
        if entry and (skills_dir / folder).is_dir() and candidates is not None:
            candidates.add(folder)
        if direct and entry and item.get("commit") not in (None, entry.get("commit")):
            entry = None
        if entry and matches(skills_dir / folder, entry, direct=direct):
            found[folder] = entry["name"]
    return found


def append_override_settings(original: str, added: list[str]) -> str:
    """Insert new entries without reserializing any existing settings bytes."""
    if not original:
        return json.dumps({"skillOverrides": {name: OVERRIDE for name in added}}, indent=2) + "\n"
    decoder = json.JSONDecoder()
    whitespace = " \t\r\n"
    pos = original.index("{") + 1
    target = None
    while True:
        pos += len(original[pos:]) - len(original[pos:].lstrip(whitespace))
        if original[pos] == "}":
            root_end = pos
            break
        key, pos = decoder.raw_decode(original, pos)
        pos = original.index(":", pos) + 1
        pos += len(original[pos:]) - len(original[pos:].lstrip(whitespace))
        start = pos
        _, pos = decoder.raw_decode(original, pos)
        if key == "skillOverrides":
            target = (start, pos)
        pos += len(original[pos:]) - len(original[pos:].lstrip(whitespace))
        if original[pos] == ",":
            pos += 1
    entries = ", ".join(f"{json.dumps(name, ensure_ascii=False)}: {json.dumps(OVERRIDE)}" for name in added)
    if target:
        start, end = target
        insert = end - 1
        prefix = ", " if json.loads(original[start:end]) else ""
        return original[:insert] + prefix + entries + original[insert:]
    prefix = ", " if json.loads(original) else ""
    return original[:root_end] + prefix + '"skillOverrides": {' + entries + "}" + original[root_end:]


def apply_overrides(
    settings_path: Path, installed: dict[str, str], exempt: set[str], dry_run: bool = False
) -> tuple[list[str], list[str]]:
    """Merge "user-invocable-only" overrides for kstack skills into a settings file.

    Add the override for each installed kstack skill that has no override
    and is not exempt. Preserve existing overrides, including for exempt skills.
    Keep every other key and value. Return the added and removed names.
    """
    path = settings_path.resolve()
    original = path.read_bytes().decode("utf-8") if path.is_file() else ""
    data = json.loads(original) if path.is_file() else {}
    if not isinstance(data, dict):
        raise SystemExit(f"error: {path} does not hold a JSON object")
    overrides = data.setdefault("skillOverrides", {})
    if not isinstance(overrides, dict):
        raise SystemExit(f"error: skillOverrides in {path} is not a JSON object")
    added, removed = [], []
    for folder, name in sorted(installed.items()):
        is_exempt = folder in exempt or name in exempt
        if not is_exempt and folder not in overrides:
            overrides[folder] = OVERRIDE
            added.append(folder)
    if (added or removed) and not dry_run:
        text = append_override_settings(original, added)
        json.loads(text)
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
        try:
            with os.fdopen(handle, "wb") as stream:
                stream.write(text.encode("utf-8"))
                stream.flush()
                os.fsync(stream.fileno())
            json.loads(Path(temp_name).read_text(encoding="utf-8"))
            if path.exists():
                shutil.copymode(path, temp_name)
            os.replace(temp_name, path)
        except BaseException:
            Path(temp_name).unlink(missing_ok=True)
            raise
    return added, removed


# Publish ----------------------------------------------------------------------


def open_sync_pr(repository: str, runner: Runner) -> dict | None:
    output = runner(
        ["gh", "pr", "list", "--repo", repository, "--state", "open", "--limit", "100",
         "--json", "number,headRefName,url"],
        None,
    )
    for pr in json.loads(output or "[]"):
        if pr["headRefName"].startswith(BRANCH_PREFIX):
            return pr
    return None


def prepare_clone(root: Path, repository: str, workspace: Path, runner: Runner) -> tuple[Path, str, str, dict | None]:
    """Clone the repository and check out the branch that this sync commits on."""
    try:
        url = kstack.git("-C", str(root), "remote", "get-url", "origin")
    except subprocess.CalledProcessError:
        url = f"https://github.com/{repository}.git"
    clone = workspace / "kstack"
    kstack.git("clone", "-q", url, str(clone))
    base = kstack.git("-C", str(clone), "symbolic-ref", "--short", "refs/remotes/origin/HEAD").split("/", 1)[1]
    pr = open_sync_pr(repository, runner)
    if pr:
        branch = pr["headRefName"]
        kstack.git("-C", str(clone), "fetch", "-q", "origin", f"{branch}:refs/remotes/origin/{branch}")
        kstack.git("-C", str(clone), "checkout", "-q", "-B", branch, f"origin/{branch}")
    else:
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d-%H%M")
        branch = f"{BRANCH_PREFIX}{stamp}"
        kstack.git("-C", str(clone), "checkout", "-q", "-b", branch, f"origin/{base}")
    return clone, branch, base, pr


def publish(
    clone: Path, repository: str, branch: str, base: str, pr: dict | None, body: str, runner: Runner
) -> str | None:
    """Commit and push the sync branch, then open or update its pull request."""
    if not branch.startswith(BRANCH_PREFIX) or branch == base:
        raise SystemExit(f"error: refusing to push to {branch}")
    kstack.git("-C", str(clone), "add", "-A")
    if subprocess.run(["git", "-C", str(clone), "diff", "--cached", "--quiet"]).returncode == 0:
        return None
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    kstack.git("-C", str(clone), "commit", "-q", "-m", f"Sync upstream skills {today}")
    kstack.git("-C", str(clone), "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    body_file = clone.parent / "pr-body.md"
    body_file.write_text(body, encoding="utf-8")
    if pr:
        runner(["gh", "pr", "comment", str(pr["number"]), "--repo", repository, "--body-file", str(body_file)], None)
        return pr["url"]
    return runner(
        ["gh", "pr", "create", "--repo", repository, "--base", base, "--head", branch,
         "--title", f"Sync upstream skills {today}", "--body-file", str(body_file)],
        None,
    ).splitlines()[-1]


# Command ----------------------------------------------------------------------


def sync(
    root: Path,
    *,
    dry_run: bool = False,
    open_pr: bool = True,
    install: bool = True,
    settings_path: Path = Path("~/.claude/settings.json"),
    agents_home: Path = Path("~/.agents"),
    runner: Runner = run,
    url_for: Callable[[str], str] = upstream_url,
    echo: Callable[[str], None] = print,
) -> int:
    settings_path = settings_path.expanduser()
    agents_home = agents_home.expanduser()
    with tempfile.TemporaryDirectory(prefix="kstack-sync-") as temp:
        workspace = Path(temp)
        repository = kstack.load_manifest(root)["repository"]
        clone = branch = base = pr = None
        if dry_run:
            work = workspace / "kstack"
            shutil.copytree(root, work, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        elif open_pr:
            clone, branch, base, pr = prepare_clone(root, repository, workspace, runner)
            work = clone
        else:
            work = root

        manifest = kstack.load_manifest(work)
        sources, untracked = collect_sources(manifest)
        upstream = workspace / "upstream"
        results = [check_source(work, manifest, source, upstream, url_for) for source in sources]
        candidates = {entry["name"] for entry in manifest["skills"] + manifest.get("optional", [])
                      if (agents_home / "skills" / entry["name"]).is_dir()}
        installed = installed_kstack_skills(manifest, agents_home, work, results, candidates)
        changed = any(result.changed for result in results)
        if changed:
            apply_results(work, manifest, results)

        for line in summary_lines(results, untracked):
            echo(line)
        for result in results:
            if result.error:
                echo(f"error: {result.source.name}: {result.error}")

        if changed and clone is not None:
            try:
                url = publish(clone, repository, branch, base, pr, pr_body(results, untracked), runner)
            except subprocess.CalledProcessError as exc:
                if 'push' not in exc.cmd or 'kstack-check:' not in (exc.stderr or ''):
                    raise
                # Keep the immutable proposal when the pre-push check stops the temporary clone.
                tip = kstack.git('-C', str(clone), 'rev-parse', 'HEAD')
                pending = 'refs/kstack/pending/' + tip
                kstack.git('-C', str(root), 'fetch', '--no-tags', '--no-write-fetch-head',
                           '--no-recurse-submodules', str(clone), f'{tip}:{pending}')
                raise SystemExit(f'Verification required for {branch}. Saved {pending}. '
                                 'Check out that ref in isolation and run kstack-check plan.') from None
            echo(f"Pull request: {url}" if url else "Pull request: no file changed")
            if not url:
                echo(pr_body(results, untracked))
        elif changed and dry_run:
            echo("Dry run: would commit these changes and open or update the sync pull request.")
            echo(pr_body(results, untracked).strip())
        elif changed:
            echo(f"Updated files in {work}.")
            echo(pr_body(results, untracked))
        elif any(result.reports for result in results):
            echo(pr_body(results, untracked))

        exempt = set(manifest.get(EXEMPT_KEY, []))
        for name in sorted(candidates - installed.keys()):
            echo(f"Unknown owner: {name}")
        added, removed = apply_overrides(settings_path, installed, exempt, dry_run=True)
        echo(f"Overrides: would add {len(added)}, would remove {len(removed)}.")
        for name in added:
            echo(f"  + {name}")
        for name in removed:
            echo(f"  - {name}")
        if not dry_run:
            apply_overrides(settings_path, installed, exempt)
    return 1 if any(result.error for result in results) else 0
