# Pattern: Input/output and storage

**Signals:** Workers wait on reads, repeated file opens, object-store requests dominate, or output writes serialize. Measure read, compute and write times separately as well as end-to-end; inspect file and storage chunk sizes and caching conditions.

**Changes:** Select variables and domain early, align reads with underlying storage, and use supported lazy backend access. For multifile datasets inspect chunks across file boundaries. Verify backend thread/process safety and filesystem behavior before changing concurrency. For object storage consider latency, request count, credentials and costs. Only recommend a staged rewrite when its setup and storage cost are justified. Avoid concurrent overlapping Zarr chunk writes and unsafe shared NetCDF/HDF5 writes.

**Verify:** Compare read/write throughput, task count, wall time, request patterns when observable, and peak memory on equivalent data; inspect output metadata, encoding, completeness and values. Test file handling and the specific supported backend.
