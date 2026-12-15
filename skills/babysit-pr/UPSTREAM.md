# Upstream

This folder is a copy of `skills/babysit-pr` from [t3dotgg/tstack](https://github.com/t3dotgg/tstack/tree/b4260d887cf22bd26617cdf86847138577d46414/skills/babysit-pr) at commit `b4260d8`.

## kstack adaptations

- Require a trusted review of the full current head SHA, or a summary naming it, before reporting ready. Accept only full current-head revisions.
- Require trusted, fresh rerun evidence (`--since`, `--reviewer`) and read every summary URL the watcher prints.
- Read every review thread page and reassess unresolved findings regardless of age. This replaces upstream's "act only on items newer than the latest push".
- Keep checks-only (`green`) results separate from readiness and require a CLEAN merge state for ready.
- Do not count dismissed reviews as readiness, and stop on current trusted bot change requests even when rerun evidence is newer.
- Report skipped required checks (block unless `--allow-skipped`), reject unknown check states, and stop after bounded CI discovery.
- Stop on failed review-bot checks before claiming readiness.
- Keep CodeRabbit reviews advisory, but a required CodeRabbit check still gates readiness.
- Merge only on explicit request and after the readiness evidence passes.
- Keep these changes when updating from upstream. Review upstream changes before syncing.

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
