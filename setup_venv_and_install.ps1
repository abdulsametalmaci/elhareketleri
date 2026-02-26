param(
	[string]$EnvRoot = "C:\mp_env",
	[string]$PythonCmd = "python"
)

$ErrorActionPreference = "Stop"

Write-Host "[1/5] ASCII-safe hedef klasör hazırlanıyor: $EnvRoot"
if (-not (Test-Path $EnvRoot)) {
	New-Item -ItemType Directory -Path $EnvRoot | Out-Null
}

$venvPath = Join-Path $EnvRoot ".venv"

Write-Host "[2/5] Virtual environment oluşturuluyor: $venvPath"
if (-not (Test-Path $venvPath)) {
	& $PythonCmd -m venv $venvPath
}

$pyExe = Join-Path $venvPath "Scripts\python.exe"
if (-not (Test-Path $pyExe)) {
	throw "Python bulunamadı: $pyExe"
}

Write-Host "[3/5] pip güncelleniyor"
& $pyExe -m pip install --upgrade pip

$requirementsFromProject = Join-Path $PSScriptRoot "requirements.txt"

if (Test-Path $requirementsFromProject) {
	Write-Host "[4/5] requirements.txt yükleniyor: $requirementsFromProject"
	& $pyExe -m pip install -r $requirementsFromProject
} else {
	Write-Host "[4/5] requirements.txt yok; temel paketler yükleniyor"
	& $pyExe -m pip install mediapipe opencv-python numpy
}

Write-Host "[5/5] Kurulum tamamlandı"
Write-Host ""
Write-Host "Kullanım:"
Write-Host "  & '$venvPath\Scripts\Activate.ps1'"
Write-Host "  Copy-Item '$PSScriptRoot\app.py' '$EnvRoot\app.py' -Force"
Write-Host "  python '$EnvRoot\app.py'"