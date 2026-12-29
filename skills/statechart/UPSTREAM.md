# Upstream

This folder is a copy of `skills/statechart` from [backnotprop/pstack](https://github.com/backnotprop/pstack/tree/a9eca6cadf8a4f78eae1e8979bee5570e3ed89fd/skills/statechart) at commit `a9eca6c`.
kstack adds the feature-modelling and transition-testing workflow in `SKILL.md` and `references/feature-model.md`.
It keeps the upstream TLA+ and Lean 4 instructions in `references/formal-models.md`.
On Node 26, `scripts/worker.ts` loads TLA+ and Lean views asynchronously to avoid a runtime diagnostic when a view throws `null`.
The CLI tests compare raw stderr and check that a view can still print its own stack trace.
The Grid test view pauses the worker after the first chart write so the CLI tests can interrupt it before publication.
The Lean and TLA+ CLI tests share a bounded process check because a killed process can remain visible until the OS reaps it.
Restore these changes, the layout and the feature workflow after refreshing the upstream copy.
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
