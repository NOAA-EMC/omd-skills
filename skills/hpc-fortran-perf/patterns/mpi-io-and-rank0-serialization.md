# Pattern: Parallel MPI-IO & Eliminating Rank-0 I/O Serialization

**Scope**: `[MPI Distributed]` — Checkpoint/restart, history/diagnostic output, and initial-condition reads in distributed Earth-system and scientific MPI Fortran applications.

## When to apply

- **Profiling signals (`Darshan`, `nsys --trace=mpi`, IPM, Score-P)**:
  - Wall-clock spikes at history/restart intervals while Ranks `1..P-1` idle in `MPI_Gather` / `MPI_Barrier` waiting for Rank 0 to write.
  - Rank 0 runs out of memory at high resolution because it allocates a full global 3D buffer to gather fields before writing.
  - Darshan reports thousands of tiny, unaligned **independent** POSIX/`MPI_File_write_at`/NetCDF-Fortran calls thrashing Lustre OSTs or GPFS metadata servers.
- **Source code signals**:
  - `MPI_Gather`/`MPI_Gatherv` to Rank 0 followed by Fortran `WRITE` / serial `nf90_put_var`.
  - Rank 0 reads a large restart/IC file and calls `MPI_Bcast` to all ranks.
  - Parallel writes using independent `MPI_File_write_at` (instead of collective `MPI_File_write_at_all`) or NetCDF-4/HDF5 without collective access mode.

## Why this is slow

1. **Rank-0 Serialization**: Funnels terabytes of distributed state through one node's memory and one filesystem client - `O(1)` bandwidth, `O(P)` memory pressure on Rank 0.
2. **Uncoordinated Independent Writes**: 1,000+ ranks writing strided 3D subdomains independently to one shared file collapse aggregate bandwidth via Lustre file-extension locking and small unaligned writes.

## The fix

### Path A: Raw Binary / Custom Distributed Arrays -> Collective MPI-IO (`mpi_f08`)

Replace Rank-0 gather + `WRITE` with **collective MPI-IO** (`MPI_File_write_at_all`), enabling ROMIO two-phase collective buffering (aggregation onto a few ranks aligned to Lustre stripes):

```fortran
type(MPI_File) :: fh
type(MPI_Info) :: info
integer(MPI_OFFSET_KIND) :: byte_offset
integer :: ierr

call MPI_Info_create(info, ierr)
call MPI_Info_set(info, 'romio_cb_write', 'enable', ierr)
call MPI_Info_set(info, 'romio_ds_write', 'disable', ierr)  ! avoid data-sieving locks on Lustre

call MPI_File_open(comm, 'restart.bin', MPI_MODE_CREATE + MPI_MODE_WRONLY, &
                   info, fh, ierr)
byte_offset = int(my_start_elem, MPI_OFFSET_KIND) * 8_MPI_OFFSET_KIND  ! FP64 elements
call MPI_File_write_at_all(fh, byte_offset, local_buf, local_cnt, &
                           MPI_DOUBLE_PRECISION, MPI_STATUS_IGNORE, ierr)
call MPI_File_close(fh, ierr)
call MPI_Info_free(info, ierr)
```

Reads mirror this with `MPI_File_read_at_all` (every rank reads its own slab directly - no Rank-0 read + broadcast).

### Path B: Parallel NetCDF-4 / HDF5 / PnetCDF / PIO (Fortran APIs)

- **Parallel NetCDF-4**: open with `NF_MPIIO` passing `comm`/`info` (`nf90_create_par`/`nf90_open_par` Fortran interfaces), then set **collective** variable access (`nf90_var_par_access(ncid, varid, NF_COLLECTIVE)`); never leave default independent access on 3D gridded fields. Verify the exact constant names against your NetCDF-Fortran version (`references/library-versions.md`).
- **Chunking**: match HDF5 chunk shape to the per-rank subdomain (cache-friendly, stripe-aligned); a chunk owned by nobody/everybody is the NetCDF version of unaligned writes. Tune chunk cache (`nf90_set_chunk_cache`) from Darshan evidence.
- **PnetCDF / PIO**: PnetCDF (`CDF-5`) for uncompressed high-throughput restarts, or async I/O quilting (dedicated I/O tasks receiving fields via non-blocking MPI while compute ranks advance).
- **Lustre striping (RDHPCS/WCOSS2)**: match directory stripe count to aggregator count (`lfs setstripe -c -1 -S 4M output_dir/` for multi-GB shared files - propose to user, do not mutate production directories automatically).

## Verification

- **Profiling (`Darshan` / `nsys --trace=mpi`)**: Confirm collective I/O counters increase, aggregate write bandwidth (GB/s) climbs toward filesystem spec, and Rank-0 memory peak drops by `1/P`.
- **Numerical (B4B-preserving)**: Read the written file back (serially, Rank 0) and assert **`0 ULP`** values/checksums against the pre-change reference (`library/fp-repro-checks.md`).

## Presenting this to the user

Report:
1. Whether Rank-0 gather/scatter or independent parallel writes caused the bottleneck.
2. Replacement path (collective `MPI_File_write_at_all`, parallel NetCDF `NF_COLLECTIVE`/PnetCDF, or async I/O quilting) and ROMIO/Lustre stripe alignment notes.
3. Before/after aggregate I/O bandwidth (GB/s), Rank-0 memory reduction, and bit-for-bit file checksum verification.
