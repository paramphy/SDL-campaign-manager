# SDL Campaign Manager — user guide

This guide covers the first version of the SDL Campaign Manager web application.

## 1. Installation (Windows)

1. Install Python 3.11 or newer.
2. Place the repository in a permanent local directory.
3. Run `install_windows.bat`.
4. Edit `config/options.yaml`:
   - Set `available_elements` to the symbols of targets physically available in the laboratory.
   - Set every `parameter_limits` maximum to the approved operating limit for the actual equipment. A parameter with an unset maximum is intentionally blocked. Do not guess limits.
5. Create `config/app_config.local.yaml` for local storage paths. Keep the SQLite database on the application PC; campaign files may be stored on the lab share.
6. Set a unique password (at least 12 characters). For a manual session, set `SDL_PASSWORD` in PowerShell. For background operation, run `set_password_windows.ps1` as the Windows account that will own the scheduled task.
7. Start with `run_windows.bat`. Open the address configured in `config/app_config.yaml` (default: `http://127.0.0.1:8001`).

For hidden background operation and automatic startup at sign-in, follow [the Windows background guide](WINDOWS_BACKGROUND_TUTORIAL.md).

## 2. Configure the laboratory

### `config/options.yaml`

This file controls the selectable substrates, geometries, deposition methods, processing methods, available elements and parameter limits. Review it with the instrument/equipment owner before using the application.

### `config/app_config.local.yaml`

Use this ignored local override for machine-specific paths. Example:

```yaml
storage_root: \\\\LAB-SERVER\\SDL\\Campaigns
database_path: ./data/campaigns.db
database_backup_path: \\\\LAB-SERVER\\SDL\\Backups\\campaigns.db
host: 127.0.0.1
port: 8001
session_cookie_secure: false
```

Keep `database_path` on a local disk. Do not put the live SQLite database on an SMB/NFS share. The optional backup path can point to shared storage.

Do not commit `app_config.local.yaml`, passwords, session secrets, DPAPI files or lab-internal paths.

## 3. Create and generate a campaign

1. Sign in and select **New campaign**.
2. Select the target elements available in the laboratory.
3. Enter the researcher/group and scientific objective.
4. Enable deposition and/or post-processing as required.
5. For each scientific parameter, choose **Fixed** or **Vary**. For a varied parameter, enter lower and upper bounds.
6. Select the experiment design method and requested number of experiments.
7. Select characterization techniques and save the campaign.
8. Open the campaign detail page and generate the experiment set.

### Sampling methods

- **Latin hypercube sampling** stratifies each varied parameter range to produce a space-filling design. The seed is recorded for reproducibility.
- **Balanced linear-level design** assigns evenly spaced marginal levels and permutes their order. It is not a full factorial grid. Inspect the generated correlation structure before interpreting the design.
- If every active parameter is fixed, the generator creates one unique experiment; the manifest records requested and actual counts.

Only parameters belonging to enabled synthesis stages are used for newly generated experiments. The current RTP setup contains one treatment step.

## 4. Names and generated files

Campaign folders use a descriptive pattern:

```text
<ELEMENTS>_<PROCESS>_<UTC_TIMESTAMP>
```

For example: `Cu-Zn-S_SULF_20261225T084500Z`.

Generated experiment folders use a descriptive name such as:

```text
Cu-Zn-S_SULF_t30m_P5mT_001
```

Stable identifiers are separate:

- `CMP_...` is the campaign database/API identity.
- `EXP_0001` is the stable experiment identity used by orchestration.
- `experiment_setup.yaml` remains the setup filename.

The generation manifest at `experiments/generation_manifest.yaml` maps stable experiment IDs to descriptive names and directories. Downstream orchestration must use this mapping rather than assume directories are named `EXP_xxxx`.

Typical campaign folder:

```text
<CAMPAIGN_NAME>/
  campaign_master.yaml
  experiment_setup.yaml
  versions/
    v001/experiment_setup.yaml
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

The generated analysis includes a CSV parameter table and interactive Plotly plots. Plotly's JavaScript bundle is stored locally with the plots for offline viewing.

**Campaign definitions are immutable.** The first version is preserved under `versions/v001`. Experiment generation does not overwrite an existing experiment set. If a different design is needed, create a new campaign. Do not manually rename, delete or overwrite generated experiment directories.

## 5. Updating an existing installation

Stop the application and back up:

- `data/campaigns.db`
- `config/app_config.local.yaml` and `config/options.yaml`
- The campaign storage folder on the shared drive

The database now belongs on the application PC. If migrating an older database from a share, run the migration tool while the application is stopped:

```powershell
.\.venv\Scripts\python.exe .\migrate_database.py "\\SERVER\SHARE\path\to\old-campaigns.db"
```

Replace the example source path with the actual database path. The migration tool does not modify the source and preserves a previous local target database as a safety copy. Keep the old source and campaign files until you have verified the updated application.

## 6. CALPHAD handoff

When enabled, the Campaign Manager writes one CALPHAD request per campaign-definition content hash. It does not perform thermodynamic calculations itself. A solver adapter must be configured with `CALPHAD_COMMAND`; see [the adapter contract](CALPHAD_ADAPTER.md).

## 7. Run the tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The tests cover configuration serialization, naming, experiment generation, database migration and web routes.

## 8. Scope and operational boundary

The Campaign Manager creates and organizes experiment definitions. It does not execute synthesis or characterization tasks and does not directly control instruments. Those responsibilities belong to the separate orchestrator and instrument agents.

The default app configuration binds to localhost. For access from other computers, use a restricted trusted lab network and a trusted HTTPS reverse proxy. Do not expose this development-oriented deployment directly to the public internet.
