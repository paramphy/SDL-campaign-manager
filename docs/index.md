# SDL Campaign Manager

The SDL Campaign Manager prepares combinatorial thin-film experiment campaigns. It provides a web interface for defining campaign objectives, materials, synthesis parameters and characterization methods, then writes YAML setup files and a reproducible experiment design.

It prepares experiments; it does **not** control instruments. Execution is handled by the separate SDL orchestration and instrument-agent software.

## What it provides

- Periodic-table selection of deposition target elements.
- Fixed or ranged experimental parameters.
- Latin hypercube and balanced linear-level experiment designs.
- Descriptive campaign and experiment folder names, with stable machine-readable IDs.
- YAML setup files, a generation manifest, CSV parameter tables and interactive plots.
- Optional campaign-level CALPHAD request handoff to an externally configured adapter.

## Documentation

- [Installation and user guide](USER_GUIDE.md)
- [Windows background operation](WINDOWS_BACKGROUND_TUTORIAL.md)
- [Generated campaign naming and file structure](USER_GUIDE.md#generated-campaign-files)
- [CALPHAD adapter contract](CALPHAD_ADAPTER.md)
- [Tests](USER_GUIDE.md#tests)

## First version

The first version is intended for controlled laboratory use. Before creating campaigns, configure the actual target elements and laboratory-approved operating limits in `config/options.yaml`. Keep site-specific paths and credentials out of version control.

