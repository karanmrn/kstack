# Upstream

This folder is a copy of `skills/poteto-mode` from [backnotprop/pstack](https://github.com/backnotprop/pstack/tree/b5041504c48fc9b357237d79e1fb6ebcbfe277ce/skills/poteto-mode) at commit `b504150`.
kstack adapts `scripts/worktree-audit.sh` and `playbooks/worktree-cleanup.md` to hold uncertain local state for review and require ownership, backup evidence, and approval before removal. The audit defaults to offline and requires explicit opt-in for remote lookups. The cleanup playbook routes simulator and storage decisions to `mac-disk-cleanup` and prohibits bulk simulator deletion. It adapts `SKILL.md` to restrict external actions and paid evaluations to the task scope, with local alternatives and unavailable results. Sync must retain these adaptations.
Report problems with the skill upstream.

## Licence: MIT

The upstream licence text follows without change.

```text
MIT License

Copyright (c) 2026 Lauren Tan

Permission is hereby granted, free of charge, to any person obtaining a copy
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
SOFTWARE.
```
