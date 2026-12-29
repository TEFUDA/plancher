# Lance une collecte. La cle est dechiffree seulement en memoire, pour ce programme.
$base = Join-Path $env:LOCALAPPDATA 'Plancher'; $depot = Join-Path $base 'depot'; $journal = Join-Path $base 'journal.txt'
$env:PYTHONUTF8 = '1'; $env:GIT_TERMINAL_PROMPT = '0'; $env:GCM_INTERACTIVE = 'never'; $env:PLANCHER_PRIVE = Join-Path $base 'prive'
$python = (Get-Content (Join-Path $base 'python.txt') -Raw).Trim()
$s = Get-Content (Join-Path $base 'cle.txt') -Raw | ForEach-Object { ConvertTo-SecureString $_.Trim() }
$env:API_SPORTS_KEY = (New-Object System.Net.NetworkCredential('', $s)).Password
try {
    & git -C $depot fetch -q origin main 2>$null
    & git -C $depot reset -q --hard origin/main 2>$null
    [Console]::OutputEncoding = [Text.Encoding]::UTF8
    & $python (Join-Path $depot 'collecteur.py') 2>&1 | ForEach-Object { "$_" } | Out-File $journal -Append -Encoding utf8
} finally { Remove-Item Env:API_SPORTS_KEY -ErrorAction SilentlyContinue }
