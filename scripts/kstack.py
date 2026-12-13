#!/usr/bin/env python3
"""Curate kstack: select, vendor and catalog the skills in this repository.

kstack.json is the single source of truth. It lists the upstream families
kstack accepts and every skill the repository ships.

Commands:
  select   Rebuild the upstream skill list from an installed-skill lock file.
           Only skills whose source matches a family pattern are kept.
  vendor   Copy each upstream skill folder into skills/ at the upstream HEAD,
           write its UPSTREAM.md provenance note, and remove every folder
           under skills/ that the manifest does not list. A frontmatter
           value that is not valid YAML is put in quotes, and UPSTREAM.md
           records it. A skill whose upstream licence does not allow
           redistribution is not copied. It is listed as link-only.
  render   Write CATALOG.md and the skill table in README.md.
  sync     Daily: check every tracked upstream source for changed and new
           skills, refresh skills/ and the docs, open or update one sync
           pull request and write user-invocable-only
           skillOverrides. See scripts/kstack_sync.py.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
IGNORED_NAMES = {".git", "__pycache__", ".DS_Store"}
UPSTREAM_NOTE = "UPSTREAM.md"
TABLE_START = "<!-- kstack:skills:start -->"
TABLE_END = "<!-- kstack:skills:end -->"
REDISTRIBUTABLE = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC"}
# These fragments and internal notes are not standalone core skills.
EXCLUDED_SKILLS = {
    "cache-architecture",
    "compact-adviser",
    "provider-adapters",
    "provider-onboarding",
    "quota-interpretation",
    "release-ci",
}


# Manifest -------------------------------------------------------------------


def load_manifest(root: Path) -> dict:
    return json.loads((root / "kstack.json").read_text(encoding="utf-8"))


def save_manifest(root: Path, manifest: dict) -> None:
    manifest["skills"].sort(key=lambda skill: skill["name"].casefold())
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    (root / "kstack.json").write_text(text, encoding="utf-8")


def family_for(manifest: dict, source: str) -> dict | None:
    for family in manifest["families"]:
        if any(fnmatch.fnmatchcase(source, pattern) for pattern in family["sources"]):
            return family
    return None


# select ---------------------------------------------------------------------


def select(root: Path, lock_path: Path) -> list[str]:
    manifest = load_manifest(root)
    lock = json.loads(lock_path.read_text(encoding="utf-8")).get("skills", {})
    previous = {skill["name"]: skill for skill in manifest["skills"]}
    own_source = manifest["repository"]
    selected = [skill for skill in manifest["skills"] if skill["source"] == own_source]
    names = {skill["name"] for skill in selected}
    for entry in lock.values():
        source = entry.get("source", "")
        skill_path = entry.get("skillPath", "")
        if source == own_source or not family_for(manifest, source) or not skill_path:
            continue
        path = str(Path(skill_path).parent)
        name = Path(path).name
        if name in EXCLUDED_SKILLS:
            continue
        if name in names:
            raise SystemExit(f"error: two skills share the folder name {name!r}")
        names.add(name)
        skill = {"name": name, "source": source, "path": path}
        old = previous.get(name, {})
        for key in ("commit", "license", "summary"):
            if old.get("source") == source and key in old:
                skill[key] = old[key]
        selected.append(skill)
    manifest["skills"] = selected
    save_manifest(root, manifest)
    return sorted(names)


# vendor ---------------------------------------------------------------------


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def checkout(upstream_root: Path, source: str, cache: dict[str, Path]) -> Path:
    if source in cache:
        return cache[source]
    target = upstream_root / source.replace("/", "__")
    if not target.is_dir():
        upstream_root.mkdir(parents=True, exist_ok=True)
        git("clone", "--quiet", "--depth", "1", f"https://github.com/{source}", str(target))
    cache[source] = target
    return target


def is_license_name(name: str) -> bool:
    return bool(re.fullmatch(r"(?i)(?:licen[cs]e|copying)(?:[._-].*)?", name))


def license_files(repo: Path, skill_dir: Path | None = None) -> list[Path]:
    directory = skill_dir if skill_dir is not None else repo
    while directory == repo or repo in directory.parents:
        if not directory.is_dir():
            directory = directory.parent
            continue
        candidates = [candidate for candidate in sorted(directory.iterdir())
                      if candidate.is_file() and is_license_name(candidate.name)]
        if candidates:
            return candidates
        if directory == repo:
            break
        directory = directory.parent
    return []


MIT_BODY = '''Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.'''


LICENSE_TEXTS = {'Apache-2.0': 'Apache License\n'
               'Version 2.0, January 2004\n'
               'http://www.apache.org/licenses/\n'
               '\n'
               'TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION\n'
               '\n'
               '1. Definitions.\n'
               '\n'
               '"License" shall mean the terms and conditions for use, reproduction, and '
               'distribution as defined by Sections 1 through 9 of this document.\n'
               '\n'
               '"Licensor" shall mean the copyright owner or entity authorized by the copyright '
               'owner that is granting the License.\n'
               '\n'
               '"Legal Entity" shall mean the union of the acting entity and all other entities '
               'that control, are controlled by, or are under common control with that entity. For '
               'the purposes of this definition, "control" means (i) the power, direct or '
               'indirect, to cause the direction or management of such entity, whether by contract '
               'or otherwise, or (ii) ownership of fifty percent (50%) or more of the outstanding '
               'shares, or (iii) beneficial ownership of such entity.\n'
               '\n'
               '"You" (or "Your") shall mean an individual or Legal Entity exercising permissions '
               'granted by this License.\n'
               '\n'
               '"Source" form shall mean the preferred form for making modifications, including '
               'but not limited to software source code, documentation source, and configuration '
               'files.\n'
               '\n'
               '"Object" form shall mean any form resulting from mechanical transformation or '
               'translation of a Source form, including but not limited to compiled object code, '
               'generated documentation, and conversions to other media types.\n'
               '\n'
               '"Work" shall mean the work of authorship, whether in Source or Object form, made '
               'available under the License, as indicated by a copyright notice that is included '
               'in or attached to the work (an example is provided in the Appendix below).\n'
               '\n'
               '"Derivative Works" shall mean any work, whether in Source or Object form, that is '
               'based on (or derived from) the Work and for which the editorial revisions, '
               'annotations, elaborations, or other modifications represent, as a whole, an '
               'original work of authorship. For the purposes of this License, Derivative Works '
               'shall not include works that remain separable from, or merely link (or bind by '
               'name) to the interfaces of, the Work and Derivative Works thereof.\n'
               '\n'
               '"Contribution" shall mean any work of authorship, including the original version '
               'of the Work and any modifications or additions to that Work or Derivative Works '
               'thereof, that is intentionally submitted to Licensor for inclusion in the Work by '
               'the copyright owner or by an individual or Legal Entity authorized to submit on '
               'behalf of the copyright owner. For the purposes of this definition, "submitted" '
               'means any form of electronic, verbal, or written communication sent to the '
               'Licensor or its representatives, including but not limited to communication on '
               'electronic mailing lists, source code control systems, and issue tracking systems '
               'that are managed by, or on behalf of, the Licensor for the purpose of discussing '
               'and improving the Work, but excluding communication that is conspicuously marked '
               'or otherwise designated in writing by the copyright owner as "Not a '
               'Contribution."\n'
               '\n'
               '"Contributor" shall mean Licensor and any individual or Legal Entity on behalf of '
               'whom a Contribution has been received by Licensor and subsequently incorporated '
               'within the Work.\n'
               '\n'
               '2. Grant of Copyright License. Subject to the terms and conditions of this '
               'License, each Contributor hereby grants to You a perpetual, worldwide, '
               'non-exclusive, no-charge, royalty-free, irrevocable copyright license to '
               'reproduce, prepare Derivative Works of, publicly display, publicly perform, '
               'sublicense, and distribute the Work and such Derivative Works in Source or Object '
               'form.\n'
               '\n'
               '3. Grant of Patent License. Subject to the terms and conditions of this License, '
               'each Contributor hereby grants to You a perpetual, worldwide, non-exclusive, '
               'no-charge, royalty-free, irrevocable (except as stated in this section) patent '
               'license to make, have made, use, offer to sell, sell, import, and otherwise '
               'transfer the Work, where such license applies only to those patent claims '
               'licensable by such Contributor that are necessarily infringed by their '
               'Contribution(s) alone or by combination of their Contribution(s) with the Work to '
               'which such Contribution(s) was submitted. If You institute patent litigation '
               'against any entity (including a cross-claim or counterclaim in a lawsuit) alleging '
               'that the Work or a Contribution incorporated within the Work constitutes direct or '
               'contributory patent infringement, then any patent licenses granted to You under '
               'this License for that Work shall terminate as of the date such litigation is '
               'filed.\n'
               '\n'
               '4. Redistribution. You may reproduce and distribute copies of the Work or '
               'Derivative Works thereof in any medium, with or without modifications, and in '
               'Source or Object form, provided that You meet the following conditions:\n'
               '\n'
               '     (a) You must give any other recipients of the Work or Derivative Works a copy '
               'of this License; and\n'
               '\n'
               '     (b) You must cause any modified files to carry prominent notices stating that '
               'You changed the files; and\n'
               '\n'
               '     (c) You must retain, in the Source form of any Derivative Works that You '
               'distribute, all copyright, patent, trademark, and attribution notices from the '
               'Source form of the Work, excluding those notices that do not pertain to any part '
               'of the Derivative Works; and\n'
               '\n'
               '     (d) If the Work includes a "NOTICE" text file as part of its distribution, '
               'then any Derivative Works that You distribute must include a readable copy of the '
               'attribution notices contained within such NOTICE file, excluding those notices '
               'that do not pertain to any part of the Derivative Works, in at least one of the '
               'following places: within a NOTICE text file distributed as part of the Derivative '
               'Works; within the Source form or documentation, if provided along with the '
               'Derivative Works; or, within a display generated by the Derivative Works, if and '
               'wherever such third-party notices normally appear. The contents of the NOTICE file '
               'are for informational purposes only and do not modify the License. You may add '
               'Your own attribution notices within Derivative Works that You distribute, '
               'alongside or as an addendum to the NOTICE text from the Work, provided that such '
               'additional attribution notices cannot be construed as modifying the License.\n'
               '\n'
               '     You may add Your own copyright statement to Your modifications and may '
               'provide additional or different license terms and conditions for use, '
               'reproduction, or distribution of Your modifications, or for any such Derivative '
               'Works as a whole, provided Your use, reproduction, and distribution of the Work '
               'otherwise complies with the conditions stated in this License.\n'
               '\n'
               '5. Submission of Contributions. Unless You explicitly state otherwise, any '
               'Contribution intentionally submitted for inclusion in the Work by You to the '
               'Licensor shall be under the terms and conditions of this License, without any '
               'additional terms or conditions. Notwithstanding the above, nothing herein shall '
               'supersede or modify the terms of any separate license agreement you may have '
               'executed with Licensor regarding such Contributions.\n'
               '\n'
               '6. Trademarks. This License does not grant permission to use the trade names, '
               'trademarks, service marks, or product names of the Licensor, except as required '
               'for reasonable and customary use in describing the origin of the Work and '
               'reproducing the content of the NOTICE file.\n'
               '\n'
               '7. Disclaimer of Warranty. Unless required by applicable law or agreed to in '
               'writing, Licensor provides the Work (and each Contributor provides its '
               'Contributions) on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, '
               'either express or implied, including, without limitation, any warranties or '
               'conditions of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A '
               'PARTICULAR PURPOSE. You are solely responsible for determining the appropriateness '
               'of using or redistributing the Work and assume any risks associated with Your '
               'exercise of permissions under this License.\n'
               '\n'
               '8. Limitation of Liability. In no event and under no legal theory, whether in tort '
               '(including negligence), contract, or otherwise, unless required by applicable law '
               '(such as deliberate and grossly negligent acts) or agreed to in writing, shall any '
               'Contributor be liable to You for damages, including any direct, indirect, special, '
               'incidental, or consequential damages of any character arising as a result of this '
               'License or out of the use or inability to use the Work (including but not limited '
               'to damages for loss of goodwill, work stoppage, computer failure or malfunction, '
               'or any and all other commercial damages or losses), even if such Contributor has '
               'been advised of the possibility of such damages.\n'
               '\n'
               '9. Accepting Warranty or Additional Liability. While redistributing the Work or '
               'Derivative Works thereof, You may choose to offer, and charge a fee for, '
               'acceptance of support, warranty, indemnity, or other liability obligations and/or '
               'rights consistent with this License. However, in accepting such obligations, You '
               'may act only on Your own behalf and on Your sole responsibility, not on behalf of '
               'any other Contributor, and only if You agree to indemnify, defend, and hold each '
               'Contributor harmless for any liability incurred by, or claims asserted against, '
               'such Contributor by reason of your accepting any such warranty or additional '
               'liability.\n'
               '\n'
               'END OF TERMS AND CONDITIONS\n'
               '\n'
               'APPENDIX: How to apply the Apache License to your work.\n'
               '\n'
               'To apply the Apache License to your work, attach the following boilerplate notice, '
               'with the fields enclosed by brackets "[]" replaced with your own identifying '
               "information. (Don't include the brackets!)  The text should be enclosed in the "
               'appropriate comment syntax for the file format. We also recommend that a file or '
               'class name and description of purpose be included on the same "printed page" as '
               'the copyright notice for easier identification within third-party archives.\n'
               '\n'
               'Copyright [yyyy] [name of copyright owner]\n'
               '\n'
               'Licensed under the Apache License, Version 2.0 (the "License");\n'
               'you may not use this file except in compliance with the License.\n'
               'You may obtain a copy of the License at\n'
               '\n'
               'http://www.apache.org/licenses/LICENSE-2.0\n'
               '\n'
               'Unless required by applicable law or agreed to in writing, software\n'
               'distributed under the License is distributed on an "AS IS" BASIS,\n'
               'WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.\n'
               'See the License for the specific language governing permissions and\n'
               'limitations under the License.\n',
 'ISC': 'ISC License\n'
        '\n'
        'Copyright <year> <owner> \n'
        '\n'
        'Permission to use, copy, modify, and/or distribute this software for any purpose with or '
        'without fee is hereby granted, provided that the above copyright notice and this '
        'permission notice appear in all copies.\n'
        '\n'
        'THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO '
        'THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO '
        'EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL '
        'DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN '
        'AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN '
        'CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.\n',
 'BSD-2-Clause': 'Copyright (c) <year> <owner> \n'
                 '\n'
                 'Redistribution and use in source and binary forms, with or without modification, '
                 'are permitted provided that the following conditions are met:\n'
                 '\n'
                 '1. Redistributions of source code must retain the above copyright notice, this '
                 'list of conditions and the following disclaimer.\n'
                 '\n'
                 '2. Redistributions in binary form must reproduce the above copyright notice, '
                 'this list of conditions and the following disclaimer in the documentation and/or '
                 'other materials provided with the distribution.\n'
                 '\n'
                 'THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND '
                 'ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED '
                 'WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE '
                 'DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR '
                 'ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES '
                 '(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; '
                 'LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON '
                 'ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT '
                 '(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS '
                 'SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.\n',
 'BSD-3-Clause': 'Copyright (c) <year> <owner>. \n'
                 '\n'
                 'Redistribution and use in source and binary forms, with or without modification, '
                 'are permitted provided that the following conditions are met:\n'
                 '\n'
                 '1. Redistributions of source code must retain the above copyright notice, this '
                 'list of conditions and the following disclaimer.\n'
                 '\n'
                 '2. Redistributions in binary form must reproduce the above copyright notice, '
                 'this list of conditions and the following disclaimer in the documentation and/or '
                 'other materials provided with the distribution.\n'
                 '\n'
                 '3. Neither the name of the copyright holder nor the names of its contributors '
                 'may be used to endorse or promote products derived from this software without '
                 'specific prior written permission.\n'
                 '\n'
                 'THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND '
                 'ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED '
                 'WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE '
                 'DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR '
                 'ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES '
                 '(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; '
                 'LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON '
                 'ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT '
                 '(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS '
                 'SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.\n'}


def valid_license_header(header: list[str], license_id: str) -> bool:
    title = rf"(?i)(?:the )?{re.escape(license_id)} licen[cs]e(?: \({re.escape(license_id)}\))?"
    copyright_line = r"(?i:copyright(?: \(c\)| ©)?) +[0-9]{4}(?: *[-,] *[0-9]{4})* +(?P<holder>[a-zA-Z0-9][a-zA-Z0-9.,&'’() -]{0,119}?)\.?"
    restriction = r"(?i)\b(?:licen[cs]e|permission|permitted|prohibit\w*|restrict\w*|except\w*|only|not|no|non-commercial|commercial|compet\w*|shall|may|must|copying|forbidden|disallowed|redistribution|banned|resale|allowed)\b"
    def valid_copyright(line: str) -> bool:
        line = re.sub(r"(?i)\.? +all rights reserved\.{1,2}$", "", line)
        match = re.fullmatch(copyright_line, line)
        if not match:
            return False
        holder = match.group("holder")
        holder_without_suffixes = re.sub(r"(?i)\b(?:inc|ltd|co|corp)\.", "", holder)
        return not re.search(restriction, holder) and not re.search(r"[.;:]|\s-\s", holder_without_suffixes)

    return bool(header) and all(
        re.fullmatch(title, line) or valid_copyright(line) for line in header
    )


def normalize_license(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def license_marker(text: str, marker: str):
    words = re.findall(r"\w+", marker)
    return re.search(r"\b" + r"\W+".join(map(re.escape, words)) + r"\b", text, re.IGNORECASE)


def detect_license(text: str) -> str:
    normalized = normalize_license(text)
    for license_id, template in LICENSE_TEXTS.items():
        if normalized == normalize_license(template):
            return license_id
        if license_id == "Apache-2.0":
            core = template.partition("APPENDIX: How to apply")[0]
            if normalized == normalize_license(core):
                return license_id
            placeholder = "Copyright [yyyy] [name of copyright owner]"
            appendix = license_marker(text, "Licensed under the Apache License")
            if appendix:
                input_before, input_after = text[:appendix.start()], text[appendix.end():]
                lines = input_before.rstrip().splitlines()
                if lines and valid_license_header([lines[-1].strip()], license_id):
                    candidate = "\n".join(lines[:-1]) + "\n" + placeholder + "\nLicensed under the Apache License" + input_after
                    if normalize_license(candidate) == normalize_license(template):
                        return license_id
            continue
        body_marker = "Permission to use, copy, modify, and/or distribute" if license_id == "ISC" else "Redistribution and use in source and binary forms"
        marker = license_marker(text, body_marker)
        if not marker:
            continue
        prefix, body = text[:marker.start()], text[marker.start():]
        template_body = template.partition(body_marker)[1] + template.partition(body_marker)[2]
        header = [line.strip() for line in prefix.splitlines() if line.strip()]
        if license_id == "BSD-3-Clause" and valid_license_header(header, license_id):
            for line in header:
                match = re.fullmatch(r"(?i:copyright(?: \(c\)| ©)?|\(c\)|©) +[0-9]{4}(?: *[-,] *[0-9]{4})* +(.+?)\.?", line)
                if match:
                    body = re.sub(r"\bneither\W+the\W+name\W+of\W+" + r"\W+".join(map(re.escape, re.findall(r"\w+", match.group(1)))) + r"\W+nor\b", "Neither the name of the copyright holder nor", body, count=1, flags=re.IGNORECASE)
        if valid_license_header(header, license_id) and normalize_license(body) == normalize_license(template_body):
            return license_id
    marker = license_marker(text, "Permission is hereby granted, free of charge")
    header = [line.strip() for line in text[:marker.start()].splitlines() if line.strip()] if marker else []
    if (marker and valid_license_header(header, "MIT")
            and normalize_license(text[marker.start():]) == normalize_license(MIT_BODY)):
        return "MIT"
    return "unknown"


def skill_license(repo: Path, skill_dir: Path) -> tuple[str, str]:
    found = license_files(repo, skill_dir)
    texts = [path.read_text(encoding="utf-8") for path in found]
    text = "\n\n".join(item.rstrip() for item in texts)
    if not texts:
        return "none", text
    license_id = detect_license(texts[0])
    for item in texts:
        item_id = detect_license(item)
        if item_id not in REDISTRIBUTABLE:
            return item_id, text
    for directory, _, files in os.walk(skill_dir, followlinks=True):
        for name in files:
            if not is_license_name(name):
                continue
            nested = Path(directory) / name
            nested_id = detect_license(nested.read_text(encoding="utf-8"))
            if nested_id not in REDISTRIBUTABLE:
                return nested_id, text
    return license_id, text


def ignore_entries(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in IGNORED_NAMES}


def quote_plain_scalars(skill_file: Path) -> list[str]:
    """Quote frontmatter values that strict YAML parsers reject.

    A plain scalar that contains ": " or " #" is not valid YAML. Some
    installers then skip the skill. Return the keys that were quoted.
    """
    text = skill_file.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return []
    parts = text.split("---", 2)
    if len(parts) < 3:
        return []
    lines = parts[1].split("\n")
    quoted: list[str] = []
    for index, line in enumerate(lines):
        match = re.match(r"^([A-Za-z_][\w-]*):[ \t]+(.+)$", line)
        if not match:
            continue
        key, value = match.group(1), match.group(2).rstrip()
        if value[0] in "\"'|>[{&*!" or (": " not in value and " #" not in value):
            continue
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        lines[index] = f'{key}: "{escaped}"'
        quoted.append(key)
    if quoted:
        skill_file.write_text("---".join([parts[0], "\n".join(lines), parts[2]]), encoding="utf-8")
    return quoted


def upstream_note(skill: dict, commit: str, license_id: str, license_text: str, quoted: list[str]) -> str:
    url = f"https://github.com/{skill['source']}/tree/{commit}/{skill['path']}"
    if quoted:
        keys = ", ".join(f"`{key}`" for key in quoted)
        change = (
            f"kstack adds this file. kstack also puts the {keys} value of the `SKILL.md` frontmatter "
            "in quotes, because the upstream value is not valid YAML. Nothing else changes.\n"
        )
    else:
        change = "kstack adds only this file.\n"
    return (
        "# Upstream\n\n"
        f"This folder is a copy of `{skill['path']}` from [{skill['source']}]({url}) "
        f"at commit `{commit[:7]}`.\n"
        f"{change}"
        "Report problems with the skill upstream.\n\n"
        f"## Licence: {license_id}\n\n"
        "The upstream licence text follows without change.\n\n"
        "```text\n"
        f"{license_text.rstrip()}\n"
        "```\n"
    )


def replace_tree(staged: Path, target: Path, finish=None) -> None:
    backup_dir = Path(tempfile.mkdtemp(prefix=".kstack-backup-", dir=target.parent))
    backup = backup_dir / "old"
    had_target = target.exists()
    try:
        if had_target:
            target.rename(backup)
        try:
            staged.rename(target)
            if finish is not None:
                finish()
        except BaseException:
            if had_target:
                try:
                    if target.exists():
                        shutil.rmtree(target)
                    backup.rename(target)
                except BaseException as error:
                    raise RuntimeError(f"error: restore failed; backup retained at {backup}") from error
            elif target.exists():
                shutil.rmtree(target)
            raise
    finally:
        if not backup.exists():
            shutil.rmtree(backup_dir)
    if backup.exists():
        shutil.rmtree(backup_dir)


def vendor_skill(skills_dir: Path, skill: dict, repo: Path) -> bool:
    """Copy one skill and record its checkout and redistribution licence."""
    source_dir = repo / skill["path"]
    if not (source_dir / "SKILL.md").is_file():
        raise SystemExit(f"error: {skill['source']} has no SKILL.md under {skill['path']}")
    license_id, license_text = skill_license(repo, source_dir)
    commit = git("-C", str(repo), "rev-parse", "HEAD")
    target = skills_dir / skill["name"]
    if license_id not in REDISTRIBUTABLE:
        if target.exists():
            shutil.rmtree(target)
        skill.update(commit=commit, license=license_id)
        return False

    with tempfile.TemporaryDirectory(prefix=".kstack-vendor-", dir=skills_dir) as temp:
        staged = Path(temp) / "new"
        shutil.copytree(source_dir, staged, symlinks=False, ignore=ignore_entries)
        quoted = quote_plain_scalars(staged / "SKILL.md")
        note = upstream_note(skill, commit, license_id, license_text, quoted)
        (staged / UPSTREAM_NOTE).write_text(note, encoding="utf-8")
        replace_tree(staged, target)
    skill.update(commit=commit, license=license_id)
    return True


@contextmanager
def staged_refresh(root: Path, manifest: dict):
    skills_dir = root / "skills"
    with tempfile.TemporaryDirectory(prefix=".kstack-refresh-", dir=root) as temp:
        staging_root = Path(temp)
        staged_skills = staging_root / "skills"
        if skills_dir.exists():
            shutil.copytree(skills_dir, staged_skills, symlinks=True)
        else:
            staged_skills.mkdir()
        yield staged_skills
        save_manifest(staging_root, manifest)
        replace_tree(staged_skills, skills_dir, lambda: (staging_root / "kstack.json").replace(root / "kstack.json"))


def vendor(root: Path, upstream_root: Path) -> tuple[int, list[str], list[str]]:
    manifest = load_manifest(root)
    cache: dict[str, Path] = {}
    copied = 0
    link_only: list[str] = []
    with staged_refresh(root, manifest) as staged_skills:
        for skill in manifest["skills"]:
            if skill["source"] == manifest["repository"]:
                continue
            repo = checkout(upstream_root, skill["source"], cache)
            if vendor_skill(staged_skills, skill, repo):
                copied += 1
            else:
                link_only.append(skill["name"])

        shipped = {skill["name"] for skill in manifest["skills"] if skill["name"] not in link_only}
        removed: list[str] = []
        for entry in sorted(staged_skills.iterdir()):
            if entry.name not in shipped:
                removed.append(entry.name)
                shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
        for name in sorted(shipped):
            if not (staged_skills / name / "SKILL.md").is_file():
                raise SystemExit(f"error: skills/{name}/SKILL.md is missing")
    return copied, link_only, removed


# render ---------------------------------------------------------------------


def frontmatter_value(text: str, key: str) -> str | None:
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    lines = parts[1].splitlines()
    prefix = f"{key}:"
    for index, line in enumerate(lines):
        if not line.startswith(prefix):
            continue
        value = line[len(prefix) :].strip()
        if value in {"", ">", ">-", "|", "|-"}:
            continuation: list[str] = []
            for next_line in lines[index + 1 :]:
                if next_line and not next_line[0].isspace():
                    break
                if next_line.strip():
                    continuation.append(next_line.strip())
            return " ".join(continuation) or None
        if len(value) > 1 and value[0] == value[-1] == '"':
            return value[1:-1].replace('\\"', '"') or None
        if len(value) > 1 and value[0] == value[-1] == "'":
            return value[1:-1].replace("''", "'") or None
        return value or None
    return None


def clean_cell(value: str) -> str:
    value = value.replace("\u2014", "-").replace("\u2013", "-")
    return re.sub(r"\s+", " ", value).strip().replace("|", r"\|")


def first_sentence(value: str, limit: int = 140) -> str:
    sentence = ""
    for match in re.finditer(r".+?[.!?](?=\s|$)", value):
        sentence = value[: match.end()].strip()
        if len(sentence) >= 20:
            break
    sentence = sentence or value
    if len(sentence) > limit:
        sentence = sentence[: limit - 3].rsplit(" ", 1)[0] + "..."
    return sentence


def describe(root: Path, skill: dict, manifest: dict) -> str:
    skill_file = root / "skills" / skill["name"] / "SKILL.md"
    if skill_file.is_file():
        text = skill_file.read_text(encoding="utf-8", errors="replace")
        description = frontmatter_value(text, "description")
        if description:
            return clean_cell(description)
    return clean_cell(skill.get("summary", "Link-only. Read the upstream SKILL.md."))


def source_link(skill: dict, manifest: dict) -> str:
    if skill["source"] == manifest["repository"]:
        return "kstack"
    commit = skill.get("commit", "HEAD")
    return f"[{skill['source']}](https://github.com/{skill['source']}/tree/{commit}/{skill['path']})"


def skill_link(root: Path, skill: dict) -> str:
    if (root / "skills" / skill["name"] / "SKILL.md").is_file():
        return f"[`{skill['name']}`](skills/{skill['name']}/)"
    return f"`{skill['name']}` (link-only)"


def ordered(manifest: dict) -> list[tuple[dict, dict]]:
    families = manifest["families"]
    rows = []
    for skill in manifest["skills"]:
        family = family_for(manifest, skill["source"])
        if family is None:
            raise SystemExit(f"error: {skill['name']} has a source outside every family")
        rows.append((family, skill))
    return sorted(rows, key=lambda row: (families.index(row[0]), row[1]["name"].casefold()))


def invocation_modes(root: Path, skill: dict, manifest: dict) -> tuple[str, str, str]:
    folder = root / "skills" / skill["name"]
    skill_file = folder / "SKILL.md"
    if not skill_file.is_file():
        return ("unknown", "unknown", "unknown")
    body = skill_file.read_text(encoding="utf-8", errors="replace")
    manual = frontmatter_value(body, "disable-model-invocation") == "true"
    hidden = frontmatter_value(body, "user-invocable") == "false"
    claude = "explicit-only" if manual else "auto"
    if hidden:
        claude += " (background)"
    policy = folder / "agents" / "openai.yaml"
    yaml = policy.read_text(encoding="utf-8", errors="replace") if policy.is_file() else ""
    codex = "explicit-only" if re.search(r"^\s+allow_implicit_invocation:\s*false\s*(?:#.*)?$", yaml, re.MULTILINE) else "auto"
    after = claude if skill["name"] in manifest.get("agent_invocable", []) else "explicit-only"
    return claude, codex, after


def render_catalog(root: Path, manifest: dict) -> str:
    included = sum((root / "skills" / skill["name"] / "SKILL.md").is_file() for skill in manifest["skills"])
    linked = len(manifest["skills"]) - included
    lines = [
        "# Skill catalog",
        "",
        f"kstack has {included} included skill{'s' if included != 1 else ''} and "
        f"{linked} link-only skill{'s' if linked != 1 else ''}. This file is generated by "
        "`python3 scripts/kstack.py render` from `kstack.json` and each `SKILL.md`.",
        "Each vendored folder has an `UPSTREAM.md` with its source commit and licence.",
        "",
        "| Skill | Family | What it does | Source | Licence |",
        "|---|---|---|---|---|",
    ]
    for family, skill in ordered(manifest):
        license_id = "kstack" if skill["source"] == manifest["repository"] else skill.get("license", "?")
        lines.append(
            f"| {skill_link(root, skill)} | {family['name']} | {describe(root, skill, manifest)} "
            f"| {source_link(skill, manifest)} | {license_id} |"
        )
    lines.extend([
        "", "## Invocation modes", "",
        "These modes describe installed core skills with clean host settings. Auto means the host may invoke a skill, but it may still decline a matching prompt.",
        "Explicit-only policies and sync overrides prevent automatic invocation. Claude after sync assumes sync verified the installed skill, it has no existing override and it is not exempt. See [Daily sync](INSTALL.md#daily-sync) for ownership checks.",
        "Sync scans `~/.agents/skills` by default, not project-only installations. Existing settings can change these modes.",
        "Claude background means the skill is hidden from direct user invocation. Overrides can change visibility. Codex reads `agents/openai.yaml`.",
        "Link-only skills have unknown policy. Other hosts and optional skills are not evaluated here.", "",
        "| Skill | Claude (clean) | Codex (clean) | Claude (after sync) |",
        "|---|---|---|---|",
    ])
    for _, skill in ordered(manifest):
        modes = invocation_modes(root, skill, manifest)
        lines.append(f"| {skill_link(root, skill)} | {' | '.join(modes)} |")
    optional = manifest.get("optional", [])
    if optional:
        lines.extend(["", "## Optional skills", "", "These upstream skills are installed only when requested. Link-only skills lack a recognised redistributable licence at the pinned commit. A licence of `none` means no applicable licence file was found.", "", "| Skill | Family | Source | Licence |", "|---|---|---|---|"])
        for skill in optional:
            name = f"`{skill['name']}`" + (" (link-only)" if skill["license"] not in REDISTRIBUTABLE else "")
            lines.append(f"| {name} | {', '.join(optional_families(skill))} | {source_link(skill, manifest)} | {skill['license']} |")
    return "\n".join(lines) + "\n"


def render_readme_table(root: Path, manifest: dict) -> str:
    lines = ["| Skill | Purpose | Source |", "|---|---|---|"]
    for family, skill in ordered(manifest):
        purpose = first_sentence(describe(root, skill, manifest))
        lines.append(f"| {skill_link(root, skill)} | {purpose} | {family['name']} |")
    return "\n".join(lines)


def optional_families(skill: dict) -> list[str]:
    return [skill["family"], *skill.get("additional_families", [])]


def validate_optional_destinations(manifest: dict) -> None:
    taken = {skill["name"] for skill in manifest.get("skills", [])}
    for skill in manifest.get("optional", []):
        name = skill["name"]
        if name in taken:
            raise SystemExit(f"error: duplicate optional destination: {name}")
        taken.add(name)


def render_routing_core(root: Path, manifest: dict, previous: str) -> str:
    rows = {}
    for line in previous.splitlines():
        match = re.match(r"\| \[([^]]+)\]\([^)]+\) \|", line)
        if match:
            rows[match.group(1)] = line
    lines = ["| Skill | Task | Compare |", "|---|---|---|"]
    for skill in sorted(manifest["skills"], key=lambda item: item["name"].casefold()):
        name = skill["name"]
        if (root / "skills" / name / "SKILL.md").is_file():
            lines.append(rows.get(name, f"| [{name}](../skills/{name}/SKILL.md) | {first_sentence(describe(root, skill, manifest))} | - |"))
    return "\n".join(lines)


def render_routing_optional(root: Path, manifest: dict) -> str:
    lines = ["## Core link-only skills", "", "These skills are available upstream.", "", "| Skill | Task | Compare |", "|---|---|---|"]
    for skill in sorted(manifest["skills"], key=lambda item: item["name"].casefold()):
        if not (root / "skills" / skill["name"] / "SKILL.md").is_file():
            url = f"https://github.com/{skill['source']}/tree/{skill['commit']}/{skill['path']}"
            lines.append(f"| [{skill['name']}]({url}) | {first_sentence(describe(root, skill, manifest))} | - |")
    lines += ["", "## Optional skills", "", "These skills are opt-in. Install a family with `python3 scripts/install.py --optional FAMILY`. Link-only skills are not installed by the optional installer.", "", "| Skill | Install family | Availability | Task |", "|---|---|---|---|"]
    for skill in sorted(manifest.get("optional", []), key=lambda item: item["name"].casefold()):
        url = f"https://github.com/{skill['source']}/tree/{skill['commit']}/{skill['path']}"
        availability = "Installable" if skill["license"] in REDISTRIBUTABLE else "Link-only"
        task = first_sentence(clean_cell(skill.get("summary", "Read the upstream skill.")))
        lines.append(f"| [{skill['name']}]({url}) | {', '.join(optional_families(skill))} | {availability} | {task} |")
    return "\n".join(lines)


def render(root: Path) -> int:
    manifest = load_manifest(root)
    validate_optional_destinations(manifest)
    index_path = root / "docs" / "routing-index.md"
    if index_path.is_file():
        index = index_path.read_text(encoding="utf-8")
        head, rest = index.split("<!-- core-skills:start -->", 1)
        core, rest = rest.split("<!-- core-skills:end -->", 1)
        index = head + "<!-- core-skills:start -->\n" + render_routing_core(root, manifest, core) + "\n<!-- core-skills:end -->" + rest
        start, rest = index.split("<!-- optional-skills:start -->", 1)
        _, end = rest.split("<!-- optional-skills:end -->", 1)
        index = start + "<!-- optional-skills:start -->\n" + render_routing_optional(root, manifest) + "\n<!-- optional-skills:end -->" + end
        skills = {skill["name"]: skill for skill in manifest["skills"]}
        def resolve_reference(match):
            label, name = (match.group(1), match.group(2)) if match.group(1) is not None else (match.group(4), match.group(3))
            skill = skills.get(name)
            if skill and (root / "skills" / name / "SKILL.md").is_file():
                return f"[{label}](../skills/{name}/SKILL.md)"
            return f"<!-- kstack-ref:{name} -->{label}<!-- /kstack-ref -->"
        index = re.sub(r"\[([^]]+)\]\(\.\./skills/([^/]+)/SKILL\.md\)|<!-- kstack-ref:([^ ]+) -->(.*?)<!-- /kstack-ref -->", resolve_reference, index)
        index_path.write_text(index, encoding="utf-8")
    (root / "CATALOG.md").write_text(render_catalog(root, manifest), encoding="utf-8")
    readme_path = root / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    if TABLE_START not in readme or TABLE_END not in readme:
        raise SystemExit("error: README.md has no kstack skill table markers")
    head, rest = readme.split(TABLE_START, 1)
    _, tail = rest.split(TABLE_END, 1)
    table = render_readme_table(root, manifest)
    readme_path.write_text(f"{head}{TABLE_START}\n{table}\n{TABLE_END}{tail}", encoding="utf-8")
    return len(manifest["skills"])


# CLI ------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="repository root (default: this repo)")
    commands = parser.add_subparsers(dest="command", required=True)
    select_parser = commands.add_parser("select", help="rebuild the skill list from a lock file")
    select_parser.add_argument("--lock", type=Path, default=Path("~/.agents/.skill-lock.json"))
    vendor_parser = commands.add_parser("vendor", help="copy upstream skills into skills/")
    vendor_parser.add_argument(
        "--upstream-root",
        type=Path,
        required=True,
        help="directory of upstream checkouts named owner__repo; missing ones are cloned",
    )
    commands.add_parser("render", help="write CATALOG.md and the README table")
    sync_parser = commands.add_parser("sync", help="sync with upstream authors, open a PR, set skill overrides")
    sync_parser.add_argument("--dry-run", action="store_true", help="report changes; write, push and install nothing")
    sync_parser.add_argument(
        "--no-pr", action="store_true", help="change the files under --root in place; do not commit or open a PR"
    )
    sync_parser.add_argument("--no-install", action="store_true", help="deprecated; sync never installs skills")
    sync_parser.add_argument("--settings", type=Path, default=Path("~/.claude/settings.json"))
    sync_parser.add_argument("--agents-home", type=Path, default=Path("~/.agents"))
    args = parser.parse_args(argv)
    root = args.root.resolve()

    if args.command == "sync":
        import kstack_sync

        return kstack_sync.sync(
            root,
            dry_run=args.dry_run,
            open_pr=not args.no_pr,
            install=not args.no_install,
            settings_path=args.settings,
            agents_home=args.agents_home,
        )

    if args.command == "select":
        names = select(root, args.lock.expanduser())
        print(f"Selected {len(names)} skills.")
    elif args.command == "vendor":
        copied, link_only, removed = vendor(root, args.upstream_root.expanduser())
        print(f"Vendored {copied} skills. Link-only: {', '.join(link_only) or 'none'}. Removed {len(removed)} folders.")
    else:
        count = render(root)
        print(f"Rendered {count} skills.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
