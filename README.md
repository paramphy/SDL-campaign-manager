# SDL Campaign Manager

[Read the hosted documentation](https://paramphy.github.io/SDL-campaign-manager/)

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

# Usage guide

## Quick start (Windows)

1. Install Python 3.11 or newer.
2. Clone or download this repository to a permanent local folder.
3. Run `install_windows.bat`.
4. Configure the laboratory settings in `config/options.yaml`:
   - Set `available_elements` to the targets physically available.
   - Set every `parameter_limits` maximum to the laboratory-approved operating limit. Do not guess these values.
5. Create a private `config/app_config.local.yaml` for site-specific paths. Keep the SQLite database on the local PC; use `storage_root` for the campaign share.
6. Set a unique login password of at least 12 characters. For an interactive session, use PowerShell:

   ```powershell
   $env:SDL_PASSWORD = "replace-with-a-unique-password"
   ```

   For background startup, run `set_password_windows.ps1` as the Windows account that will run the application.
7. Start with `run_windows.bat`, then open the configured local address (default: `http://127.0.0.1:8001`).

For automatic startup and background operation, see [Windows background setup](WINDOWS_BACKGROUND_TUTORIAL.md). For an existing installation, back up the database and campaign storage before updating. See [database migration](#updating-an-existing-installation) below.

## Create a campaign

1. Select **New campaign** and choose the available target elements.
2. Enter the researcher/group and scientific objective.
3. Enable the required deposition and post-processing stages.
4. Set each parameter as **Fixed** or **Vary** with lower and upper bounds.
5. Choose Latin hypercube sampling or the balanced linear-level design and specify the requested experiment count.
6. Select characterization methods and save the campaign.
7. Generate the experiment set from the campaign detail page.

The application creates descriptive campaign and experiment directories. Campaign definitions are immutable after creation; a generated experiment set is not overwritten. Create a new campaign when a different design is needed.

## Sampling methods

- **Latin hypercube:** space-filling sampling over the selected parameter ranges. The random seed is recorded for reproducibility.
- **Balanced linear-level design:** evenly spaced marginal levels with a deterministic permutation. It is not a full factorial design; inspect correlations before scientific interpretation.
- **All parameters fixed:** one unique experiment is generated, regardless of a larger requested count.

## Generated campaign files

```text
<CAMPAIGN_NAME>/
  campaign_master.yaml
  experiment_setup.yaml
  versions/v001/experiment_setup.yaml
  experiments/
    generation_manifest.yaml
    <DESCRIPTIVE_EXPERIMENT_NAME>/
      experiment_setup.yaml
  analysis/
    parameter_variations.csv
    plots/
  calphad/
    request.yaml
    status.json
    result.json
```

The generation manifest maps stable experiment IDs (for example, `EXP_0001`) to descriptive folder names. **Do not rename generated experiment folders or change the stable IDs or `experiment_setup.yaml` filename.** Downstream orchestration uses the manifest to resolve the directory.

## Configuration and data safety

- `config/options.yaml` defines available materials, methods and parameter limits. Configure limits using approved equipment envelopes before creating campaigns.
- Put machine-specific paths in the ignored `config/app_config.local.yaml`; do not commit laboratory network paths or secrets.
- Keep the live SQLite database on the application PC, not on SMB/NFS. Configure `database_backup_path` for a backup on shared storage.
- Back up `data/campaigns.db`, the private configuration, and the campaign storage folder before upgrading.
- The public app configuration binds to localhost. Do not expose the application directly to the public internet. Network use requires restricted access and a trusted HTTPS reverse proxy.

## Updating an existing installation

Stop the application and back up the existing database and campaign storage. The database migration utility copies the old database into the configured local database location and preserves both the source and a previous local target backup:

```powershell
.\.venv\Scripts\python.exe .\migrate_database.py "\\SERVER\SHARE\path\to\old-campaigns.db"
```

Use the actual source path. Do not remove the old database or campaign share until the migrated application has been checked.

## Optional CALPHAD adapter

The application can write one CALPHAD request per campaign definition. Actual thermodynamic calculations require an external, configured solver adapter. See [CALPHAD adapter contract](CALPHAD_ADAPTER.md).

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Legacy desktop editor

`sdl_campaign_manager.py` is deprecated. It writes the legacy schema version
1.0 and is retained only for legacy inspection/reproduction. Use the web
Campaign Manager for new schema version 2.0 campaigns. Do not mix its output
with current web campaign definitions without an explicit migration.
