# Instala e configura o FitRecipe no Windows / Installs and sets up FitRecipe on Windows
#   powershell -ExecutionPolicy Bypass -File setup.ps1            busca e filtros, sem IA / search and filters, no AI
#   ... setup.ps1 -Ollama    com IA local e gratuita / with free local AI (alguns GB / several GB)
#   ... setup.ps1 -Cloud     com IA na nuvem, chave no .env / with cloud AI, key in .env
#   -Dev    também testes e documentação / also tests and docs
#   -Start  abre o site no fim / starts the site at the end
param([switch]$Ollama, [switch]$Cloud, [switch]$Dev, [switch]$Start)
Set-Location $PSScriptRoot
$EN = (Get-Culture).Name -like 'en*'
function Say($pt, $en) { Write-Host "==> $(if ($EN) { $en } else { $pt })" -ForegroundColor Green }
function Stop-Setup($pt, $en) { Write-Host "==> $(if ($EN) { $en } else { $pt })" -ForegroundColor Red; exit 1 }
function Update-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User') }
function Find-Python {
  foreach ($c in @('py', '-3'), @('python'), @('python3')) {
    if (-not (Get-Command $c[0] -ErrorAction SilentlyContinue)) { continue }
    $exe = & $c[0] @($c | Select-Object -Skip 1) -c 'import sys; print(sys.executable if sys.version_info >= (3, 11) else 1)' 2>$null
    if ($LASTEXITCODE -eq 0 -and $exe -and $exe -ne '1') { return $exe }
  }
}

$py = Find-Python
if (-not $py -and (Get-Command winget -ErrorAction SilentlyContinue)) {
  Say 'Instalando o Python' 'Installing Python'
  winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements | Out-Host
  Update-Path
  $py = Find-Python
}
if (-not $py) { Stop-Setup 'Instale o Python 3.11 ou mais novo: https://www.python.org/downloads' 'Install Python 3.11 or newer: https://www.python.org/downloads' }

Say "Criando o ambiente com $py" "Creating the environment with $py"
$bin = if ($env:OS -eq 'Windows_NT') { '.venv/Scripts' } else { '.venv/bin' }
if (-not (Test-Path "$bin/python*")) { & $py -m venv .venv }
if ($LASTEXITCODE) { Stop-Setup 'Não consegui criar o ambiente.' 'Could not create the environment.' }

Say 'Instalando as dependências' 'Installing dependencies'
& "$bin/python" -m pip install --quiet --upgrade pip
& "$bin/python" -m pip install --quiet -r requirements.txt
if ($LASTEXITCODE) { Stop-Setup 'A instalação falhou. Veja o erro acima.' 'The installation failed. See the error above.' }
& "$bin/python" -m pip install --quiet -e $(if ($Dev) { '.[dev,docs]' } else { '.' })
if ($LASTEXITCODE) { Stop-Setup 'A instalação falhou. Veja o erro acima.' 'The installation failed. See the error above.' }

$aiProfile = if ($Ollama) { 'ollama' } elseif ($Cloud) { 'cloud' } else { '' }
if ($Ollama) {
  if (-not (Get-Command ollama -ErrorAction SilentlyContinue) -and (Get-Command winget -ErrorAction SilentlyContinue)) {
    winget install --id Ollama.Ollama -e --accept-source-agreements --accept-package-agreements | Out-Host
    Update-Path
  }
  if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { Stop-Setup 'Instale o Ollama e rode de novo: https://ollama.com/download' 'Install Ollama and run this again: https://ollama.com/download' }
  Say 'Baixando os modelos, são alguns GB' 'Downloading the models, several GB'
  foreach ($m in 'qwen3.5:2b', 'qwen3.5:4b', 'llama3.2:3b') {
    ollama pull $m
    if ($LASTEXITCODE) { Stop-Setup 'O download falhou. Abra o Ollama e tente de novo.' 'The download failed. Start Ollama and try again.' }
  }
}

if (-not (Test-Path .env)) { Copy-Item .env.example .env; if (-not $aiProfile) { $aiProfile = 'offline' } }
if ($aiProfile) {
  $file = (Resolve-Path .env).Path
  $text = [IO.File]::ReadAllText($file)
  if ($text -notmatch '(?m)^FIT_PROFILE=') { $text += "`nFIT_PROFILE=`n" }
  [IO.File]::WriteAllText($file, ($text -replace '(?m)^FIT_PROFILE=[^\r\n]*', "FIT_PROFILE=$aiProfile"))
}

Say 'Abrindo o acervo de receitas' 'Opening the recipe collection'
& "$bin/python" -c 'from fitrecipe.config import DB; from fitrecipe.index import unpack; unpack(DB)'
& "$bin/fitrecipe" ask 'frango com arroz' --profile offline | Out-Null
if ($LASTEXITCODE) { Stop-Setup 'A busca de teste falhou. Veja o erro acima.' 'The test search failed. See the error above.' }

Say 'Pronto.' 'Done.'
if ($Cloud) { Say 'Coloque sua ANTHROPIC_API_KEY no arquivo .env antes de abrir o site.' 'Put your ANTHROPIC_API_KEY in the .env file before starting the site.' }
Say "Para abrir o site: $bin/fitrecipe serve   (http://127.0.0.1:8000)" "To start the site: $bin/fitrecipe serve   (http://127.0.0.1:8000)"
if ($Start) { & "$bin/fitrecipe" serve }
