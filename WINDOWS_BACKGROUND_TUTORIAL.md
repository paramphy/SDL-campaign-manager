# Windows start and stop

## One-time setup

1. Install Python 3.11 or newer.
2. Double-click `install_windows.bat` to create the virtual environment and install dependencies.
3. Configure `config\app_config.yaml` and `config\options.yaml`. Use a UNC path for the lab SMB share.

## Start

Open PowerShell in the application folder and run:

```powershell
.\start_background.ps1
```

The server starts in the background. Open `http://localhost:8001/` (or the configured port) and log in with:

- Username: `SDL`
- Password: `SDL`

No password is needed to start the server.

## Stop

Run:

```powershell
.\stop_background.ps1
```

Logs and the process ID are stored in the `logs` folder. If startup fails, inspect `logs\stderr.log` and `logs\stdout.log`.

The application is configured with a simple shared login and should only be used on a trusted, restricted lab network. Do not expose it to the public internet.
