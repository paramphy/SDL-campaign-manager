# SDL Campaign Manager

A web application for defining, preparing, and organizing combinatorial thin-film experiments. Researchers configure campaign-level scientific objectives and synthesis/characterization settings; the application stores the campaign definition as YAML and generates individual experiment setup files.

The Campaign Manager is a preparation and configuration tool. It does not directly control instruments. Experiment execution is handled by the separate SDL orchestration and instrument-agent software.

## What the application does

- Builds campaign definitions using the configured periodic-table target list.
- Lets the researcher specify relative stoichiometric coefficients for selected deposition targets.
- Configures deposition and post-processing stages independently.
- Supports fixed values and lower/upper ranges for scientific parameters.
- Generates experiment designs using Latin hypercube sampling or a linear-range grid.
- Writes one YAML setup file for each generated experiment.
- Produces a CSV table and interactive Plotly HTML plots describing the generated design.
- Stores an immutable initial campaign-definition version and keeps campaign metadata in the application database.
- Can write a campaign-level CALPHAD request for an externally configured solver adapter.

## Installation and launch (Windows)

1. Back up the existing `config/app_config.yaml`, `data/`, and campaign storage folder.
2. Deploy the application source, including the `app/` directory.
3. Merge the supplied `config/options.yaml` settings while preserving the existing `config/app_config.yaml`.
4. Edit `config/options.yaml` and set `available_elements` to the symbols of the sputtering targets physically available in the lab. For example, `['Cu', 'Zn', 'S']`. An empty list enables all elements.
5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Set a unique application password before first launch. For interactive development, you can set it in the current PowerShell session:

   ```powershell
   $env:SDL_PASSWORD = "replace-with-a-unique-password-at-least-12-characters"
   ```

   For multiple individual accounts, set `SDL_USERS_JSON` to a JSON object mapping usernames to unique passwords (each at least 12 characters), for example:

   ```powershell
   $env:SDL_USERS_JSON = '{"researcher1":"unique-password-one","researcher2":"unique-password-two"}'
   ```

   When `SDL_USERS_JSON` is set, it replaces the single-account `SDL_USERNAME` / `SDL_PASSWORD` configuration. Set `SDL_SESSION_SECRET` to a long random secret for managed deployments. Failed logins are throttled per client address.

7. Configure the approved physical operating limits in `config/options.yaml`. Every parameter maximum is intentionally unset in the public example; the app refuses to accept that parameter until the laboratory-approved maximum is supplied. Do not guess these values.

8. Run `run_windows.bat` and open the configured address. The tracked configuration defaults to localhost. To expose the app on a network, set up HTTPS through a trusted reverse proxy, restrict network access, and enable secure session cookies.

For a hidden background process and automatic startup at Windows sign-in, run `set_password_windows.ps1` once as the scheduled-task Windows user. It stores the password encrypted with Windows DPAPI. Then follow [WINDOWS_BACKGROUND_TUTORIAL.md](WINDOWS_BACKGROUND_TUTORIAL.md).

### Updating an existing installation

The app now keeps SQLite on the application PC. **Before starting the updated app for the first time**, stop the old app and copy its existing database into the new local database location with:

```powershell
.\\.venv\\Scripts\\python.exe .\\migrate_database.py "\\\\SERVER\\SHARE\\path\\to\\old-campaigns.db"
```

Use the real old database path. The migration tool preserves any existing local database as a `.before-migration` safety copy and never deletes the source database. Keep the old database backup and campaign share intact until you verify the dashboard and campaign pages.

## Creating a campaign

1. Open **New campaign**.
2. Select the available deposition target elements in the periodic table.
3. Enter the researcher/group name and the scientific objective.
4. Enable or disable deposition and post-processing as appropriate.
5. Configure each active scientific parameter as either:
   - **Fixed** — one value is used for every experiment.
   - **Vary** — lower and upper bounds are sampled to create the experiment set.
6. Choose the experiment preparation method and requested number of experiments.
7. Select the required characterization techniques and save the campaign.
8. Generate the experiment set from the campaign detail page.

The form has one deposition-thickness control, represented internally by the `thickness_AD` parameter. It can be fixed or varied like the other numeric deposition parameters. The unused `materials.areal_density` field is not copied into generated experiment YAML.

### Deposition and post-processing

Deposition parameters can include:

- Target-element stoichiometry coefficients.
- Thickness / areal density (`thickness_AD`).
- Sputtering pressure (`pressure_mTorr`).
- Deposition rate (`rate_%`).
- The combinatorial-deposition flag.

Post-processing supports the configured methods Sulfurization, Oxidation, and Annealing. Its numeric setpoints include:

- RTP temperature (`temperature_c`).
- Treatment duration (`duration_min`).
- Gas pressure (`gas_pressure_hPa`).
- Ramp rate (`ramp_C_per_min`).
- Cooling rate (`cooling_rate_c_per_min`).
- Quench threshold (`quench_at_percent`).

Only parameters belonging to enabled stages are used for newly generated experiments. Stale parameters for disabled stages in older campaign definitions are ignored during generation.

The RTP setup contains one treatment step. The generated experiment YAML stores its setpoints under `synthesis.post_processing.setpoints.steps[0]`.

### Experiment preparation methods

**Latin hypercube sampling**

Creates a space-filling design by stratifying each varying parameter range. The random seed is recorded in the campaign definition so that the design can be reproduced.

**Balanced linear-level design**

Assigns every varying parameter evenly spaced marginal levels and permutes their order to reduce pairwise correlations. It is a balanced design, not a full factorial grid. The random seed controls the deterministic permutation search. Inspect the generated correlation structure before using the design for scientific inference.

If all active parameters are fixed, the application generates one unique experiment, even if a larger experiment count was requested. The generation manifest records the requested and actual counts.

## Naming and orchestration compatibility

The naming scheme deliberately separates **stable machine identifiers** from **human-readable descriptive names**.

### Stable identifiers — do not change

The following identifiers and paths are part of the file-system contract used by downstream orchestration and instrument agents:

- Campaign ID, for example `CMP_Cu-Zn-S_SULF_20261225T084500Z`, remains the database/API identity. New IDs are derived from the immutable descriptive campaign name; existing IDs are never rewritten.
- Experiment ID, for example `EXP_0001`, remains the stable orchestration/task identity.
- Experiment setup filename remains `experiment_setup.yaml`.

New campaign folders and experiment folders use descriptive names. The stable IDs remain in the YAML and generation manifest. Orchestration must resolve experiment IDs to directories through `experiments/generation_manifest.yaml`; it must not assume that an experiment directory is named `EXP_xxxx`.

### Descriptive campaign name

The campaign name is generated from the selected target elements, process code, and campaign creation time:

```text
<ELEMENTS>_<PROCESS>_<UTC_TIMESTAMP>
```

Example:

```text
Cu-Zn-S_SULF_20261225T084500Z
```

The selected target elements retain their selection order. Sulfur (`S`) and oxygen (`O`) are appended to the descriptive material token when sulfurization or oxidation is selected and the element is not already present. Process codes are:

| Process | Code |
|---|---|
| Sulfurization | `SULF` |
| Oxidation | `OX` |
| Annealing | `ANN` |
| Sulfurization + Oxidation | `SULF-OX` |
| No post-processing | `ASDEP` |

The UTC creation timestamp is persisted in the campaign YAML. The campaign ID is a readable `CMP_<campaign-name>` identifier. Campaign folders and definitions are immutable after creation. Existing campaigns continue using the storage path already recorded in the database.

### Descriptive experiment name

Each generated experiment YAML contains an additional `experiment_name` field. Its format is:

```text
<ELEMENTS>_<PROCESS>_<PARAMETER1><VALUE1>_<PARAMETER2><VALUE2>_<SEQUENCE>
```

For example:

```text
Cu-Zn-S_SULF_t30m_P5mT_001
```

The application ranks genuinely varying scientific numeric parameters using their normalized range:

```text
(maximum - minimum) / max(abs(minimum), abs(maximum))
```

The two parameters with the largest normalized ranges are included in the descriptive name. Fixed parameters, metadata, booleans, and internal identifiers are excluded. If only one scientific parameter varies, only that parameter is included. If none vary, the name contains the material token, process code, and sequence number.

Parameter abbreviations include `T` (temperature), `t` (duration), `D` (deposition thickness / areal density, stored in AD), `P` (sputtering pressure), and `X<Element>` (stoichiometry coefficient). Values are formatted compactly for use in names. The `D...AD` label is not a unit conversion. The physical unit and meaning of `thickness_AD` must be explicitly defined by the lab configuration before this parameter is used. Experiment YAML is written without YAML anchors/aliases, so repeated dictionaries are serialized independently.

The final three-digit sequence component keeps descriptive names unique when rounded parameter values coincide. The complete parameter ranking is saved in the generation manifest and campaign naming metadata.

**Important:** `experiment_name` is both the descriptive name and the new experiment-directory name. It does not replace `experiment_id`. Orchestration should continue using the stable `experiment_id` as its identity and resolve its folder using the manifest mapping.

## Generated files

A campaign storage directory has the following general structure:

```text
<ELEMENTS>_<PROCESS>_<UTC_TIMESTAMP>/
  campaign_master.yaml
  experiment_setup.yaml
  versions/
    v001/
      experiment_setup.yaml
  experiments/
    generation_manifest.yaml
    <descriptive-experiment-name>/
      experiment_setup.yaml
    <descriptive-experiment-name>/
      experiment_setup.yaml
  analysis/
    parameter_variations.csv
    plots/
      <parameter>.html
      experiment_space.html
      parallel_coordinates.html
  calphad/
    request.yaml
    status.json
    result.json
```

- `campaign_master.yaml` is the current campaign definition used for experiment generation.
- `experiment_setup.yaml` at the campaign root is the compatibility copy of the latest campaign definition.
- `versions/` stores saved campaign-definition versions.
- Each `experiments/<experiment_name>/experiment_setup.yaml` contains the sampled values, stable `experiment_id`, descriptive `experiment_name`, and descriptive `campaign_name`.
- `generation_manifest.yaml` maps each stable `experiment_id` to its descriptive name, directory, and setup filename, in addition to generation and parameter-ranking metadata.
- `analysis/` contains the sampled parameter table and plots. Each sampled numeric parameter has its own plot; an experiment-space plot is also produced when at least two numeric parameters are available.

Each immutable campaign is intended to have one generated experiment set. Generation stops if experiment directories already exist; do not manually delete or overwrite them. If the experimental design must change, create a new campaign. Existing campaigns retain the storage path already recorded in the database; only newly created campaigns use descriptive campaign-folder names.

## Characterization options

The campaign form can configure the available characterization techniques, including:

- Hyperspectral imaging in reflection-only or reflection-and-transmission mode.
- RGB imaging in transmission mode.
- Sheet-resistance measurement.
- XRD, Raman, SEM/EDS, optical profilometry, and the Thorlabs camera.

The selected characterization configuration is copied into each generated experiment setup.

## CALPHAD integration

When CALPHAD is enabled and a campaign definition is saved, the Campaign Manager writes one campaign-level CALPHAD request. It does not run a separate CALPHAD calculation for every experiment.

Actual phase or Gibbs-energy calculations require an external solver adapter configured through `CALPHAD_COMMAND`. See [CALPHAD_ADAPTER.md](CALPHAD_ADAPTER.md). This repository does not itself provide a thermodynamic database, solver licence, or solver-specific adapter.

## Background execution on Windows

See [WINDOWS_BACKGROUND_TUTORIAL.md](WINDOWS_BACKGROUND_TUTORIAL.md). The documented setup uses `install_windows.bat` and Windows Task Scheduler to run `start_background.ps1`. Logs are written to `logs/`; use `stop_background.ps1` to stop the background process.

## Tests

Install development dependencies and run the regression suite:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

Tests cover campaign serialization, experiment generation, naming metadata, and the compatibility requirement that descriptive experiment names do not alter internal experiment IDs, folder names, or setup filenames.


## Security, storage and deployment notes

- The tracked `config/app_config.yaml` is a safe example. Put site-specific storage paths in the ignored `config/app_config.local.yaml`; never commit internal network paths. The app and launchers both read the local override.
- SQLite is always kept on the Campaign Manager host's local disk. Set `database_backup_path` in `config/app_config.local.yaml` to a backup file on the shared storage. The application uses SQLite's online backup API after campaign creation and atomically replaces the backup file. Do not place the live SQLite database on SMB/NFS.
- `host` and `port` are read by `run_server.py`. The safe example binds to localhost. Network deployment requires a trusted HTTPS reverse proxy and restricted firewall access.
- Each generated experiment records `campaign_version` and points to the immutable `versions/vNNN/experiment_setup.yaml` definition used to generate it. The generation manifest records the same version.
- Plotly HTML files share one local JavaScript bundle per campaign and can be opened without internet access.
- Configure `parameter_limits` in `config/options.yaml` from the validated equipment operating envelopes. The public example deliberately leaves maximums unset, which blocks use until configured.


## Legacy desktop editor

`sdl_campaign_manager.py` is deprecated. It writes the legacy schema version
1.0 and is retained only for legacy inspection/reproduction. Use the web
Campaign Manager for new schema version 2.0 campaigns. Do not mix its output
with current web campaign definitions without an explicit migration.
