# Upstream

This folder is a copy of `skills/full-send` from [t3dotgg/tstack](https://github.com/t3dotgg/tstack/tree/b4260d887cf22bd26617cdf86847138577d46414/skills/full-send) at commit `b4260d8`.
kstack adapts SKILL.md:

- The description requires an explicit request for the full-send workflow for a named change.
- A Permissions section replaces upstream's "Permissions granted". It requires an explicit request that names the change and each permitted action, and grants no merge, force-push, or test permission by name alone.
- The agent checks the current head and project and higher-priority rules, and does not override project or harness restrictions, including ask-first test rules.
- The agent stops before any unpermitted action. This applies to every step and delegated skill.
- Explain-only and draft-only requests do zero writes through this workflow.
- Babysitting stays active only for the permitted steps, and merge needs permission.
- Asking the user covers any unpermitted action, and own decisions stay within the granted permissions.
- Without a question tool or an answer, the agent leaves the PR open and unmerged and asks. Upstream dropped this at b4260d8.

Report problems with the skill upstream.

## Licence: MIT

The upstream licence text follows without change.

```text
MIT License

Copyright (c) 2026 Theo Browne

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
