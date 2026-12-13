---
name: skill-install-verification
description: Use when verifying a skill pack installation, selected skill, family install, or upgrade preserves the expected files and dependencies.
---

# Skill install verification

Test installation in disposable directories. Never install into the user's real home or overwrite a custom skill for this check. Follow the repository's installer documentation and existing temporary-home tests. Use `working-agreement` for release evidence. Use `skill-evaluation` for model behaviour, when available.

## Prepare the evidence

1. Record the repository URL, exact checkout commit, dirty paths, installer version, host, and install commands. Record the expected source and pin for each selected skill. Local skills without a separate pin use the tested checkout commit.
2. Identify the documented install targets, selection flags, lock files, and update behaviour. Identify the actual destination for each command. Do not assume that a family installer also installs the core pack.
3. Read the manifest's dependency declarations if the repository provides them. Inspect required named skill calls and required relative links in the selected skills as well. Distinguish optional references, examples, and generated paths. Record each required companion and the evidence for it. If declarations are absent, state that fact and use the inspected requirements. Do not claim an exhaustive dependency audit from declarations alone.
4. Create a separate temporary home and project directory for each scenario. Set `HOME`, relevant config directories, and the working directory for every installer command. Disable telemetry where supported. Ensure no installer or smoke command can access real user settings. Use local fixture repositories and pinned installer versions where supported. If isolation or a required installer is unavailable, report the scenario as blocked.

## Run the matrix

1. Install the complete core pack into a clean temporary target. Compare the installed names against the manifest. Exclude documented link-only entries. Check each file against the expected checkout bytes and executable mode. Report missing and unexpected files.
2. Install one selected skill into a second clean target. Check its files and every required companion. A missing required sibling fails, even when the installer exits successfully. Record an exact install command for the missing sibling. Do not silently install other families.
3. Install one documented family into a third clean target. Check its selected names, source pins, payload bytes, permissions, and companions. For a pinned upstream installer, compare against the checked-out pinned source. Treat generated provenance files separately. Record their source and pin.
4. Create a fourth target with a customised existing skill. Record the bytes, file modes, symlink targets, and directory modes before running the documented upgrade. Run the upgrade in that target. Any changed or missing custom path fails. New paths may be valid, but check them against the documented update behaviour.
5. Run safe, non-destructive smoke commands for the installed scripts. Record the exact command, exit status, and relevant output for each. Do not invoke paid services or commands that write outside the temporary environment. If a command cannot run safely, mark it unknown and explain why. Do not call an unrun command a pass.

For kstack, `npx skills add` installs core skills and `python3 scripts/install.py --optional <family>` installs an optional family. Check the current `INSTALL.md` before choosing flags. Run the repository's temporary-home tests as supporting evidence, not as a substitute for the four scenarios. The optional installer preserves existing folders. Other installers may behave differently.

## Record and compare a custom copy

Run the bundled verifier with Python 3.10 or newer. Set `SKILL_DIR` to the absolute path of this installed skill directory. Pass the installed skills directory, not its parent. Store snapshots outside the repository. Add `--require NAME` once for each required sibling.

```sh
python3 "$SKILL_DIR/verify.py" snapshot /tmp/example-home/.agents/skills /tmp/before.json --require sibling
python3 "$SKILL_DIR/verify.py" check /tmp/example-home/.agents/skills /tmp/before.json
```

Run `snapshot` before the upgrade and `check` after it. A nonzero status fails the preservation check. The snapshot records SHA-256 hashes, permission modes, symlink targets, and required siblings. `check` permits new paths, so inspect additions separately. The snapshot does not prove the source pin or run smoke commands. Record those results separately.

For clean installs, use the same verifier to record the installed tree and compare it with an independently recorded expected payload. Check extra paths separately. Generated metadata and installer-specific paths need explicit expected results. Do not compare a tree to its own snapshot as proof of source equality.

## Report

For each scenario, report the command, target, expected and installed pin, file hash comparison, executable and permission comparison, required companions, smoke results, and pass, fail, or blocked result. Record the tested checkout and dirty paths. Include evidence paths and installer output. A missing required sibling or changed custom file is a failure. Mark an unavailable pin, untested scenario, or unrun smoke command unknown. Do not describe an incomplete matrix as verified.
