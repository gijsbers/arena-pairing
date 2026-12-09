param([string]$PreviousInstaller, [string]$PreviousPayload)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if ([bool]$PreviousInstaller -ne [bool]$PreviousPayload) { throw 'Supply both previous installer and previous payload, or neither' }
if ($PreviousInstaller) {
    $PreviousInstaller = (Resolve-Path $PreviousInstaller).Path
    $PreviousPayload = (Resolve-Path $PreviousPayload).Path
}
function Check-Exit($step) { if ($LASTEXITCODE -ne 0) { throw "$step failed: $LASTEXITCODE" } }
# These installation tests use the real AppId. Never run over a personal installation.
$uninstallKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\ArenaChessPairingAssistant_is1'
foreach ($root in @('HKCU:\Software','HKCU:\Software\WOW6432Node','HKLM:\Software','HKLM:\Software\WOW6432Node')) {
    if (Test-Path "$root\Microsoft\Windows\CurrentVersion\Uninstall\ArenaChessPairingAssistant_is1") {
        throw 'Use a disposable Windows test account/VM without Arena Pairing installed'
    }
}
# Remove only the generated installer for this version, if present.
Remove-Item 'installer/ArenaPairing-v1.0.0-Windows-x64-Setup.exe','installer/upgrade-test.txt' -ErrorAction SilentlyContinue
if (-not (Test-Path 'LICENSE' -PathType Leaf)) { throw 'GPL v3 LICENSE is missing from the repository' }
$env:QT_QPA_PLATFORM = 'offscreen'
python -m pip install -r requirements-build.txt
Check-Exit 'pip install'
python -m pip check
Check-Exit 'pip check'
# Full unit tests run on Linux. Windows CI focuses on packaging and smoke tests.
python -m PyInstaller --clean --noconfirm ArenaPairing.spec
Check-Exit 'PyInstaller'
python verify_matching_payload.py build/ArenaPairing/Analysis-00.toc
Check-Exit 'matching dependency audit'
python -c "from windows_payload import verify_bundle; verify_bundle('dist/ArenaPairing')"
Check-Exit 'packaged DLL dependency check'
# Microsoft supplies its runtime separately. Determine a conservative minimum
# from the versions collected by PyInstaller before the runtime DLLs were excluded.
$minVCRuntime = python -c "from windows_payload import minimum_vc_runtime; print(minimum_vc_runtime('build/packaging-policy.json'))"
Check-Exit 'Microsoft runtime prerequisite version'
if ($minVCRuntime -notmatch '^14\.\d+\.\d+\.\d+$') { throw 'Invalid Microsoft runtime prerequisite' }
$env:ARENA_MIN_VC_RUNTIME = $minVCRuntime
Copy-Item 'LICENSE' 'dist/ArenaPairing/LICENSE' -Force
$program = (Resolve-Path 'dist/ArenaPairing/ArenaPairing.exe').Path
function Test-Arena($exe) {
    # Test the normal Windows platform as well as headless PDF rendering.
    # Limit PATH so development DLLs are less likely to mask missing files.
    $savedPath = $env:PATH
    $savedPlatform = $env:QT_QPA_PLATFORM
    try {
        $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
        foreach ($platform in @('offscreen','windows')) {
            $env:QT_QPA_PLATFORM = $platform
            $p = Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) -ArgumentList '--smoke-test' -PassThru
            if (-not $p.WaitForExit(30000)) { $p.Kill(); throw "Arena $platform smoke test timed out" }
            if ($p.ExitCode -ne 0) { throw "Arena $platform smoke test failed: $($p.ExitCode)" }
            Write-Host "Arena $platform smoke test passed"
        }
    } finally {
        $env:PATH = $savedPath
        $env:QT_QPA_PLATFORM = $savedPlatform
    }
}
Test-Arena $program
# Collect installed package license/notice files for review and inclusion.
python collect_notices.py dist/ArenaPairing/ThirdPartyNotices --qt-upstream --vc-runtime-min $minVCRuntime --source-archive-dir build/release-sources/qt
Check-Exit 'license collection'
python -m pip freeze | Set-Content -Encoding ascii 'dist/ArenaPairing/ThirdPartyNotices/build-dependencies.txt'
Check-Exit 'dependency list'
$bundle = (Resolve-Path 'dist/ArenaPairing').Path
Get-ChildItem $bundle -Recurse -File | Where-Object { $_.Extension -in @('.dll','.pyd','.exe') } | Sort-Object FullName | ForEach-Object {
    $hash = (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $($_.FullName.Substring($bundle.Length + 1))"
} | Set-Content -Encoding ascii 'dist/ArenaPairing/ThirdPartyNotices/binary-inventory.txt'
$commit = git rev-parse HEAD
Check-Exit 'source commit'
$pythonVersion = python --version
Check-Exit 'Python version'
@('Arena Pairing 1.0.0', "Source commit: $commit", "$pythonVersion", 'Distribution: offline Windows x64', "Microsoft Visual C++ x64 runtime prerequisite: $minVCRuntime or newer (separate Microsoft download)") | Set-Content -Encoding ascii 'dist/ArenaPairing/BUILD-INFO.txt'
# An obsolete file must be explicitly reviewed; never guess at cleanup paths.
if ($PreviousInstaller) {
    python windows_upgrade.py policy arena.iss $bundle $PreviousPayload
} else {
    python windows_upgrade.py policy arena.iss $bundle
}
Check-Exit 'upgrade payload policy'
# Prefer the real compiler, not a Chocolatey shim, for version provenance.
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 7\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { $compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue; if ($compiler) { $iscc = $compiler.Source } }
if (-not $iscc) { throw 'Inno Setup compiler (ISCC.exe) not found' }
& $iscc 'arena.iss'
Check-Exit 'Inno Setup'
Remove-Item Env:ARENA_MIN_VC_RUNTIME -ErrorAction SilentlyContinue
$setup = (Resolve-Path 'installer/ArenaPairing-v1.0.0-Windows-x64-Setup.exe').Path
$testDir = Join-Path $env:TEMP ("arena-install-test-" + [guid]::NewGuid().ToString())
$p = Start-Process -FilePath $setup -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',"/DIR=`"$testDir`"") -PassThru -Wait
if ($p.ExitCode -ne 0) { throw "Installer test failed: $($p.ExitCode)" }
$dataFixture = Join-Path $testDir 'uninstall-test-user-data.arena'
$fixtureHash = $null
try {
    if (-not (Test-Path (Join-Path $testDir 'LICENSE') -PathType Leaf)) { throw 'Installed GPL license is missing' }
    if ((Get-FileHash (Join-Path $testDir 'LICENSE')).Hash -ne (Get-FileHash 'LICENSE').Hash) { throw 'Installed GPL license differs from the repository' }
    if (-not (Test-Path (Join-Path $testDir 'ThirdPartyNotices/installed-packages.txt') -PathType Leaf)) { throw 'Installed third-party notices are missing' }
    Test-Arena (Join-Path $testDir 'ArenaPairing.exe')
    if (-not (Test-Path (Join-Path $testDir 'ThirdPartyNotices/LGPL-3.0.txt') -PathType Leaf)) { throw 'Installed LGPL license is missing' }
    # Independent fresh-install uninstall safety check.
    Set-Content -Path $dataFixture -Value 'Arena Pairing uninstall safety fixture' -Encoding ascii
    $fixtureHash = (Get-FileHash $dataFixture -Algorithm SHA256).Hash
    # Export audit evidence before uninstalling; verify every installed payload file.
    python export_build_audit.py $bundle $testDir $iscc $setup 'installer/distribution-audit.zip' --packaging-report 'build/packaging-policy.json' --analysis-dir 'build/ArenaPairing'
    Check-Exit 'distribution audit export'
} finally {
    $uninstaller = Join-Path $testDir 'unins000.exe'
    if (Test-Path $uninstaller) {
        $u = Start-Process -FilePath $uninstaller -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -PassThru -Wait
        if ($u.ExitCode -ne 0) { throw "Uninstall failed: $($u.ExitCode)" }
        if (Test-Path (Join-Path $testDir 'ArenaPairing.exe')) { throw 'Application remains after uninstall' }
        if ($fixtureHash) {
            if (-not (Test-Path $dataFixture -PathType Leaf)) { throw 'User-data fixture removed by uninstall' }
            if ((Get-FileHash $dataFixture -Algorithm SHA256).Hash -ne $fixtureHash) { throw 'User-data fixture changed by uninstall' }
            Remove-Item $dataFixture
        }
    } else { throw 'Uninstaller is missing' }
}
# Run a second, distinct test with an actual older installer, without uninstalling
# between versions. In particular do not pass /DIR to the new installer.
function Install-Test($exe, $directory = '') {
    $log = Join-Path (Resolve-Path 'build').Path ('upgrade-' + [guid]::NewGuid().ToString() + '.log')
    $arguments = @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/LANG=english',"/LOG=`"$log`"")
    if ($directory) { $arguments += "/DIR=`"$directory`"" }
    $process = Start-Process -FilePath $exe -ArgumentList $arguments -PassThru -Wait
    if ($process.ExitCode -ne 0) { throw "Installer failed: $($process.ExitCode) ($exe)" }
}
function Test-RegisteredVersion($version) {
    if ((Get-ItemProperty -LiteralPath $uninstallKey).DisplayVersion -ne $version) {
        throw "Unexpected registered Arena Pairing version; expected $version"
    }
}
function Test-Upgrade {
    $oldInfo = @(Get-Content (Join-Path $PreviousPayload 'BUILD-INFO.txt'))
    if ($oldInfo[0] -notmatch '^Arena Pairing (\d+(?:\.\d+){1,3})$') { throw 'Invalid previous BUILD-INFO' }
    $oldVersion = $Matches[1]
    $newVersion = '1.0.0'
    if ([version]$oldVersion -ge [version]$newVersion) { throw 'Upgrade baseline must be older than the current version' }
    if (Test-Path $uninstallKey) { throw 'Unexpected installation before upgrade test' }
    $directory = Join-Path $env:TEMP ("arena-upgrade-test-" + [guid]::NewGuid().ToString())
    $manifest = "$directory-fixtures.json"
    $seeded = $false
    try {
        Install-Test $PreviousInstaller $directory
        Test-RegisteredVersion $oldVersion
        python -c "from pathlib import Path; import sys; from export_build_audit import verify_payload; verify_payload(Path(sys.argv[1]), Path(sys.argv[2]))" $PreviousPayload $directory
        Check-Exit 'previous installed payload'
        Test-Arena (Join-Path $directory 'ArenaPairing.exe')
        python windows_upgrade.py seed-data $directory $manifest
        Check-Exit 'tournament and backup fixtures'
        python windows_upgrade.py seed-settings
        Check-Exit 'preference fixture'
        $seeded = $true
        $uninstaller = Join-Path $directory 'unins000.exe'
        if (-not (Test-Path $uninstaller -PathType Leaf)) { throw 'Previous uninstaller missing' }
        # Upgrade using the previous registered directory, not /DIR.
        Install-Test $setup
        Test-RegisteredVersion $newVersion
        python windows_upgrade.py verify arena.iss $bundle $PreviousPayload $directory
        Check-Exit 'upgraded payload and retired files'
        Test-Arena (Join-Path $directory 'ArenaPairing.exe')
        python windows_upgrade.py check-data $directory $manifest
        Check-Exit 'upgrade user data'
        python windows_upgrade.py check-settings
        Check-Exit 'upgrade preferences'
        $uninstallers = @(Get-ChildItem -LiteralPath $directory -Filter 'unins*.exe' -File)
        if ($uninstallers.Count -ne 1 -or $uninstallers[0].Name -ne 'unins000.exe') { throw 'Upgrade did not reuse the original uninstaller' }
        $u = Start-Process -FilePath $uninstaller -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -PassThru -Wait
        if ($u.ExitCode -ne 0) { throw "Upgrade uninstall failed: $($u.ExitCode)" }
        if ((Test-Path $uninstallKey) -or (Test-Path (Join-Path $directory 'ArenaPairing.exe'))) { throw 'Upgraded application remains registered or installed' }
        # No known old or new payload file should survive uninstallation.
        python -c "import sys; from pathlib import Path; from windows_upgrade import inventory; p=Path(sys.argv[3]); remaining=(inventory(Path(sys.argv[1])) | inventory(Path(sys.argv[2]))) & inventory(p); sys.exit('Installed payload remains: '+str(sorted(remaining)) if remaining else 0)" $PreviousPayload $bundle $directory
        Check-Exit 'upgraded application uninstall inventory'
        python windows_upgrade.py check-data $directory $manifest
        Check-Exit 'uninstall user data'
        python windows_upgrade.py check-settings
        Check-Exit 'uninstall preferences'
        @("Upgrade: $oldVersion -> $newVersion", "Previous installer SHA256: $((Get-FileHash $PreviousInstaller -Algorithm SHA256).Hash)", $oldInfo[1], "New installer SHA256: $((Get-FileHash $setup -Algorithm SHA256).Hash)", 'PASS: previous directory reused, previous and current payload verified, one uninstaller, both smoke-test modes, tournament/backups/user file/preferences preserved on upgrade and uninstall, known payload removed.') | Set-Content -Encoding ascii 'installer/upgrade-test.txt'
    } finally {
        # On failure only use the test installation's own uninstaller; never
        # recursively delete an install directory or any user-data fixtures.
        $cleanup = Join-Path $directory 'unins000.exe'
        try {
            if ((Test-Path $uninstallKey) -and (Test-Path $cleanup)) {
                $u = Start-Process -FilePath $cleanup -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -PassThru -Wait
                if ($u.ExitCode -ne 0) { throw "Upgrade test cleanup failed: $($u.ExitCode)" }
            }
        } finally {
            if ($seeded) {
                python windows_upgrade.py clear-settings
                Check-Exit 'test preference cleanup'
            }
        }
    }
}
if ($PreviousInstaller) { Test-Upgrade }
else { Write-Host 'Fresh installation only; no previous installer supplied.' }
Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
$hash = (Get-FileHash $setup -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $(Split-Path $setup -Leaf)" | Set-Content -Encoding ascii 'installer/SHA256SUMS.txt'
Copy-Item 'dist/ArenaPairing/ThirdPartyNotices/build-dependencies.txt' 'installer/build-dependencies.txt' -Force
Copy-Item 'dist/ArenaPairing/BUILD-INFO.txt' 'installer/BUILD-INFO.txt' -Force
Copy-Item 'dist/ArenaPairing/ThirdPartyNotices/binary-inventory.txt' 'installer/binary-inventory.txt' -Force
$auditHash = (Get-FileHash 'installer/distribution-audit.zip' -Algorithm SHA256).Hash.ToLowerInvariant()
"$auditHash  distribution-audit.zip" | Add-Content -Encoding ascii 'installer/SHA256SUMS.txt'
if ($PreviousInstaller) {
    $upgradeHash = (Get-FileHash 'installer/upgrade-test.txt' -Algorithm SHA256).Hash.ToLowerInvariant()
    "$upgradeHash  upgrade-test.txt" | Add-Content -Encoding ascii 'installer/SHA256SUMS.txt'
}
Get-Item $setup | Select-Object Name,Length
