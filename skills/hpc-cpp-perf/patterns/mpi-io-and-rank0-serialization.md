# Pattern: Parallel MPI-IO & Eliminating Rank-0 I/O Serialization

**Scope**: `[MPI Distributed]` — Applies to checkpoint/restart, history/diagnostic output, and initial-condition reads in distributed Earth-system and scientific MPI C++ applications.

## When to apply

- **Profiling signals (`Darshan`, `nsys --trace=mpi`, IPM, Score-P)**:
  - Wall-clock time spikes dramatically at history/restart write intervals while Ranks `1..P-1` sit idle in `MPI_Gather` / `MPI_Barrier` waiting for Rank 0 to write a file.
  - Rank 0 runs out of memory (OOM) at high resolution (e.g., global kilometer-scale 3D grids) because it allocates a full global 3D buffer to gather fields before writing.
  - Darshan reports thousands of tiny, unaligned **independent** POSIX or `MPI_File_write_at` calls thrashing Lustre OSTs or GPFS metadata servers.
- **Source code signals**:
  - `MPI_Gather` / `MPI_Gatherv` to Rank 0 followed by `fwrite` / serial `nc_put_var` / `H5Dwrite`.
  - Rank 0 reads a large restart/IC file and calls `MPI_Bcast` / `MPI_Scatterv` to all ranks.
  - Parallel file writes using independent `MPI_File_write_at` (instead of collective `MPI_File_write_at_all`) or NetCDF-4/HDF5 without `H5FD_MPIO_COLLECTIVE`.

## Why this is slow

1. **Rank-0 Serialization**: Funnels terabytes of distributed model state through a single node's memory and single NIC/filesystem client—scaling as `O(1)` bandwidth and `O(P)` memory pressure on Rank 0.
2. **Uncoordinated Independent Writes**: When 1,000+ ranks write strided 3D subdomains independently to one shared file, Lustre lock contention (file-extent locking) and small unaligned writes collapse aggregate bandwidth to a fraction of filesystem peak.

## The fix

### Path A: Raw Binary / Custom Distributed Arrays -> Collective MPI-IO

Replace Rank-0 gather + `fwrite` with **collective MPI-IO** (`MPI_File_write_at_all` / `MPI_File_read_at_all`), which enables ROMIO/OMPIO two-phase collective buffering (aggregating writes onto a small set of aggregator ranks aligned to Lustre stripe boundaries):

```cpp
// BEFORE: Rank-0 OOM + serial I/O bottleneck
MPI_Gather(local_buf, local_cnt, MPI_DOUBLE, global_buf, local_cnt, MPI_DOUBLE, 0, comm);
if (rank == 0) { std::fwrite(global_buf, sizeof(double), total_cnt, fp); }

// AFTER: Collective parallel MPI-IO (zero Rank-0 global buffer, scales across OSTs)
MPI_File fh;
MPI_Info info;
MPI_Info_create(&info);
// Optional ROMIO hints (tune stripe size/count to match Lustre lfs getstripe)
MPI_Info_set(info, "romio_cb_write", "enable");
MPI_Info_set(info, "romio_ds_write", "disable"); // avoid data-sieving locks on Lustre

MPI_File_open(comm, "restart.bin",
              MPI_MODE_CREATE | MPI_MODE_WRONLY, info, &fh);

MPI_Offset byte_offset = static_cast<MPI_Offset>(my_start_elem) * sizeof(double);
MPI_File_write_at_all(fh, byte_offset, local_buf, local_cnt, MPI_DOUBLE, MPI_STATUS_IGNORE);

MPI_File_close(&fh);
MPI_Info_free(&info);
```

### Path B: Parallel NetCDF-4 / HDF5 / PnetCDF / PIO

- **Parallel HDF5 / NetCDF-4**: Open with `NC_MPIIO` (`nc_open_par` / `nc_create_par`) and explicitly switch variable access to **collective** (`nc_var_par_access(ncid, varid, NC_COLLECTIVE)` / `H5Pset_dxpl_mpio(dxpl, H5FD_MPIO_COLLECTIVE)`). Never leave default `NC_INDEPENDENT` on 3D gridded fields!
- **PnetCDF / PIO**: Prefer PnetCDF (`CDF-5`) for uncompressed high-throughput restarts, or enable **async I/O quilting** (dedicated I/O tasks receiving fields via non-blocking MPI while compute ranks advance the next forecast step).
- **Lustre Striping (RDHPCS / WCOSS2)**: Match directory stripe count to the number of I/O aggregators (e.g., `lfs setstripe -c -1 -S 4M output_dir/` for multi-GB shared files—propose to user, do not mutate production directories automatically).

## Verification

- **Profiling (`Darshan` / `nsys --trace=mpi`)**: Confirm collective I/O counters (`MPIIO_COLL_WRITES > 0`), aggregate write bandwidth (GB/s) climbs toward filesystem spec, and Rank-0 memory peak drops by `1/P`.
- **Numerical (B4B-preserving)**: Read back the written file and assert **`0 ULP` (bit-for-bit identical)** checksum/values against the serial Rank-0 reference (`library/fp-repro-checks.md`).

## Presenting this to the user

Report:
1. Whether Rank-0 gather/scatter or independent parallel writes caused the bottleneck.
2. Replacement path (Collective MPI-IO `_at_all`, `NC_COLLECTIVE`/PnetCDF, or async I/O quilting) and ROMIO/Lustre stripe alignment notes.
3. Before/after aggregate I/O bandwidth (GB/s), Rank-0 memory reduction, and bit-for-bit file checksum verification.
