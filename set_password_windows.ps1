$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$DataDir = Join-Path $Root 'data'
$CredentialFile = Join-Path $DataDir 'password.dpapi'
New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
$SecurePassword = Read-Host 'Enter the SDL Campaign Manager password (minimum 12 characters)' -AsSecureString
$Bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecurePassword)
try {
    $Plain = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Bstr)
    if ($Plain.Length -lt 12) { throw 'Password must contain at least 12 characters.' }
    if ($Plain.ToLowerInvariant() -in @('sdl','password','changeme','changeme123')) { throw 'Choose a less predictable password.' }
    $SecurePassword | ConvertFrom-SecureString | Set-Content -LiteralPath $CredentialFile -Encoding ASCII
} finally {
    if ($Bstr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Bstr) }
    Remove-Variable Plain -ErrorAction SilentlyContinue
}
Write-Output 'Password saved encrypted for this Windows user. Task Scheduler must run as this same user.'
