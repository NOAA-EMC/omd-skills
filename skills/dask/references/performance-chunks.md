# Pattern: Chunk layout and memory

**Signals:** Spill, worker restarts, excessive rechunk tasks/transfers, large temporaries or very short tasks. Inspect each variable's Dask and storage chunks, dtype and access pattern; `Dataset.chunksizes` may raise for inconsistent chunks. Estimate uncompressed bytes multiplied by live inputs, outputs, temporaries and concurrent tasks, plus worker overhead.

**Changes:** Subset early; align chunks with storage and the operation's dimensions where practical. Rechunk deliberately after estimating cost and memory. Core dimensions in `apply_ufunc(dask="parallelized")` may require one chunk; do not enable automatic rechunking without budgeting for it. Consider staged storage rewrites for expensive repeated rechunking.

**Verify:** Compare wall time, task counts, transfer/spill and peak memory for representative input and several relevant layouts. Check results and scientific semantics across chunk boundaries, especially overlap operations and reductions.
