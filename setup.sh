#!/usr/bin/env bash
# Instala e configura o FitRecipe no Linux e no macOS / Installs and sets up FitRecipe on Linux and macOS
#   bash setup.sh             busca e filtros, sem IA / search and filters, no AI
#   bash setup.sh --ollama    com IA local e gratuita / with free local AI (alguns GB / several GB)
#   bash setup.sh --cloud     com IA na nuvem, chave no .env / with cloud AI, key in .env
#   --dev    também testes e documentação / also tests and docs
#   --start  abre o site no fim / starts the site at the end
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

case "${LC_ALL:-${LANG:-}}" in en*) EN=1 ;; *) EN= ;; esac
say() { if [ -n "$EN" ]; then echo "==> $2"; else echo "==> $1"; fi; }
stop() { say "$1" "$2" >&2; exit 1; }

PROFILE= DEV= START=
for a in "$@"; do
  case "$a" in
    --ollama) PROFILE=ollama ;;
    --cloud) PROFILE=cloud ;;
    --dev) DEV=1 ;;
    --start) START=1 ;;
    -h|--help) sed -n '2,7s/^# \{0,1\}//p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) stop "Opção desconhecida: $a. Veja: bash setup.sh --help" "Unknown option: $a. See: bash setup.sh --help" ;;
  esac
done

PY=
for c in python3 python3.14 python3.13 python3.12 python3.11 python; do
  if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then PY=$c; break; fi
done
[ -n "$PY" ] || stop "Instale o Python 3.11 ou mais novo: https://www.python.org/downloads" "Install Python 3.11 or newer: https://www.python.org/downloads"

say "Criando o ambiente com $("$PY" --version)" "Creating the environment with $("$PY" --version)"
[ -x .venv/bin/python ] || "$PY" -m venv .venv || stop "Falta o módulo venv. No Ubuntu: sudo apt install python3-venv" "The venv module is missing. On Ubuntu: sudo apt install python3-venv"

say "Instalando as dependências" "Installing dependencies"
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r requirements.txt
.venv/bin/python -m pip install --quiet -e ".${DEV:+[dev,docs]}"

if [ "$PROFILE" = ollama ]; then
  if ! command -v ollama >/dev/null && command -v brew >/dev/null; then brew install ollama && brew services start ollama && sleep 5; fi
  command -v ollama >/dev/null || stop "Instale o Ollama e rode de novo: https://ollama.com/download" "Install Ollama and run this again: https://ollama.com/download"
  ollama list >/dev/null 2>&1 || stop "Abra o Ollama (ou rode: ollama serve) e tente de novo." "Start Ollama (or run: ollama serve) and try again."
  say "Baixando os modelos, são alguns GB" "Downloading the models, several GB"
  for m in qwen3.5:2b qwen3.5:4b llama3.2:3b; do ollama pull "$m"; done
fi

if [ ! -f .env ]; then cp .env.example .env; chmod 600 .env; PROFILE=${PROFILE:-offline}; fi
if [ -n "$PROFILE" ]; then
  grep -q '^FIT_PROFILE=' .env || printf '\nFIT_PROFILE=\n' >> .env
  sed "s/^FIT_PROFILE=.*/FIT_PROFILE=$PROFILE/" .env > .env.tmp && cat .env.tmp > .env && rm .env.tmp
fi

say "Abrindo o acervo de receitas" "Opening the recipe collection"
.venv/bin/python - <<'PYTHON'
from fitrecipe.config import DB
from fitrecipe.index import unpack
unpack(DB)
PYTHON
.venv/bin/fitrecipe ask "frango com arroz" --profile offline >/dev/null || stop "A busca de teste falhou. Veja o erro acima." "The test search failed. See the error above."

say "Pronto." "Done."
if [ "$PROFILE" = cloud ]; then say "Coloque sua ANTHROPIC_API_KEY no arquivo .env antes de abrir o site." "Put your ANTHROPIC_API_KEY in the .env file before starting the site."; fi
say "Para abrir o site: .venv/bin/fitrecipe serve   (http://127.0.0.1:8000)" "To start the site: .venv/bin/fitrecipe serve   (http://127.0.0.1:8000)"
if [ -n "$START" ]; then exec .venv/bin/fitrecipe serve; fi
