<# :
@echo off
set "PLANCHER_FICHIER=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-Expression (Get-Content -Raw -LiteralPath $env:PLANCHER_FICHIER)"
pause
exit /b
#>
# Installe la collecte Plancher sur ce PC : tout va dans %LOCALAPPDATA%\Plancher, plus une tache planifiee "Plancher collecte".
# Pour desinstaller : supprimer la tache dans le Planificateur de taches, puis ce dossier.
function Arret($m) { Write-Host "`nARRET : $m" -ForegroundColor Red }
function Installer {
    $base = Join-Path $env:LOCALAPPDATA 'Plancher'; $depot = Join-Path $base 'depot'
    New-Item -ItemType Directory -Force $base | Out-Null
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Arret 'Git est absent. Installe-le depuis git-scm.com puis relance ce fichier.'; return }
    $python = $null
    foreach ($c in @(@('py', '-3'), @('python'))) {
        if (-not $python -and (Get-Command $c[0] -ErrorAction SilentlyContinue)) {
            $a = @($c | Select-Object -Skip 1) + @('-c', 'import sys; print(sys.executable if sys.version_info >= (3, 9) else str())')
            $r = & $c[0] @a 2>$null
            if ($LASTEXITCODE -eq 0 -and $r) { $python = "$r".Trim() }
        }
    }
    if (-not $python) { Arret 'Python 3.9 ou plus est absent. Installe-le depuis python.org puis relance ce fichier.'; return }
    Set-Content (Join-Path $base 'python.txt') $python -Encoding UTF8
    Write-Host '1/4 Copie du depot...'
    if (-not (Test-Path (Join-Path $depot '.git'))) { & git clone -q -c core.autocrlf=false https://github.com/TEFUDA/plancher $depot }
    & git -C $depot fetch -q origin main
    if ($LASTEXITCODE -ne 0) { Arret 'Mise a jour du depot impossible. Verifie ta connexion internet puis relance ce fichier.'; return }
    & git -C $depot reset -q --hard origin/main
    if (-not (Test-Path (Join-Path $depot 'collecteur.py'))) { Arret 'Copie du depot impossible.'; return }
    & git -C $depot config user.name collecte
    & git -C $depot config user.email collecte@users.noreply.github.com
    Write-Host '2/4 Verification du droit d''envoi sur GitHub (une fenetre de connexion peut s''ouvrir)...'
    $envoi = $false
    foreach ($essai in 1..3) {      # le moteur peut ecrire au meme moment : on se remet a jour et on recommence
        & git -C $depot push --dry-run -q origin HEAD:main
        if ($LASTEXITCODE -eq 0) { $envoi = $true; break }
        & git -C $depot fetch -q origin main; & git -C $depot reset -q --hard origin/main
    }
    if (-not $envoi) { Arret 'GitHub refuse l''envoi. Connecte-toi avec le compte TEFUDA puis relance ce fichier.'; return }
    Write-Host '3/4 Cle API-Sports du PREMIER compte (elle ne s''affiche pas, et reste chiffree sur ce PC).'
    $s = $null
    foreach ($essai in 1..4) {
        $lu = Read-Host 'Colle la cle (clic droit pour coller) puis Entree' -AsSecureString
        $k = (New-Object System.Net.NetworkCredential('', $lu)).Password -replace '[^0-9A-Za-z]', ''
        if ($k.Length -ne 32) { Write-Host "Cette cle a $($k.Length) caracteres au lieu de 32. Copie celle de dashboard.api-football.com, menu Account puis My Access." -ForegroundColor Yellow; continue }
        try { $r = Invoke-RestMethod 'https://v3.football.api-sports.io/status' -Headers @{ 'x-apisports-key' = $k } -TimeoutSec 30 } catch { Write-Host "API-Sports ne repond pas : $($_.Exception.Message)" -ForegroundColor Yellow; continue }
        $e = "$($r.errors | ConvertTo-Json -Compress)"
        if ($e -match 'token|key') { Write-Host 'API-Sports ne reconnait pas cette cle : verifie que c''est celle du PREMIER compte.' -ForegroundColor Yellow; continue }
        if ($e -match 'suspend') { Write-Host 'Cle reconnue, mais le compte est encore suspendu. La collecte repartira seule quand il sera retabli.' -ForegroundColor Yellow } else { Write-Host 'Cle acceptee.' -ForegroundColor Green }
        $s = ConvertTo-SecureString $k -AsPlainText -Force; break
    }
    Remove-Variable k -ErrorAction SilentlyContinue
    if (-not $s) { Arret 'Aucune cle valable. Relance ce fichier quand tu as la bonne.'; return }
    $s | ConvertFrom-SecureString | Set-Content (Join-Path $base 'cle.txt') -Encoding UTF8
    Write-Host '4/4 Tache automatique toutes les heures quand le PC est allume, puis premier essai...'
    $lancer = Join-Path $depot 'pc\lancer.ps1'
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$lancer`""
    $heures = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(5) -RepetitionInterval (New-TimeSpan -Hours 1)
    $regles = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 1)
    try { Register-ScheduledTask -TaskName 'Plancher collecte' -Action $action -Trigger $heures -Settings $regles -Force -ErrorAction Stop | Out-Null }
    catch { Arret "Tache planifiee refusee : $_"; return }
    & powershell -NoProfile -ExecutionPolicy Bypass -File $lancer
    Write-Host "`nResultat du premier essai :" -ForegroundColor Green
    Get-Content (Join-Path $base 'journal.txt') -Encoding UTF8 -Tail 5
}
Installer
