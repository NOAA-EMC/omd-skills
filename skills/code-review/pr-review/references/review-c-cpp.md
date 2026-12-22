# C and C++ review

## C

**Memory and lifetime**

- Every `malloc`/`calloc`/`strdup` return value is checked; every allocation has a matching `free` on all paths, including error paths (a single `goto fail;` cleanup label is idiomatic)
- No use-after-free, double free, or returning pointers to stack memory
- `sizeof *ptr` preferred over `sizeof(Type)` so the allocation tracks type changes
- Ownership of returned strings/structs is documented in the header comment

**Buffers and strings**

- No `strcpy`, `strcat`, `sprintf`, `vsprintf`, `gets`, or `alloca` in untrusted paths; use `snprintf`, `strlcpy`/`strncpy` with explicit NUL termination
- Array and index arithmetic bounds-checked; `size_t`/`ptrdiff_t` used for sizes and differences, `stdint.h` types (`int32_t`, `uint64_t`) where width matters
- `read`/`fread`/`recv` return values compared against the requested count; buffers NUL-terminated before string use

**Undefined behaviour and portability**

- No uninitialized reads, signed-overflow arithmetic, aliasing violations, shifting by >= the type width, or reliance on evaluation order
- No non-standard extensions unless guarded (`#ifdef`), and the required standard is stated in the build (`-std=c17`)
- `errno` is cleared before the call and read only where the API defines it; `char` signedness, `assert()` side effects, and function-pointer casts are reviewed
- Headers use include guards or `#pragma once`, declare prototypes for all externs, and contain no definitions or mutable globals

**Security**

- No `system()`, `popen()`, or unsanitized format strings (`printf(user_input)`)
- File paths validated; `fopen` modes checked; no secrets in code, environment dumps, or logs

#### Examples

```c
/* ❌ BAD: unchecked allocation, unbounded copy, leak on the error path */
int load_record(const char *name, Record *out) {
    char buf[32];
    strcpy(buf, name);                 /* overflow if strlen(name) >= 32 */
    Record *r = malloc(sizeof *r);     /* NULL never checked */
    r->name = strdup(buf);
    if (!out) return -1;               /* r and r->name leaked */
    *out = *r;
    free(r);                           /* r->name never freed */
    return 0;
}

/* ✅ GOOD: validated inputs, bounded copy, checked allocation, clear ownership */
#define MAX_NAME 32                    /* buf size must equal this limit */

int load_record(const char *name, Record *out) {
    if (name == NULL || out == NULL) return -EINVAL;

    char buf[MAX_NAME];
    int n = snprintf(buf, sizeof buf, "%s", name);
    if (n < 0 || (size_t)n >= sizeof buf) return -ENAMETOOLONG;

    out->name = strdup(buf);           /* caller owns and must free() */
    if (out->name == NULL) return -ENOMEM;
    return 0;
}
```

## C tests

- Unit tests with Unity (+ CMock/FFF for stubs), Check, or GoogleTest; wired to CTest/Meson/Make so `make test` or `meson test` runs them
- The test build enables `-fsanitize=address,undefined,leak` and at least one CI job runs Valgrind or the sanitizers; leaks and undefined behaviour are test failures, not warnings
- Input-parsing, string, and file-handling code should have fuzz targets (libFuzzer/AFL++); regressions found by fuzzing must be added as unit tests
- Coverage via `gcov`/`lcov`/`gcovr`, reporting line **and branch** coverage, since C bugs cluster in untested error branches
- Tests compile with `-Wall -Wextra -Werror` and the project's `-std=c17` (or equivalent) so warnings cannot silently enter the codebase

## C++

**Resource management**

- RAII everywhere: no owning raw `new`/`delete`; `std::make_unique`/`std::make_shared` or containers instead. Rule of zero preferred; if a class owns a resource, all five special members are handled (`= default`/`= delete` where appropriate)
- No dangling views: `std::string_view`, `std::span`, and iterators must not outlive their backing store, and functions must not return references to locals or temporaries
- Containers used over manual arrays; `reserve()` before known-count `push_back`; `emplace_back` where it avoids a temporary

**Correctness**

- Bounds-safe access via `at()`, `span`, or a checked index; no C-style casts to paper over types — prefer `static_cast`/`gsl::not_null` and document why `reinterpret_cast` is needed
- `const` correctness (members, parameters, `override`, `noexcept` on moves); pass by `const&` or `string_view`, return by value
- Virtual calls in constructors/destructors, object slicing by value, and shadowing are flagged; `override`/`final` used explicitly
- Exceptions: destructors and swap are `noexcept`; the error path uses the right type; no `catch (...)` that swallows without logging or rethrowing with context

**Concurrency**

- No manual `lock()`/`unlock()`: use `std::scoped_lock`/`lock_guard`; shared state protected, and destruction order relative to threads considered
- Data races in `parallel_for`/TBB/OpenMP-equivalent code reviewed for reduction and first-touch issues

**Build and tooling**

- The project's standard (`-std=c++17/20/23`) is consistent across targets; headers are self-contained and include-what-you-use
- `clang-tidy`, `-Wall -Wextra -Wpedantic -Werror`, and sanitizer/TSan CI jobs are expected

#### Examples

```cpp
// ❌ BAD: manual ownership that leaks if compute() throws, unchecked indexing,
//        reference to a destroyed temporary
double *buf = new double[n];
compute(buf, n);
delete[] buf;

const std::string& out_path(const std::string &stem) {
    return stem + ".out";              // reference to a destroyed temporary
}

// ✅ GOOD: RAII container, size from the container, value return
std::vector<double> buf(n);
compute(buf.data(), buf.size());

std::string out_path(const std::string &stem) { return stem + ".out"; }
```

## C++ tests

- GoogleTest/GoogleMock, Catch2, or doctest, registered with CTest (`add_test`, `gtest_discover_tests`) so CI discovers them
- Prefer compile-time checks where possible: `static_assert` and `constexpr` tests for pure logic
- Threaded code must have a ThreadSanitizer job; ownership code an ASan/LSan job; `-fsanitize=undefined` for UB. Rule-of-five types are exercised by copy, move, and copy-assignment tests
- Property-based tests (RapidCheck) for numeric kernels, serializers, and invariants
- Coverage with `gcovr` or `llvm-cov`; diff coverage on new code is the more useful gate
