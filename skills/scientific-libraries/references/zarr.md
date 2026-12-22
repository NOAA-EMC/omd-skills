# Zarr (Cloud & Distributed Storage)
* **Official Documentation Reference:** [Zarr Storage Specification](https://zarr.readthedocs.io/)
* **Parallel writes:** `compute=False` defers data writes and offers no coordination between writers. Assign disjoint destination chunks to writers, accounting for shards when used. Serialize overlapping writes and metadata updates or use coordination supported by the installed library and storage backend. Initialize shared metadata before launching independent region writes.
* **Chunking:** Choose chunks for the access pattern, storage backend, worker memory, and write ownership. Measure representative reads and writes.
* **Metadata:** Consolidate metadata after writes complete when the store version and client support it. Check the readers' compatibility and coordinate metadata updates through one writer.
