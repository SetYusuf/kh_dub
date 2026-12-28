# Set up the Khmer dubbing system on another Windows laptop.
#   powershell -ExecutionPolicy Bypass -File .\setup_new_pc.ps1
# Needs: NVIDIA card with 4 GB, 16 GB RAM, about 50 GB free on an SSD, Python 3.11, ffmpeg, git. Downloads about 6 GB of Python packages and, for a copy from GitHub, about 12 GB of AI models.
# It can be started again if the internet stops: finished parts are kept.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Test-Last($what) { if ($LASTEXITCODE -ne 0) { throw "FAILED: $what" } }

Write-Host "== 1. This computer"
$gpu = (nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits | Select-Object -First 1) -split ","; Test-Last "no NVIDIA driver found"
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
$free = [math]::Round((Get-PSDrive (Get-Location).Drive.Name).Free / 1GB)
Write-Host "Card: $($gpu[0]) with $([int]$gpu[1]) MB, RAM $ram GB, free here $free GB, $env:NUMBER_OF_PROCESSORS threads"
if ([int]$gpu[1] -lt 3900) { throw "STOP: the graphics card has less than 4 GB. This system will not run well here." }
if ($ram -lt 11) { throw "STOP: less than 12 GB RAM is not enough." }
if ($ram -lt 15) { Write-Warning "Under 16 GB RAM: close other programs while dubbing." }
$need = if (Test-Path models\VoxCPM2-4bit.pt) { 20 } else { 40 }
if ($free -lt $need -and -not (Test-Path .venv-omni)) { throw "STOP: $need GB free space needed." }
git --version; Test-Last "git is missing (git-scm.com)"
py -3.11 --version; Test-Last "Python 3.11 is missing (python.org)"
ffmpeg -version | Select-Object -First 1; Test-Last "ffmpeg is missing from PATH"
foreach ($f in "Voice_folder", "voice_for_chinese_anime", "Emotion_examples", "locked_voices", "moods", "characters") { if (-not (Test-Path $f)) { throw "STOP: $f is missing. Clone the project again." } }

Write-Host "== 2. Checking and mixing programs (.venv)"
if (-not (Test-Path .venv\Scripts\python.exe)) { py -3.11 -m venv .venv; Test-Last "venv" }
.\.venv\Scripts\python -m pip install torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu124; Test-Last "PyTorch 2.5.1"
.\.venv\Scripts\python -m pip install --no-deps -r requirements.lock.txt; Test-Last "packages for .venv"

Write-Host "== 3. Voice maker (.venv-omni)"
if (-not (Test-Path .venv-omni\Scripts\python.exe)) { py -3.11 -m venv .venv-omni; Test-Last "venv" }
.\.venv-omni\Scripts\python -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128; Test-Last "PyTorch 2.8.0"
.\.venv-omni\Scripts\python -m pip install --no-deps -r requirements.voice.txt; Test-Last "packages for .venv-omni"

Write-Host "== 3b. AI models (skips what is already here)"
.\.venv\Scripts\python scripts\get_models.py; Test-Last "AI models: start this file again, finished parts are kept"

Write-Host "== 4. Test: card, models, one Khmer sentence"
.\.venv\Scripts\python scripts\self_test.py; Test-Last "self test"

Write-Host "== 5. Skill link for Claude Code"
$Link = Join-Path $env:USERPROFILE ".claude\skills\claude-khmer-dub"
New-Item -ItemType Directory -Force (Split-Path $Link) | Out-Null
if (-not (Test-Path $Link)) { New-Item -ItemType Junction -Path $Link -Target $PSScriptRoot | Out-Null }
Write-Host "DONE. Next: dub a 60 second clip and time it."
