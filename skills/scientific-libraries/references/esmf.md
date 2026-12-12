# Earth System Modeling Framework (ESMF)
* **Official Documentation Reference:** [ESMF Reference Manual](https://earthsystemmodeling.org/docs/release/latest/ESMF_refdoc/)
* **Return Codes:** EVERY call to an ESMF API must include and check the return code (e.g., `rc=rc`). Immediately catch and handle non-zero return codes using the project's ESMF logging and error propagation conventions.
* **Data Hierarchies:** Respect the ESMF hierarchy: `ESMF_State` contains `ESMF_Field`s, which are built on `ESMF_Grid`s or `ESMF_Mesh`es. Do not bypass the State to pass raw arrays between coupled components.
* **Time Management:** Use `ESMF_Time` and `ESMF_TimeInterval` at ESMF coupling boundaries, preserving the configured calendar.
