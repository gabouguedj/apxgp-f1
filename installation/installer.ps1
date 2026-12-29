<#  INSTALLE APXGP F1. Se relance autant de fois qu'on veut : ce qui est déjà fait est gardé, les tours et les notes du joueur ne sont jamais touchés.
    -Dossier C:\APXGP_F1   où installer (pas d'espace, pas d'accent dans le chemin)
    -SansRaccourci         ne crée pas l'icône du bureau
    -SansVoix              ne télécharge pas la voix (Marco parlera avec la voix de Windows)
    Codes : 0 tout est prêt ; 10 installé, mais il manque quelque chose à faire par le joueur (liste affichée) ; autre : échec, le message dit quoi.  #>
param([string]$Dossier = 'C:\APXGP_F1', [switch]$SansRaccourci, [switch]$SansVoix)
$ErrorActionPreference = 'Stop'; [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONUTF8 = '1'
$Source = Split-Path -Parent $PSScriptRoot
function Dire($t, $c = 'Cyan') { Write-Host $t -ForegroundColor $c }
function Echec($code, $t) { Write-Host "ECHEC : $t" -ForegroundColor Red; exit $code }
function Lancer($exe, $a) { $ErrorActionPreference = 'Continue'; & $exe @a 2>&1 | ForEach-Object { "$_" } | Out-Host; $r = $LASTEXITCODE; $ErrorActionPreference = 'Stop'; return $r }
Dire "== APXGP F1 : installation dans $Dossier =="
if ($Dossier -match "[^\x21-\x7E]") { Echec 2 "le chemin d'installation ne doit contenir ni espace ni accent : $Dossier" }
if (Get-Process AssettoCorsaEVO -ErrorAction SilentlyContinue) { Echec 3 "le jeu est ouvert. Ferme Assetto Corsa EVO, puis relance." }
$ici = [regex]::Escape($Dossier)
if (Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -match $ici }) { Echec 3 "APXGP est ouvert (ou finit de ranger une séance). Ferme-le, attends trois minutes, puis relance." }

Dire '1/7  Python 3.12 (64 bits)'
$Python = $null; $test = 'import sys,struct;print(sys.executable if sys.version_info[:2]==(3,12) and struct.calcsize(''P'')==8 else '''')'
$cands = @(); if (Get-Command py -ErrorAction SilentlyContinue) { $cands += , @('py', '-3.12') }; $cands += , @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"); $cands += , @("$env:ProgramFiles\Python312\python.exe"); $cands += , @('C:\Python312\python.exe'); $cands += , @('python')
foreach ($c in $cands) {
  if (-not (Get-Command $c[0] -ErrorAction SilentlyContinue)) { continue }
  $ErrorActionPreference = 'Continue'; $a = @($c | Select-Object -Skip 1) + @('-c', $test); $r = (& $c[0] @a 2>$null | Select-Object -Last 1); $ErrorActionPreference = 'Stop'
  if ($r -and (Test-Path $r)) { $Python = $r; break }
}
if (-not $Python) { Echec 4 "Python 3.12 (64 bits) introuvable. À installer : winget install --id Python.Python.3.12 -e   (ou python.org), puis relance. Une autre version de Python ne convient pas." }
Dire "     $Python" 'Green'

Dire '2/7  Copie du programme'
$memes = ((Resolve-Path $Source).Path.TrimEnd('\') -ieq $Dossier.TrimEnd('\'))
if (-not $memes) {
  New-Item -ItemType Directory -Force $Dossier | Out-Null
  $null = robocopy $Source $Dossier /E /NFL /NDL /NJH /NJS /NP /R:2 /W:1 /XD "$Source\.git" "$Source\depart" "$Source\.venv" "$Source\sauvegarde" "$Source\seances" "$Source\joueurs" "$Source\voix" "$Source\_retires"
  if ($LASTEXITCODE -ge 8) { Echec 5 "la copie a échoué (robocopy $LASTEXITCODE)" }
}
foreach ($d in 'sauvegarde','seances','voix','joueurs','_retires','analyseur\brut','analyseur\base','analyseur\pages','volet\courbes_perso','volet\traces_memoire','lanceur\seances','lanceur\fiches_course','coach\enregistrements_ia','setups') { New-Item -ItemType Directory -Force (Join-Path $Dossier $d) | Out-Null }
$n = 0
Get-ChildItem (Join-Path $Source 'depart') -Recurse -File | ForEach-Object {
  $cible = Join-Path $Dossier $_.FullName.Substring((Join-Path $Source 'depart').Length + 1)
  if (-not (Test-Path $cible)) { New-Item -ItemType Directory -Force (Split-Path $cible) | Out-Null; Copy-Item $_.FullName $cible; $n++ }
}
Dire "     programme copié ; $n fichiers de départ posés (ceux du joueur sont gardés)" 'Green'

Dire '3/7  Bibliothèques Python (dans le dossier, rien ailleurs ; quelques minutes la première fois)'
$V = Join-Path $Dossier '.venv\Scripts\python.exe'
if (-not (Test-Path $V)) { if ((Lancer $Python @('-m', 'venv', (Join-Path $Dossier '.venv'))) -ne 0) { Echec 6 "l'environnement Python n'a pas pu être créé" } }
if ((Lancer $V @('-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '-q', '-r', (Join-Path $Dossier 'requirements.txt'))) -ne 0) { Echec 6 "l'installation des bibliothèques a échoué : lis les lignes au-dessus (réseau coupé ? antivirus ?), puis relance." }
Dire '     bibliothèques installées' 'Green'

Dire '4/7  Edge WebView2 (affiche les pages)'
$g = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'; $pv = $null
foreach ($k in "HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$g", "HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\$g", "HKCU:\Software\Microsoft\EdgeUpdate\Clients\$g") { $x = (Get-ItemProperty -Path $k -Name pv -ErrorAction SilentlyContinue).pv; if ($x -and $x -ne '0.0.0.0') { $pv = $x } }
if ($pv) { Dire "     version $pv" 'Green' } else { Dire '     ABSENT : winget install --id Microsoft.EdgeWebView2Runtime -e' 'Yellow' }

Dire '5/7  Voix de Marco'
if ($SansVoix) { Dire '     sautée à ta demande' 'Yellow' } elseif ((Lancer $V @((Join-Path $Dossier 'installation\voix.py'))) -ne 0) { Dire '     pas téléchargée : Marco prendra la voix de Windows. Relance plus tard pour réessayer.' 'Yellow' }

Dire '6/7  Plans du jeu (lus dans ton exemplaire, sans rien y changer)'
if ((Lancer $V @((Join-Path $Dossier 'installation\extraire_descripteurs.py'))) -ne 0) { Dire '     à refaire quand le jeu sera installé et lancé une fois' 'Yellow' }

Dire '7/7  Icône du bureau, puis vérification'
if (-not $SansRaccourci) {
  $s = New-Object -ComObject WScript.Shell; $l = $s.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'APXGP F1.lnk'))
  $l.TargetPath = Join-Path $Dossier '.venv\Scripts\pythonw.exe'; $l.Arguments = '"' + (Join-Path $Dossier 'apxgp\app\main.py') + '"'; $l.WorkingDirectory = Join-Path $Dossier 'apxgp'; $l.IconLocation = (Join-Path $Dossier 'apxgp\app\ui\apxgp.ico') + ',0'; $l.Description = 'APXGP F1'; $l.Save()
}
$r = Lancer $V @((Join-Path $Dossier 'installation\verifier.py'))
exit $r
