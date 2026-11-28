# LoadForge - Sprint 12: sobe o ambiente, roda os testes, treina e aprova o modelo
# e gera as evidências em docs\evidences\sprint-12. Uso (PowerShell, na raiz do repo):
#   powershell -ExecutionPolicy Bypass -File scripts\sprint12\run-sprint12.ps1
# Requisitos: Docker Desktop aberto. Não apaga volumes existentes.
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
$out = Join-Path $root 'docs\evidences\sprint-12'
New-Item -ItemType Directory -Force $out | Out-Null
$status = [ordered]@{ inicio = (Get-Date).ToString('s') }
Start-Transcript -Path (Join-Path $out 'execucao-windows.log') -Force | Out-Null

function Save-Status { $status | ConvertTo-Json | Out-File -Encoding utf8 (Join-Path $out 'status.json') }
function New-Secret([int]$n) { -join ((1..$n) | ForEach-Object { [char[]]'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789' | Get-Random }) }

Write-Host '== 1. Docker'
docker version --format '{{.Server.Version}}'
if ($LASTEXITCODE -ne 0) { $status.erro = 'Docker Desktop nao esta rodando'; Save-Status; Stop-Transcript; exit 1 }

if (-not (Test-Path .env)) {
  if (docker volume ls -q | Select-String -SimpleMatch -Pattern 'loadforge_pgdata') {
    $status.erro = 'Volume loadforge_pgdata ja existe sem .env nesta pasta; nada foi alterado'; Save-Status; Stop-Transcript; exit 1
  }
  (Get-Content .env.example) `
    -replace '^POSTGRES_PASSWORD=$', ('POSTGRES_PASSWORD=' + (New-Secret 32)) `
    -replace '^LOADFORGE_TOKEN_SECRET=$', ('LOADFORGE_TOKEN_SECRET=' + (New-Secret 48)) `
    -replace '^POSTGRES_PORT=5432$', 'POSTGRES_PORT=55432' | Set-Content -Encoding ascii .env
  Write-Host '.env criado com segredos aleatorios (porta do banco 55432)'
}
$envMap = @{}; Get-Content .env | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { $k, $v = $_ -split '=', 2; $envMap[$k] = $v }

Write-Host '== 2. docker compose up --build'
docker compose up --build -d
$status.compose_up = $LASTEXITCODE
for ($i = 0; $i -lt 90; $i++) {
  $health = docker inspect -f '{{.State.Health.Status}}' loadforge-api 2>$null
  if ($health -eq 'healthy') { break }; Start-Sleep 2
}
$status.api_health = $health
docker compose ps | Out-File -Encoding utf8 (Join-Path $out 'servicos.txt')
docker compose exec -T api python -m app.cli check-db | Out-File -Encoding utf8 (Join-Path $out 'check-db.json')
$status.check_db = $LASTEXITCODE
$net = docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}}{{end}}' loadforge-api

Write-Host '== 3. Conta QA local'
$credFile = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'loadforge-credenciais-locais.txt'
if (Test-Path $credFile) { $email, $password = Get-Content $credFile | Select-Object -First 2 }
else {
  $email = 'qa.grupo21@loadforge.dev'; $password = New-Secret 20
  $body = @{ full_name = 'QA Grupo 21'; email = $email; password = $password } | ConvertTo-Json
  try {
    Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$($envMap['API_PORT'])/auth/register" -ContentType 'application/json' -Body $body | Out-Null
    docker compose exec -T db psql -U $envMap['POSTGRES_USER'] -d $envMap['POSTGRES_DB'] -c "update users set role='QA' where email='$email'"
    Set-Content -Encoding ascii $credFile @($email, $password)
    Write-Host "Conta QA criada: $email (senha em $credFile)"
  } catch {
    $status.erro = "Falha ao criar a conta QA: $($_.Exception.Message)"; Save-Status; Stop-Transcript; exit 1
  }
}
}

Write-Host '== 4. Alvo de laboratorio'
docker rm -f loadforge-target 2>$null | Out-Null
docker run -d --name loadforge-target --network $net -v "${root}\scripts\qa\target.py:/target.py:ro" python:3.11-slim python /target.py
$status.alvo = $LASTEXITCODE

Write-Host '== 5. Testes do backend (PostgreSQL descartavel loadforge_test)'
$u = $envMap['POSTGRES_USER']; $p = $envMap['POSTGRES_PASSWORD']
docker compose exec -T db dropdb -U $u --if-exists loadforge_test
docker compose exec -T db createdb -U $u loadforge_test
$testUrl = "postgresql+psycopg://${u}:${p}@db:5432/loadforge_test"
docker run --rm --network $net -v "${root}:/src" `
  -e DATABASE_URL=$testUrl -e LOADFORGE_TEST_DATABASE_URL=$testUrl `
  -e LOADFORGE_TOKEN_SECRET=segredo-local-de-teste-com-mais-de-32-caracteres `
  -e LOADFORGE_MODEL_DIR=/tmp/models -e UV_PROJECT_ENVIRONMENT=/tmp/venv -e UV_LINK_MODE=copy `
  python:3.12-slim sh -c "pip install -q uv==0.11.20 && cd /src/backend && uv sync --locked --extra dev --no-install-project -q && uv run --no-sync alembic upgrade head && uv run --no-sync pytest -q -p no:cacheprovider --junitxml=/src/docs/evidences/sprint-12/pytest.xml; r=`$?; uv run --no-sync python ../scripts/export_api_reference.py --check; exit `$((r + `$?))" 2>&1 |
  Tee-Object -FilePath (Join-Path $out 'backend-tests.txt')
$status.backend_tests = $LASTEXITCODE

Write-Host '== 6. Testes e build do frontend'
docker run --rm -v "${root}\frontend:/src:ro" node:22 sh -c "cp -r /src /tmp/fe && cd /tmp/fe && rm -rf node_modules dist && npm ci --no-audit --no-fund && npm test && npm run build" 2>&1 |
  Tee-Object -FilePath (Join-Path $out 'frontend-tests.txt')
$status.frontend_tests = $LASTEXITCODE

Write-Host '== 7. Coleta real, treino, aprovacao e comparacao (cerca de 15 minutos)'
docker run --rm --network $net -v "${root}\scripts\sprint12:/w:ro" -v "${out}:/out" `
  -e LF_EMAIL=$email -e LF_PASSWORD=$password python:3.11-slim python /w/driver.py
$status.roteiro_ia = $LASTEXITCODE

$sql = "select e.strategy, count(*) janelas, round(avg(w.cpu_percent),2) cpu_media, max(w.cpu_percent) cpu_max, round(avg(w.memory_mb),1) memoria_media from metric_windows w join test_executions e on e.id = w.execution_id group by 1 order by 1;"
docker compose exec -T db psql -U $u -d $envMap['POSTGRES_DB'] -c $sql | Out-File -Encoding utf8 (Join-Path $out 'cpu-memoria-por-estrategia.txt')

$status.fim = (Get-Date).ToString('s')
Save-Status
Stop-Transcript | Out-Null
Write-Host 'FIM. Evidencias em docs\evidences\sprint-12'
