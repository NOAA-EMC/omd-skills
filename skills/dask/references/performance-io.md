# Pattern: Input/output and storage

**Signals:** Workers wait on reads, repeated file opens, object-store requests dominate, or output writes serialize. Measure read, compute and write times separately as well as end-to-end; inspect file and storage chunk sizes and caching conditions.

**Changes:** Select variables and domain early, align reads with underlying storage, and use supported lazy backend access. For multifile datasets inspect chunks across file boundaries. Verify backend thread/process safety and filesystem behavior before changing concurrency. For object storage consider latency, request count, credentials and costs. Only recommend a staged rewrite when its setup and storage cost are justified. Avoid concurrent overlapping Zarr chunk writes and unsafe shared NetCDF/HDF5 writes.

**Verify:** Compare read/write throughput, task count, wall time, request patterns when observable, and peak memory on equivalent data; inspect output metadata, encoding, completeness and values. Test file handling and the specific supported backend.

## Reshaping and representation changes

**Confirm.** Trace pivots, joins, stacking, and DataFrame/Xarray conversions. Estimate rows or cells from distinct keys, dimension products, and join multiplicity. Check partition skew, shuffle traffic, and whether the operation materializes the full input, expands a sparse layout into a dense one, or gathers output to the client.

**Change.** Filter and project before expanding data when equivalent. Keep a long or sparse representation until a consumer needs a different layout. Use a supported lazy reshape or a measured, bounded eager conversion. Partition-local reshaping is valid only when the necessary keys are colocated or a global combination step preserves the result.

**Verify.** Compare row and cell counts, keys and order where contractual, coordinate labels, dtypes, units, missing values, and the aggregation of duplicate keys across partitions. Include skewed keys and absent categories. Measure graph size, shuffle volume, and peak client and worker memory.
