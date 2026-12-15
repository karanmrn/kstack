# Upstream

This folder is a copy of `skills/full-stop` from [t3dotgg/tstack](https://github.com/t3dotgg/tstack/tree/b4260d887cf22bd26617cdf86847138577d46414/skills/full-stop) at commit `b4260d8`.
kstack adapts the skill as described below.
Report problems with the skill upstream.

## kstack adaptations

- Narrow the description to explicit requests for the workflow on a named change.
- Require an explicit workflow request and stated permissions for every write, test and PR action.
- Do zero writes for requests that only use "full stop" as emphasis or ask to stop something.
- Replace upstream's ask-free test permission with user-permitted test methods under project rules.
- Change auto-merge or queue membership only with separate explicit permission. Otherwise report the blocker and stop.
- Declare the `babysit-pr` sibling requirement.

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
