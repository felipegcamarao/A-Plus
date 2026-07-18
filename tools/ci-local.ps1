# ============================================================================
# Pipeline A+ -- CI LOCAL (v5.4.0 / REL-01.2)
# ----------------------------------------------------------------------------
# Espelha EXATAMENTE a sequencia de .github/workflows/ci.yml enquanto nao ha
# remote GitHub -- CI e a sequencia, nao o hosting. Uma execucao verde deste
# script equivale a um run verde do workflow.
#
# Uso (de qualquer CWD; sem -ExecutionPolicy Bypass -- politica do operador v6.2.0):
#   powershell -File "tools\ci-local.ps1"     (ou, de um shell ja aberto: & .\tools\ci-local.ps1)
#
# Sai com EXIT 0 apenas se TODOS os gates passarem; para no primeiro FAIL.
# Compativel com Windows PowerShell 5.1 (sem &&/||). ASCII-only por design
# (PS 5.1 le .ps1 sem BOM como ANSI; nao-ASCII quebraria o parse).
# ============================================================================
$ErrorActionPreference = "Stop"

# Raiz do workspace = pai da pasta tools/ (validada pelo marker -- ADR-043).
$Root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path (Join-Path $Root ".workspace-marker.json"))) {
    Write-Host "FAIL: .workspace-marker.json ausente em '$Root' -- raiz invalida." -ForegroundColor Red
    exit 1
}
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Write-Host "FAIL: venv do workspace ausente ($Py)." -ForegroundColor Red
    exit 1
}
$Engine = Join-Path $Root "engine"

$Steps = @(
    @{ Nome = "Suite (R-01) -- pytest completo";             Args = @("-m", "pytest", "-c", "pytest.ini", "../tests", "-q") },
    @{ Nome = "Fitness G-a -- canonizacao de ADR";           Args = @("-m", "pytest", "-c", "pytest.ini", "../tests/test_adr_canonization.py", "-q", "--no-cov") },
    @{ Nome = "Fitness zero-poluicao -- 0 orfaos / 0 leaks"; Args = @("-m", "pytest", "-c", "pytest.ini", "../tests/helpers/test_zero_poluicao.py", "-q", "--no-cov") },
    @{ Nome = "Fitness wikilinks -- --scope=new";            Args = @("-m", "helpers._validate_wikilinks", "--scope=new") },
    @{ Nome = "Fitness G-b -- lint bare-ADR na prosa";       Args = @("-m", "helpers._validate_wikilinks", "--lint-bare-adr") },
    @{ Nome = "Fitness paths -- self-contained";             Args = @("-m", "pytest", "-c", "pytest.ini", "../tests/helpers/test_paths.py", "-q", "--no-cov") },
    # Gate de SLO (v6.2.0 / REL-06.5, RS-SLO-007): o alarme MORDE via teste
    # NEGATIVO sobre fixture SINTETICA (violacao -> slo_report exit != 0;
    # dentro do SLO -> exit 0) -- NUNCA enforcing contra o safelog real
    # (o historico anterior a instrumentacao de custo/latencia violaria os SLOs para sempre).
    @{ Nome = "Gate SLO (RS-SLO-007) -- teste negativo: alarme morde";  Args = @("-m", "pytest", "-c", "pytest.ini", "../tests/test_slo_report.py", "-q", "--no-cov") },
    # Cadencia sobre o safelog real: RODA E REPORTA (violacao historica e
    # impressa, exit 0 por design via --report-only; nunca decorativo-mudo).
    @{ Nome = "SLO report -- safelog real (report-only, cadencia)";     Args = @("-m", "helpers.slo_report", "--report-only") },
    # apoio-c3 (auditoria 2026-07-11): a ferramenta de campo do discovery C3
    # tinha suite propria (42 testes, stdlib pura) FORA de todos os gates --
    # regressao no CLI `campo` passaria despercebida na vespera do campo (13/07).
    # Sem -c pytest.ini: usa o rootdir/config do proprio apoio-c3.
    @{ Nome = "apoio-c3 -- suite da ferramenta de campo (discovery C3)"; Args = @("-m", "pytest", "../apoio-c3/tests", "-q", "--no-cov", "-p", "no:cacheprovider") }
)

Push-Location $Engine
try {
    $i = 0
    foreach ($Step in $Steps) {
        $i++
        Write-Host ""
        Write-Host ("[{0}/{1}] {2}" -f $i, $Steps.Count, $Step.Nome) -ForegroundColor Cyan
        & $Py @($Step.Args)
        if ($LASTEXITCODE -ne 0) {
            Write-Host ""
            Write-Host ("CI LOCAL: FAIL no gate [{0}/{1}] '{2}' (exit {3})." -f $i, $Steps.Count, $Step.Nome, $LASTEXITCODE) -ForegroundColor Red
            exit $LASTEXITCODE
        }
    }
    Write-Host ""
    Write-Host ("CI LOCAL: VERDE -- {0}/{0} gates OK." -f $Steps.Count) -ForegroundColor Green
    exit 0
}
finally {
    Pop-Location
}
