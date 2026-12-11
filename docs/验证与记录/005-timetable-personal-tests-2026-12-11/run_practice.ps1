param(
    [ValidateSet('dates','conflicts','permissions','parameters','imports','regression')]
    [string]$Phase = 'regression',
    [string]$Python
)
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$apiDir = Join-Path $repoRoot 'apps\api'
if (-not $Python) { $Python = Join-Path $apiDir '.venv\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $Python)) { throw "Python interpreter not found: $Python" }
$Python = (Resolve-Path -LiteralPath $Python).Path
$env:PYTHONPATH = $apiDir
$env:PYTHONUTF8 = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$evidence = Join-Path $PSScriptRoot 'reruns'
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
$selection = switch ($Phase) {
    'dates' { 'calendar_boundary' }
    'conflicts' { 'odd_even or shared_period or disjoint_weeks' }
    'permissions' { 'other_account or foreign_course or deleted_entry' }
    'parameters' { 'invalid_entry or overlapping_period' }
    'imports' { 'csv_preview or repeat_import or batch_conflict' }
}
$pytestArguments = @('-m','pytest','test_personal_timetable.py','--tb=short','--color=no')
if ($Phase -eq 'regression') {
    $env:COVERAGE_FILE = Join-Path $evidence '.coverage'
    $pytestArguments += @('-q','-p','pytest_cov.plugin',
        '--cov=app.modules.timetable.schemas','--cov=app.modules.timetable.service',
        '--cov-report=term',('--cov-report=json:'+(Join-Path $evidence 'coverage.json')),
        ('--junitxml='+(Join-Path $evidence 'results.xml')))
} else {
    $pytestArguments += @('-v','-k',$selection)
}
Push-Location -LiteralPath $PSScriptRoot
try {
    Write-Host "Test phase: $Phase"
    Write-Host "Python: $Python"
    $ErrorActionPreference = 'Continue'
    & $Python @pytestArguments 2>&1 | Tee-Object -FilePath (Join-Path $evidence "$Phase.log")
    $testExitCode = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    Set-Content -LiteralPath (Join-Path $evidence "$Phase.exitcode") -Value $testExitCode -Encoding ASCII
    Write-Host "Process exit code: $testExitCode"
} finally {
    Pop-Location
}
exit $testExitCode
