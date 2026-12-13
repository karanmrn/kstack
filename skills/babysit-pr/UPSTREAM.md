# Upstream

This folder is a copy of `skills/babysit-pr` from [t3dotgg/tstack](https://github.com/t3dotgg/tstack/tree/1a1d7b076a633d31a33b2f3b984b7f9a9351246d/skills/babysit-pr) at commit `1a1d7b0`.

## kstack adaptations

- Require a review of the current head or a summary naming its revision before reporting ready.
- Require trusted, fresh rerun evidence and print review and summary links.
- Read every review thread page and reassess unresolved findings regardless of age.
- Accept only full current-head revisions in summaries and print only qualifying summaries.
- Keep checks-only results separate from readiness and require a CLEAN merge state for ready.
- Report dismissed and change-requesting reviews separately, and reject adverse current review outcomes.
- Report skipped required checks, reject unknown check states, and stop after bounded CI discovery.
- Report failed review-bot checks before claiming readiness.
- Block skipped required checks unless explicitly allowed. Keep CodeRabbit reviews advisory.
- Block current trusted bot change requests even when rerun evidence is newer.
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
