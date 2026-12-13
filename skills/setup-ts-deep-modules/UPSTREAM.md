# Upstream

This folder is a copy of `skills/in-progress/setup-ts-deep-modules` from [mattpocock/skills](https://github.com/mattpocock/skills/tree/9169c92c5e536f285f006f878095963b4afc675e/skills/in-progress/setup-ts-deep-modules) at commit `9169c92`.
kstack maintains the adaptation described below.
Report problems with the skill upstream.

## kstack adaptations

`SKILL.md` pins dependency-cruiser 18.9.1 and its supported TypeScript range, and requires a nonzero module count for every boundary check. `check-boundaries.cjs` enforces the module count and TypeScript version on recurring checks. Setup preserves existing supported TypeScript dependencies. Sync must retain these adaptations.

## Licence: MIT

The upstream licence text follows without change.

```text
MIT License

Copyright (c) 2026 Matt Pocock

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
