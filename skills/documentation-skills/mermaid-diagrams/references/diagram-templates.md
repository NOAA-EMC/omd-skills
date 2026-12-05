# Production Mermaid Diagram Templates

Copy-pasteable, Section 508-accessible, dual-theme starter templates tuned for NOAA-EMC, Earth System Models (ESM), HPC workflows, and software engineering documentation.

---

## 1. Coupled Model / System Architecture (`flowchart LR`)

Use for UFS/ESM component coupling, data pipelines, and system overviews.

```mermaid
---
config:
  layout: elk
---
flowchart LR
    accTitle: Coupled UFS Forecast Execution Architecture
    accDescr {
      External initial conditions and namelists feed the FV3 atmospheric core, MOM6 ocean model,
      and CICE6 sea-ice model, which exchange surface fluxes through the CMEPS mediator before
      asynchronous write-quilt tasks serialize NetCDF and GRIB2 forecast products.
    }

    ICS(["Initial Conditions<br/>& Namelists"]):::external

    subgraph Model["Coupled Forecast Core"]
        direction TB
        FV3["FV3 Atmosphere<br/>(C96 Cubed-Sphere)"]:::core
        CMEPS[["CMEPS Mediator<br/>(ESMF/NUOPC)"]]:::coupler
        MOM6["MOM6 Ocean<br/>(0.25-deg Grid)"]:::core
        CICE6["CICE6 Sea Ice"]:::core

        FV3 <-->|"Atm-Ocn Fluxes"| CMEPS
        MOM6 <-->|"SST & Currents"| CMEPS
        CICE6 <-->|"Ice Conc. & Fluxes"| CMEPS
    end

    subgraph IO["Asynchronous I/O"]
        direction TB
        QUILT["Write-Quilt Tasks"]:::coupler
        PROD[("NetCDF & GRIB2<br/>Forecast Products")]:::data
        RST[("Restart Checkpoints")]:::data
    end

    ICS --> FV3
    ICS -.-> MOM6
    FV3 ==>|"History Fields"| QUILT
    QUILT --> PROD
    FV3 -.->|"Checkpoint"| RST

    classDef core fill:#0B4F6C,stroke:#083347,color:#FFFFFF,stroke-width:2px
    classDef coupler fill:#0F6B66,stroke:#094440,color:#FFFFFF,stroke-width:2px
    classDef data fill:#E8F1F5,stroke:#0B4F6C,color:#0F172A,stroke-width:1.5px
    classDef external fill:#F3F4F6,stroke:#475569,color:#0F172A,stroke-width:1.5px,stroke-dasharray: 5 3
```

---

## 2. MPI / Coupler / API Exchange (`sequenceDiagram`)

Use for time-ordered exchanges, MPI handshakes, solver coupling loops, and CI/CD calls.

```mermaid
sequenceDiagram
    accTitle: Atmosphere-Ocean Coupling Sequence
    accDescr: Shows one coupling timestep between the driver, FV3 atmosphere, CMEPS mediator, MOM6 ocean, and async I/O write-quilt ranks, including conditional checkpoint writing.

    autonumber
    participant DRV as UFS Driver
    participant FV3 as FV3 Atmosphere
    participant MED as CMEPS Mediator
    participant MOM as MOM6 Ocean
    participant IO as Write-Quilt Ranks

    loop Every Coupling Interval (dt_cpl = 1800 s)
        DRV->>+FV3: Advance(dt_cpl)
        FV3-->>-MED: Export surface fluxes (u, v, T, q)
        MED->>+MOM: Regrid & import fluxes
        MOM-->>-MED: Export SST & surface currents
        MED-->>FV3: Regrid & return ocean state

        alt Output hour reached
            FV3--)IO: Async send history frame
            IO-->>IO: Write NetCDF/GRIB2
        end
    end
```

---

## 3. Forecast Cycling / Job Lifecycle (`stateDiagram-v2`)

Use for data assimilation cycling, workflow scheduler states, and error recovery transitions.

```mermaid
stateDiagram-v2
    accTitle: Forecast Cycle Job Lifecycle
    accDescr: Tracks a forecast cycle from queued through preprocessing, data assimilation, forecast execution, post-processing, and verification, with retry and failed terminal states.

    [*] --> Queued
    Queued --> PreProc : Allocation granted
    PreProc --> DataAssim : Obs & ICs staged
    PreProc --> Failed : Missing input file

    state DataAssim {
        [*] --> ObsQC
        ObsQC --> Solver3DVar : QC passed
        Solver3DVar --> [*] : Analysis written
    }

    DataAssim --> Forecast : Analysis ready
    Forecast --> PostProc : Forecast complete
    Forecast --> Retry : Transient MPI fault
    Retry --> Forecast : Attempts <= 2
    Retry --> Failed : Attempts > 2
    PostProc --> Verified : Products archived
    Verified --> [*]
    Failed --> [*]
```

---

## 4. Module / Class Hierarchy (`classDiagram`)

Use for Python/C++ object models and Fortran derived-type interfaces.

```mermaid
classDiagram
    accTitle: JEDI Observation Operator Class Hierarchy
    accDescr: Base ObsOperator interface implemented by RadianceOperator and ProfileOperator, composed with an InterpolationKernel.

    class ObsOperator {
        <<interface>>
        +string name
        +simulateObs(GeoVaLs, ObsVector) void
        +requiredVars() Variables
    }

    class RadianceOperator {
        +string sensor_id
        +bool use_crtm
        +simulateObs(GeoVaLs, ObsVector) void
    }

    class ProfileOperator {
        +string vertical_coord
        +simulateObs(GeoVaLs, ObsVector) void
    }

    class InterpolationKernel {
        +string method
        +interpolate(Field3D, Locations) Field1D
    }

    ObsOperator <|.. RadianceOperator : implements
    ObsOperator <|.. ProfileOperator : implements
    ProfileOperator *-- InterpolationKernel : uses
```

---

## 5. Configuration / Metadata Schema (`erDiagram`)

Use for database schemas, experiment metadata catalogs, and relational configs.

```mermaid
erDiagram
    accTitle: Experiment Metadata Schema
    accDescr: Entity relationships linking an Experiment to one or more Forecast Cycles, each producing Model Runs, Diagnostic Products, and Verification Metrics.

    EXPERIMENT ||--|{ CYCLE : schedules
    CYCLE ||--|{ MODEL_RUN : executes
    MODEL_RUN ||--o{ PRODUCT : writes
    PRODUCT ||--o{ METRIC : evaluated_by

    EXPERIMENT {
        string exp_id PK
        string grid_res
        string git_sha
    }
    CYCLE {
        string cycle_id PK
        datetime valid_time
        string status
    }
    MODEL_RUN {
        string run_id PK
        int mpi_tasks
        float walltime_sec
    }
    PRODUCT {
        string file_path PK
        string format
        int forecast_hour
    }
    METRIC {
        string metric_id PK
        string variable
        float rmse
    }
```

---

## 6. Project Charter & Release Roadmap (`gantt`)

Use for project charters, software modernization milestones, and phase gates.

```mermaid
gantt
    accTitle: UFS Documentation Modernization Schedule
    accDescr: Three-phase roadmap spanning Q1 to Q2 covering Sphinx audit and Diataxis restructuring, Doxygen XML pipeline integration, and CI/Pages production cutover.

    title UFS Documentation Modernization Roadmap
    dateFormat YYYY-MM-DD
    axisFormat %b %d

    section Phase 1: Architecture
    Audit Sphinx & conf.py       :done, p1a, 2026-01-05, 10d
    Restructure to Diataxis      :active, p1b, after p1a, 14d
    Gate 1 Architecture Signoff  :milestone, m1, after p1b, 0d

    section Phase 2: API Pipelines
    Configure Doxygen XML        :p2a, after m1, 7d
    Migrate BibTeX & Notebooks   :p2b, after m1, 10d
    Integrate Zensical Build     :p2c, after p2b, 7d

    section Phase 3: CI & Cutover
    Enable Tier 1 + Lychee CI    :p3a, after p2c, 5d
    Production GitHub Pages Live :milestone, m2, after p3a, 0d
```

---

## 7. Lightweight Benchmark Sketch (`xychart-beta`)

Use ONLY for quick, non-critical inline trends in informal docs. For publication-grade scientific plots (maps, error bars, multi-panel figures), generate plots with Matplotlib/Cartopy/Plotly instead.

```mermaid
xychart-beta
    accTitle: Strong Scaling Throughput Sketch
    accDescr: Bar and line chart comparing forecast simulated years per day across 64, 128, 256, and 512 MPI ranks, rising from 1.8 to 11.4 SYPD.

    title "C96 Strong Scaling (Simulated Years / Day)"
    x-axis ["64", "128", "256", "512"]
    y-axis "SYPD" 0 --> 14
    bar [1.8, 3.5, 6.6, 11.4]
    line [1.8, 3.5, 6.6, 11.4]
```
