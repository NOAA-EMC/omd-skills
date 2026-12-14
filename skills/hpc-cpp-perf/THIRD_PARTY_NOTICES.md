# Third-Party Notices

This skill (`hpc-cpp-perf`) incorporates architectural conventions (three-tier progressive loading, five-section pattern anatomy, trigger/library separation) and adapted x86 CPU C/C++ optimization patterns inspired by and derived from **Intel Performance Skills** (`intel/intel-performance-skills`), licensed under the MIT License.

---

## Intel Performance Skills (`intel/intel-performance-skills`)

- **Upstream Repository**: `https://github.com/intel/intel-performance-skills`
- **Upstream Path**: `skills/performance-patterns/`
- **Adapted Patterns & Modules**:
  - `design.md` (three-tier progressive loading and pattern anatomy)
  - `guidelines/new-code.md` (extended with Kokkos portability and IEEE 754 checklists)
  - `library/cpu-dispatch.md`
  - `patterns/missing-restrict.md` (extended with `Kokkos::MemoryTraits<Kokkos::Restrict>`)
  - `patterns/parallel-accumulator.md` (extended with Kokkos reductions and IEEE 754 reassociation checks)
  - `patterns/simd-upconversion.md` (extended with `Kokkos::Experimental::simd` / `ThreadVectorRange` routing)
  - `patterns/false-sharing.md`
  - `patterns/per-cpu-stats.md`
  - `patterns/ttas.md`
  - `patterns/mutex-to-rwlock.md`
  - `patterns/missing-vzeroupper.md`
  - `patterns/cold-path-annotation.md`
  - `patterns/library-version-upgrade.md` & `references/library-versions.md` (adapted for HPC `spack-stack` / RDHPCS / WCOSS2 libraries)
- **Upstream Sync Reference**: `main` branch (synced December 2026; record exact commit SHA upon local vendor refresh).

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
