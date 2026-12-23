<#
.SYNOPSIS
    PREVIEW AO VIVO da view (regra do usuário, 30/11/2026): toda alteração de
    HTML/CSS/JS em web/ é testada e validada aqui antes do commit.

.DESCRIPTION
    Sobe o Vite (5173, recarga ao vivo), atualiza o i18n do stub de dados
    (web/dev-local/_stub.js, só nesta máquina) e abre uma janela Vivaldi --app
    com CDP 9222 em 1200x800, o tamanho da janela do app. Com -Aba abre o
    editor da conta e tira a foto para conferência. Roteiro: docs/TESTING.md.

.EXAMPLE
    .\preview-web.ps1                       # sobe tudo (idempotente)
    .\preview-web.ps1 -Aba APP -Foto x.png  # editor da 3a conta, aba APP, foto
    .\preview-web.ps1 -Recarregar           # recarrega (depois de mudar i18n)
#>
param(
    [string]$Aba = "",
    [int]$Conta = 2,
    [string]$Foto = "",
    [switch]$Recarregar
)
$ErrorActionPreference = "Stop"
$Raiz = $PSScriptRoot
$Cdp = Join-Path $Raiz "web\preview\cdp.mjs"
$Vivaldi = "$env:LOCALAPPDATA\Vivaldi\Application\vivaldi.exe"
$Url = "http://localhost:5173/dev-local/v3.html"

function Test-Porta([int]$p) {
    [bool](Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue)
}

Set-Location $Raiz
py -3 -I web\preview\stub_i18n.py . | Out-Null

if (-not (Test-Porta 5173)) {
    Start-Process -FilePath "cmd.exe" -ArgumentList "/c npx vite --port 5173 --strictPort" -WindowStyle Hidden
    for ($i = 0; $i -lt 30 -and -not (Test-Porta 5173); $i++) { Start-Sleep -Milliseconds 300 }
}
if (-not (Test-Porta 9222)) {
    Start-Process $Vivaldi -ArgumentList "--app=$Url", "--user-data-dir=C:\temp\chrome-preview-vue-blazesbot",
        "--remote-debugging-port=9222", "--window-size=1216,839", "--no-first-run"
    for ($i = 0; $i -lt 30 -and -not (Test-Porta 9222); $i++) { Start-Sleep -Milliseconds 300 }
    Start-Sleep -Milliseconds 1500
    node $Cdp fit
}
if ($Recarregar) {
    node $Cdp eval "location.reload()" | Out-Null
    Start-Sleep -Milliseconds 2500
}
if ($Aba) {
    $js = @"
(async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms));
if(!document.querySelector('.folha-corpo')){[...document.querySelectorAll('button')].filter(b=>b.textContent.trim()==='Editar')[$Conta].click(); await w(900);}
const t=[...document.querySelectorAll('button')].find(b=>b.textContent.trim().startsWith('$Aba')); t&&t.click(); await w(600);
const c=document.querySelector('.folha-corpo'); return c? {rolagem:c.scrollHeight-c.clientHeight}:null})()
"@
    node $Cdp eval $js
}
if ($Foto) { node $Cdp shot $Foto }
