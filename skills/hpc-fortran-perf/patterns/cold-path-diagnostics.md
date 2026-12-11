# Pattern: Cold Path Diagnostics (Error/Logging Code Inside Hot Loops)

**Scope**: `[Host Fortran]` — Host kernels; on device, diagnostics route through host-side checks after `update self` instead (see `patterns/gpu-data-movement.md`).

## When to apply

- **CPU profiling signals (`perf stat` / `perf annotate`)**: Elevated `L1-icache-load-misses` or branch mispredictions inside hot loops that contain inline `WRITE` formatting, `STOP` statements, or NaN/finiteness diagnostics.
- **Source code signals**: Fatal/warning helpers, `ieee_is_finite` checks with inline `write(error_unit,*)` reporting, or `call abort`-style diagnostics invoked from inside timestep/column loops.

## Why this is slow

Error-handling code inlined into a hot loop bloats the loop's machine-code footprint, evicts hot instructions from the L1 instruction cache and decoded-uop cache, increases register pressure, and pollutes branch prediction. The diagnostic path executes ~never, but its *presence* taxes every iteration that streams past it.

## The fix

Keep the hot loop tight: test cheaply inline, delegate reporting to a separate cold subroutine the compiler will not inline into the loop:

```fortran
! BEFORE: diagnostic formatting inline inside the hot loop
do i = 1, n
  y(i) = y(i) + a*x(i)
  if (.not. ieee_is_finite(y(i))) then
    write(error_unit,'(A,I0,A,ES12.5)') 'FATAL: non-finite y(', i, ') = ', y(i)
    stop 1
  end if
end do

! AFTER: hot loop stays lean; reporting lives in its own subroutine
do i = 1, n
  y(i) = y(i) + a*x(i)
end do
call check_finite_field(y, n, 'y')   ! once per field, cold path

! In the diagnostic module (separate compilation unit the optimizer
! treats as cold; mark the helper so it is not inlined into callers):
subroutine check_finite_field(y, n, name)
  ...
  if (bad) then
    write(error_unit,'(A,I0,A,ES12.5)') 'FATAL: non-finite ', name, ' at ', idx, y(idx)
    stop 1
  end if
end subroutine
```

Notes:

- **Per-element checks that must stay**: replace the reporting body with a cheap flag accumulation (`if (.not. ieee_is_finite(y(i))) bad = .true.`) and report once after the loop - semantics preserved, hot path lean.
- **Compiler hints**: Fortran has no standard `cold` attribute; separate-module placement (and, with ifx, `!DIR$ ATTRIBUTES COLD` on the helper where supported) achieves the out-of-line placement. Verify in the disassembly rather than assuming.
- **`WRITE` to terminal inside loops** is doubly slow (format processing + unbuffered I/O): see also `patterns/mpi-io-and-rank0-serialization.md` for the parallel-output version of this bug.

## Verification

- **Disassembly (`objdump -d`)**: Confirm the reporting subroutine is not inlined and the hot loop falls through without jumping over formatting blocks.
- **Profiling (`perf stat`)**: Confirm lower `L1-icache-load-misses` and improved loop throughput.
- **Numerical**: Strictly **`0 ULP`** (B4B-preserving); diagnostic semantics (same values reported, same abort point) unchanged.

## Presenting this to the user

Show the hot-loop code-size reduction, L1i miss improvement, and confirmation that error-checking semantics remain intact.
