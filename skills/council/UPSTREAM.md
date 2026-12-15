# Upstream

This folder is a copy of `skills/council` from [t3dotgg/tstack](https://github.com/t3dotgg/tstack/tree/b4260d887cf22bd26617cdf86847138577d46414/skills/council) at commit `b4260d8`.
kstack adds these adaptations:

- A Route safety section: tool and model route discovery, recipient authorisation, no model substitution, cost and concurrency limits, and incomplete-review reporting.
- The Audit section keeps audits read-only. Upstream's pre-audit fixes run only when the task authorises them.
- Running rounds fixes bugs only when the task authorises fixes. Otherwise it reports the recommendations.
- Reporting edits a PR description only when the task authorises it. Otherwise results stay in the reply.

Keep these adaptations when syncing upstream. Report upstream problems to the source project.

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
