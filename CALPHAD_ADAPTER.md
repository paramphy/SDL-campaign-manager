# Campaign-level CALPHAD adapter contract

The Campaign Manager creates **one request per campaign-definition content hash** at:

`<campaign>/calphad/request.yaml`

It does not launch one calculation per generated experiment. The request contains
campaign ID, selected elements, stoichiometry/parameter bounds, candidate phases,
and expected outputs (phase list and Gibbs energy by phase).

## Connect the actual thermodynamic engine

Set the environment variable `CALPHAD_COMMAND` on the Campaign Manager host to
an executable adapter command. The Campaign Manager appends:

`--request <absolute path to request.yaml> --output <absolute path to calphad folder>`

The adapter is responsible for reading the request, calling the installed/licensed
thermodynamic package and database, and writing its results to the output folder.
A recommended output contract is:

- `result.json`: `{"phases": [{"name": "...", "gibbs_energy": ..., "unit": "J/mol"}], "solver": "...", "database": "..."}`
- `status.json`: `{"status": "completed", "request_id": "...", "definition_sha256": "...", "message": "..."}`

The adapter should update `status.json` to `running`, then `completed` or `error`.
The Campaign Manager currently creates the request and submits the configured
adapter; it does not fabricate phase or Gibbs-energy results. A real Thermo-Calc
or other CALPHAD integration cannot be completed without knowing the selected
solver, thermodynamic database, license/API availability, and the required
composition/temperature calculation conditions.


## Status and retry requirements

Every adapter status update must preserve both `request_id` and `definition_sha256` from
`request.yaml`. Valid statuses are `queued`, `submitted`, `running`, `completed`,
and `error`. The adapter must write status updates atomically (write a temporary
file in the same directory and replace `status.json`).

The Campaign Manager does not resubmit a matching request that is already
`submitted`, `running`, or `completed`. Requests in `queued` or `error` can be
submitted again when the adapter command becomes available. An owner can also
use **Retry CALPHAD request** on the campaign page for an explicit retry.

On Windows, configure `CALPHAD_COMMAND` with a properly quoted executable path
when it contains spaces, for example:

```powershell
$env:CALPHAD_COMMAND = '"C:\CALPHAD Tools\adapter.exe"'
```

The adapter receives the appended `--request` and `--output` arguments.
