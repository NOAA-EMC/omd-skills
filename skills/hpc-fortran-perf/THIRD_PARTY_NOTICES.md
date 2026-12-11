# Third-Party Notices

This skill (`hpc-fortran-perf`) mirrors the architectural conventions
(three-tier progressive loading, five-section pattern anatomy, trigger/library
separation) of the sibling `hpc-cpp-perf` skill, which in turn derives them
from **Intel Performance Skills** (`intel/intel-performance-skills`), licensed
under the MIT License. No upstream pattern code is copied into this subtree:
every Fortran pattern is an OMD-original rewrite expressed in Fortran syntax
and idioms. The MIT terms are reproduced here so the inherited architectural
conventions remain accurately attributed.

---

## Intel Performance Skills (`intel/intel-performance-skills`)

- **Upstream Repository**: `https://github.com/intel/intel-performance-skills`
- **Upstream Path**: `skills/performance-patterns/`
- **Inherited via `skills/hpc-cpp-perf/`**: `design.md` conventions (three-tier
  progressive loading and pattern anatomy), trigger/library separation, and
  the IEEE 754 reproducibility discipline in `library/fp-repro-checks.md`.
- **Upstream Sync Reference**: `main` branch (synced December 2026 by the
  sibling skill; record exact commit SHA upon local vendor refresh).

### MIT License

```text
Copyright (c) 2026 Intel Corporation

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
