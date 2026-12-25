param(
    [Parameter(Mandatory=$true)][string]$PackageId,
    [Parameter(Mandatory=$true)][string]$PromptFile,
    [string]$Model = "muse-ember-1.1",
    [string]$Effort = "high",
    [int]$MaxSteps = 60,
    [string]$Workspace = "."
)

$ErrorActionPreference = "Continue"
$MuseCmd = "C:\Users\HP\AppData\Local\Programs\muse\muse.cmd"
$SessionId = [guid]::NewGuid().ToString()
$RunDir = "runs\muse"
New-Item -ItemType Directory -Force -Path $RunDir | Out-Null
New-Item -ItemType Directory -Force -Path "muse-reports" | Out-Null

$JsonlOut = Join-Path $RunDir "$PackageId.jsonl"
$StderrOut = Join-Path $RunDir "$PackageId.stderr.log"
$ExportOut = Join-Path $RunDir "$PackageId-export.json"

$AbsWorkspace = (Resolve-Path $Workspace).Path
$AbsPrompt = (Resolve-Path $PromptFile).Path

Write-Host "[MUSE RUN] Starting $PackageId (session=$SessionId, model=$Model, effort=$Effort, workspace=$AbsWorkspace)"

$CmdLine = "`"$MuseCmd`" exec --json --model $Model --reasoning-effort $Effort --session-id $SessionId --disable-request-user-input --approval-mode never --trust-workspace --max-model-steps $MaxSteps --max-tool-output-bytes 65536 --workspace `"$AbsWorkspace`" --prompt-file `"$AbsPrompt`" > `"$JsonlOut`" 2> `"$StderrOut`""
cmd.exe /c $CmdLine
$ExitCode = $LASTEXITCODE

# Mandatory session export (Section 9)
$ExportCmd = "`"$MuseCmd`" export --session $SessionId --out `"$ExportOut`" > NUL 2>&1"
cmd.exe /c $ExportCmd

# Mandatory detailed Markdown report (Section 9)
& ".\.venv\Scripts\python.exe" "scripts\generate_muse_report.py" $PackageId $SessionId $Model $Effort $JsonlOut $ExportOut

Write-Host "[MUSE DONE] pkg=$PackageId rc=$ExitCode"
exit $ExitCode
