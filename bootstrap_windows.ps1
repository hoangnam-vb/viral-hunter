param([switch]$Scan)
# Run once from START_VIRAL_HUNTER.bat. Only app-local dependencies are installed.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$runtime = Join-Path $root '.runtime'
$venvPython = Join-Path $root '.venv\Scripts\python.exe'
$pythonDir = Join-Path $runtime 'python'
$pythonExe = Join-Path $pythonDir 'python.exe'
$requirements = Join-Path $root 'requirements.txt'
$adb = Join-Path $root 'platform-tools\adb.exe'

function Assert-ExitCode([string]$operation) {
    if ($LASTEXITCODE -ne 0) { throw "$operation failed (exit code $LASTEXITCODE)." }
}

$stage = 'Runtime'
try {
    if ($Scan) {
        $stage = 'YouTubeScan'
        if (-not (Test-Path $venvPython)) { $stage = 'MissingPython'; throw 'Missing Python' }
        & $venvPython youtube_collector.py --mode both --max-terms 8 *> $null
        Assert-ExitCode 'YouTube scan'
        exit 0
    }
    New-Item -ItemType Directory -Path $runtime -Force | Out-Null

    if (-not (Test-Path $venvPython)) {
        if (-not (Test-Path $pythonExe)) {
            $stage = 'PythonInstall'
            $arch = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
            if ($arch -eq 'X64') {
                $filename = 'python-3.13.17-amd64.exe'
                $expected = '5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190'
            } elseif ($arch -eq 'Arm64') {
                $filename = 'python-3.13.17-arm64.exe'
                $expected = '3089a1977c32b26f5078e5a7d0285b7a861b8c96250c5dac3b6af59fbe9e9a75'
            } else {
                throw 'Only 64-bit Windows (x64 or ARM64) is supported by this installer.'
            }
            $installer = Join-Path $runtime $filename
            Write-Host '[1/4] Downloading Python from python.org...'
            Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.13.17/$filename" -OutFile $installer -UseBasicParsing -TimeoutSec 300
            if ((Get-FileHash -Path $installer -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) {
                throw 'Python checksum mismatch. Installation stopped.'
            }
            $signature = Get-AuthenticodeSignature -FilePath $installer
            if ($signature.Status -ne 'Valid') { throw 'Python installer signature is invalid.' }
            Write-Host '[1/4] Installing Python for this application...'
            $arguments = "/quiet InstallAllUsers=0 Include_launcher=0 PrependPath=0 Include_pip=1 Include_test=0 TargetDir=`"$pythonDir`""
            $process = Start-Process -FilePath $installer -ArgumentList $arguments -Wait -PassThru
            if ($process.ExitCode -ne 0 -or -not (Test-Path $pythonExe)) {
                throw "Python installation failed (exit code $($process.ExitCode))."
            }
            Remove-Item -Path $installer -Force
        }
        $stage = 'PythonVenv'
        Write-Host '[2/4] Creating isolated Python environment...'
        & $pythonExe -m venv (Join-Path $root '.venv')
        Assert-ExitCode 'Virtual environment creation'
    }

    $stage = 'Pip'
    $stamp = Join-Path $root '.venv\.viral_requirements_sha256'
    $hash = (Get-FileHash -Path $requirements -Algorithm SHA256).Hash
    $installedHash = if (Test-Path $stamp) { (Get-Content $stamp -Raw).Trim() } else { '' }
    if ($installedHash -ne $hash) {
        Write-Host '[2/4] Installing application libraries...'
        & $venvPython -m pip install --disable-pip-version-check -r $requirements
        Assert-ExitCode 'Python dependency installation'
        Set-Content -Path $stamp -Value $hash -NoNewline -Encoding ASCII
    }

    $stage = 'Dependencies'
    & $venvPython -c 'import streamlit, requests, pandas, dotenv'
    Assert-ExitCode 'Dependency check'
    $stage = 'ADB'
    if (-not (Test-Path $adb)) {
        Write-Host '[3/4] Installing Android Platform Tools from Google...'
        $archive = Join-Path $runtime 'platform-tools-windows.zip'
        Invoke-WebRequest -Uri 'https://dl.google.com/android/repository/platform-tools-latest-windows.zip' -OutFile $archive -UseBasicParsing -TimeoutSec 300
        Expand-Archive -Path $archive -DestinationPath $root -Force
        if (-not (Test-Path $adb)) { throw 'Android Platform Tools installation failed.' }
        Remove-Item -Path $archive -Force
    }

    $stage = 'Config'
    $envFile = Join-Path $root '.env'
    if (-not (Test-Path $envFile)) {
        Copy-Item -Path (Join-Path $root '.env.example') -Destination $envFile
    }
    $stage = 'SQLite'
    Write-Host '[4/4] Checking local database...'
    & $venvPython -c 'from core import connect, initialize; db=connect(); initialize(db); db.close()'
    Assert-ExitCode 'Database initialization'

    $stage = 'Streamlit'
    Write-Host 'Setup complete. Opening Viral Hunter AI at http://127.0.0.1:8501'
    $agent = Start-Process -FilePath $venvPython -ArgumentList 'posting_agent.py' -WorkingDirectory $root -NoNewWindow -PassThru
    try {
        & $venvPython -m streamlit run (Join-Path $root 'dashboard.py') --server.address 127.0.0.1 --browser.gatherUsageStats false
        Assert-ExitCode 'Dashboard'
    } finally {
        if (-not $agent.HasExited) { $agent.Kill() }
    }
} catch {
    $failure = $_.Exception.GetType().Name
    $rc = if ($stage -eq 'PythonInstall' -and $process) { $process.ExitCode } elseif ($LASTEXITCODE) { $LASTEXITCODE } else { $null }
    Write-Host "Loi khoi dong: $stage ($failure). Kiem tra mang, quyen ghi va thu lai." -ForegroundColor Red
    $held = $false
    $mutex = New-Object System.Threading.Mutex($false, 'Local\ViralHunterStartup')
    try {
        $held = $mutex.WaitOne(3000)
        if (-not $held) { exit 1 }
        $folder = Join-Path $root 'local_data\logs'
        New-Item -ItemType Directory -Path $folder -Force | Out-Null
        $log = Join-Path $folder 'startup.log'
        if ((Test-Path $log) -and (Get-Item $log).Length -ge 5MB - 1024) {
            foreach ($i in 3,2,1) {
                $source = if ($i -eq 1) { $log } else { "$log.$($i-1)" }
                if (Test-Path $source) { Move-Item $source "$log.$i" -Force }
            }
        }
        $record = @{
            time = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ss.fff+00:00')
            module = 'Launcher'
            id = [guid]::NewGuid().ToString()
            code = $stage
            exception = $failure
            exit_code = $rc
            level = if ($Scan) { 'ERROR' } else { 'CRITICAL' }
            status = 'Can kiem tra'
            message = "Loi $stage. Kiem tra mang, dung luong, quyen ghi va chay lai START_VIRAL_HUNTER.bat."
        }
        Add-Content -LiteralPath $log -Value ($record | ConvertTo-Json -Compress) -Encoding UTF8
        Write-Host "Log: $log"
        exit 37
    } catch {
        Write-Host 'Khong ghi duoc startup.log.'
        exit 1
    } finally {
        if ($held) { $mutex.ReleaseMutex() }
        $mutex.Dispose()
    }
}
