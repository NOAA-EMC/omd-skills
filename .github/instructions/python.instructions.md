---
description: NWS Office of Modeling and Development - Python Guidelines
applyTo: "**/*.py"
---

# Python guidance

Use the project's supported Python version, environment, dependencies, and conventions. Apply the [EE2 review gate](ee2-review-gate.instructions.md) for the deployment target. Use the site's documented environment for HPC jobs. Investigate actionable deprecation warnings and preserve useful diagnostics.

## Scientific data

- Use Xarray, NumPy, pandas, Dask, and geospatial libraries where the project uses them and they fit the workload. Follow the project's supported readers and regridding tools for GRIB and other model data.
- Preserve supported eager and lazy inputs. Keep lazy intermediates lazy and make materialization explicit at a documented boundary such as output or preparation of a bounded batch. Size chunks and working memory for the workload.
- Prefer readable operations. Profile bottlenecks before changing vectorization, chunking, or execution backends. Preserve the dimensions, coordinates, units, and provenance that downstream users need.
- Use the project's docstring and type annotation conventions. Describe the important input, output, and array contracts.

## Machine learning

- For projects using PyTorch or JAX, follow the configured devices, distributed runtime, and framework versions. Validate tensor shapes, dimension ordering, and numerical behavior at data and model boundaries.
- Profile compilation or JIT changes on representative inputs. Keep preprocessing, batching, and materialization within the project's memory budget.

## Validation

Run the project's documented checks as described in the [pre-commit and coverage guidance](pre-commit.instructions.md). If the code supports both eager and lazy execution, validate representative inputs on both using the project's numerical tolerances. For model changes, verify shapes and expected numerical outputs on the affected configurations.
