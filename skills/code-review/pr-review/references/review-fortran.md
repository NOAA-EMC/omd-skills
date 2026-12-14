# Fortran review

**Module hygiene and typing**

- `implicit none` in every program unit (Fortran 2018 `implicit none (type, external)` where supported); no `COMMON`, no `INCLUDE` of source — use `module` + `use` so interfaces are explicit
- `intent(in/out/inout)` on all dummy arguments; `private` default with an explicit `public` list
- Kind parameters instead of `real*8`/`double precision`: `use, intrinsic :: iso_fortran_env` and `real(real64)`; literals suffixed (`1.0e0_real64`) so no silent precision loss occurs
- Character lengths and `intent(inout)` string truncation checked; `optional` arguments always guarded by `present()`

**Arrays and numerics**

- Explicit-shape/assumed-size (`a(*)`, `a(n)`) declarations reviewed against actual call sites; prefer assumed-shape `a(:)`; no out-of-bounds, negative, or zero-based indexing carried over from C
- Allocatables use `allocate(..., stat=, errmsg=)` with checked status, deallocated on error paths, and large arrays not left allocated across timesteps
- The leftmost (fastest-varying) index must be innermost for unit stride; array expressions and `where` preferred over element loops; `do concurrent` and `!$omp` regions reviewed for independent iterations and reduction races
- No `==` on reals: use an absolute/relative tolerance; NaN/Inf handling stated; reduction order and its effect on reproducibility documented; no `GO TO`-driven control flow in new code

**Build and tooling**

- Consistent free-form source, file suffixes, and compile flags; interfaces for any `bind(C)` boundary checked against the C declaration
- Apply the compiler-specific debug checks above. Preserve the project's floating-point policy in optimized builds and record tolerance validation for any permitted numerical changes.

#### Examples

```fortran
! ❌ BAD: implicit typing, non-portable kind, exact float compare, unchecked allocate,
!         inner loop on the slowest-varying index
      subroutine scale(a, b, n, m, c)
      real*8 a(m, n), b(m, n), c
      common /ws/ w
      allocate(w(n))
      do i = 1, m
        do j = 1, n
          a(i, j) = b(i, j) * c
        end do
      end do
      if (a(1, 1) == 0.0d0) write (*, *) 'zero'
      end subroutine

! ✅ GOOD: module + explicit interface, kind parameters, checked allocate,
!          unit-stride inner loop, tolerance-based comparison
module scaling
  use, intrinsic :: iso_fortran_env, only: real64, error_unit
  implicit none (type, external)
  private
  public :: scale
contains
  subroutine scale(a, b, c)
    real(real64), intent(out) :: a(:, :)
    real(real64), intent(in)  :: b(:, :)
    real(real64), intent(in)  :: c
    real(real64), parameter   :: tiny_val = 1.0e-14_real64
    real(real64), allocatable :: work(:)
    integer                   :: i, j, istat
    character(len=512)        :: emsg

    if (any(shape(a) /= shape(b))) then
      write (error_unit, '(a)') 'scale: shape mismatch between a and b'
      stop 1
    end if

    allocate (work(size(b, 1)), stat=istat, errmsg=emsg)
    if (istat /= 0) then
      write (error_unit, '(a,i0,a,a)') 'scale: allocate failed, stat=', istat, ': ', emsg
      stop 1
    end if

    do j = 1, size(b, 2)
      work = b(:, j) * c          ! leftmost index is contiguous -> vectorized
      do i = 1, size(b, 1)
        a(i, j) = work(i)
      end do
    end do

    if (abs(a(1, 1)) < tiny_val) write (error_unit, '(a)') 'scale: leading value is ~zero'
    deallocate (work)
  end subroutine scale
end module scaling
```

## Fortran tests

- Run the project's documented build and test commands. Use its existing framework, such as CTest/pFUnit, fpm, test-drive, or FRUIT.
- For legacy code without a unit-test seam, use a representative regression baseline and the project's tolerance or bitwise reproducibility requirements
- Use diagnostics supported by the selected compiler. Examples include gfortran `-fcheck=all -ffpe-trap=invalid,zero,overflow` and ifx `-check all -fpe0 -traceback`. Verify the optimized configuration against the numerical baseline too.
- MPI code is tested at `-np 1`, `-np 2`, and a non-square/decomposed rank count, and compared against the serial result
- Coverage via `gfortran -fprofile-arcs -ftest-coverage` with `gcov`/`gcovr` (line coverage only)
