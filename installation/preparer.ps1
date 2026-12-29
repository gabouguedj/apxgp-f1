<#  PRÉPARE LE PC AVANT APXGP F1 : regarde ce qui manque et, avec -Installer, installe ce qui peut l'être sans la personne. Se relance sans danger.
    (rien)        regarde seulement, ne change rien
    -Installer    installe Python 3.12, le composant Visual C++, WebView2 et Steam ; ouvre les bonnes pages ou les bons installeurs pour le reste
    -Volant       simagic | autre | manette   si la détection se trompe (base éteinte, par exemple)
    Codes : 0 tout est là ; 10 il reste un geste de la personne (écrit après PROCHAIN GESTE) ; 1 une installation a échoué.  #>
param([switch]$Installer, [ValidateSet('', 'simagic', 'autre', 'manette')][string]$Volant = '')
$ErrorActionPreference = 'Stop'; [Console]::OutputEncoding = [Text.Encoding]::UTF8; [Net.ServicePointManager]::SecurityProtocol = 'Tls12'; $ProgressPreference = 'SilentlyContinue'
$Gestes = New-Object Collections.ArrayList; $Casse = 0; $Manque = 0; $Boite = Join-Path $env:USERPROFILE 'Downloads'
function Ligne($etat, $quoi, $detail = '') { $c = @{ 'OK' = 'Green'; 'FAIT' = 'Green'; 'MANQUE' = 'Yellow'; 'A FAIRE' = 'Yellow'; 'CASSE' = 'Red' }[$etat]; if (-not $c) { $c = 'Gray' }; $t = '{0,-8} {1}' -f $etat, $quoi; if ($detail) { $t += " : $detail" }; Write-Host $t -ForegroundColor $c }
function Geste($quoi, $t) { Ligne 'A FAIRE' $quoi $t; [void]$Gestes.Add($t) }
function Signe($f, $qui) { $s = Get-AuthenticodeSignature $f; return ($s.Status -eq 'Valid' -and $s.SignerCertificate.Subject -match $qui) }
function Poser($nom, $id, $url, $fichier, $qui, $options, $present, $plus = @()) {
  # winget d'abord ; sinon l'installeur officiel, lancé seulement si sa signature est la bonne
  if (& $present) { Ligne 'OK' $nom; return $true }
  if (-not $Installer) { Ligne 'MANQUE' $nom 'relance avec -Installer'; $script:Manque = 1; return $false }
  Write-Host "         installation de $nom... (si Windows demande l'autorisation, la personne répond Oui)"
  if (Get-Command winget -ErrorAction SilentlyContinue) { $ErrorActionPreference = 'Continue'; & winget install --id $id -e --source winget --silent --accept-package-agreements --accept-source-agreements @plus 2>&1 | Out-Null; $ErrorActionPreference = 'Stop' }
  if (-not (& $present)) {
    try {
      $f = Join-Path $Boite $fichier; Invoke-WebRequest -UseBasicParsing $url -OutFile $f
      if (-not (Signe $f $qui)) { throw "signature inattendue sur $f : ne l'ouvre pas" }
      Start-Process $f -ArgumentList $options -Wait
    } catch { Ligne 'CASSE' $nom $_.Exception.Message; $script:Casse = 1; return $false }
  }
  if (& $present) { Ligne 'FAIT' $nom; return $true }
  Ligne 'CASSE' $nom "pas installé. À la main : $url"; $script:Casse = 1; return $false
}
function DossierSteam { $p = (Get-ItemProperty HKCU:\Software\Valve\Steam -ErrorAction SilentlyContinue).SteamPath; if ($p -and (Test-Path (Join-Path $p 'steam.exe'))) { return $p.Replace('/', '\') } }
function Jeu {
  $s = DossierSteam; if (-not $s) { return }
  $b = @($s); $v = Join-Path $s 'steamapps\libraryfolders.vdf'
  if (Test-Path $v) { $b += [regex]::Matches([IO.File]::ReadAllText($v), '"path"\s+"([^"]+)"') | ForEach-Object { $_.Groups[1].Value.Replace('\\', '\') } }
  foreach ($x in $b) {
    $m = Join-Path $x 'steamapps\appmanifest_3058630.acf'
    if (Test-Path $m) { $t = [IO.File]::ReadAllText($m); $d = Join-Path $x ('steamapps\common\' + [regex]::Match($t, '"installdir"\s+"([^"]+)"').Groups[1].Value); return @{ dossier = $d; complet = ([regex]::Match($t, '"StateFlags"\s+"(\d+)"').Groups[1].Value -eq '4') -and (Test-Path (Join-Path $d 'AssettoCorsaEVO.exe')) } }
  }
}
function Logiciel($nom) { Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*, HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*, HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\* -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match $nom } | Select-Object -First 1 }

Write-Host '== Préparation du PC pour APXGP F1 =='
if (Get-Process AssettoCorsaEVO -ErrorAction SilentlyContinue) { Write-Host 'Le jeu est ouvert : ferme Assetto Corsa EVO, puis relance.' -ForegroundColor Red; exit 1 }
# 1. Windows
$b = [Environment]::OSVersion.Version.Build; $libre = [math]::Round((Get-PSDrive C).Free / 1GB)
if ([Environment]::Is64BitOperatingSystem -and $b -ge 17763) { Ligne 'OK' 'Windows' "64 bits, build $b" } else { Ligne 'CASSE' 'Windows' "build $b : il faut Windows 10 (1809) ou 11, en 64 bits"; $Casse = 1 }
if ($libre -ge 5) { Ligne 'OK' 'place sur C:' "$libre Go libres" } else { Geste 'place sur C:' "libérer de la place sur C: ($libre Go libres, il en faut 5)" }
# 2. Python
$null = Poser 'Python 3.12' 'Python.Python.3.12' 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' 'python-3.12.10-amd64.exe' 'Python Software Foundation' '/quiet InstallAllUsers=0 Include_launcher=1 InstallLauncherAllUsers=0' {
  foreach ($r in 'HKCU:\Software\Python\PythonCore\3.12\InstallPath', 'HKLM:\Software\Python\PythonCore\3.12\InstallPath') { $e = (Get-ItemProperty $r -ErrorAction SilentlyContinue).ExecutablePath; if ($e -and (Test-Path $e)) { return $true } }; return $false } @('--scope', 'user')
# 3. Composants Microsoft
$null = Poser 'composant Visual C++' 'Microsoft.VCRedist.2015+.x64' 'https://aka.ms/vs/17/release/vc_redist.x64.exe' 'vc_redist.x64.exe' 'Microsoft Corporation' '/install /quiet /norestart' { (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64' -ErrorAction SilentlyContinue).Installed -eq 1 }
$null = Poser 'Edge WebView2' 'Microsoft.EdgeWebView2Runtime' 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' 'MicrosoftEdgeWebview2Setup.exe' 'Microsoft Corporation' '/silent /install' {
  $g = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'; foreach ($k in "HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$g", "HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\$g", "HKCU:\Software\Microsoft\EdgeUpdate\Clients\$g") { $x = (Get-ItemProperty $k -ErrorAction SilentlyContinue).pv; if ($x -and $x -ne '0.0.0.0') { return $true } }; return $false }
# 4. Le volant et son logiciel (avant le jeu : SimPro veut Steam fermé)
$ids = @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match '^USB\\VID_' -and $_.InstanceId -notmatch '&MI_' } | ForEach-Object { $_.InstanceId })
# un appareil à la fois : demandés tous ensemble, Windows mélange les noms
$usb = @($ids | ForEach-Object { [pscustomobject]@{ id = $_; nom = "$((Get-PnpDeviceProperty -InstanceId $_ -KeyName 'DEVPKEY_Device_BusReportedDeviceDesc' -ErrorAction SilentlyContinue).Data)" } })
$marque = $Volant; $vu = ''
if (-not $marque) {
  $x = $usb | Where-Object { $_.nom -match 'simagic|^P(500|700|1000|2000)\b|alpha' -or $_.id -match 'VID_3670' } | Select-Object -First 1
  if ($x) { $marque = 'simagic'; $vu = $x.nom } else {
    foreach ($m in @('VID_346E', 'Moza : logiciel Pit House'), @('VID_0EB7', 'Fanatec : Fanatec App'), @('VID_046D&PID_C2(4F|6[0268]|67|6E|72|99|9B)', 'Logitech : G HUB'), @('VID_044F', 'Thrustmaster : pilote du site Thrustmaster')) { if ($usb | Where-Object { $_.id -match $m[0] }) { $marque = 'autre'; $vu = $m[1]; break } }
    if (-not $marque -and ($usb | Where-Object { $_.id -match 'VID_045E&PID_(02|0B)|VID_054C' })) { $marque = 'manette' } }
}
if ($marque -eq 'simagic') {
  $s = Logiciel 'simpro'
  if ($s) { Ligne 'OK' 'SimPro Manager' $s.DisplayName } else {
    $f = Get-ChildItem $Boite -Filter 'SimPro-V3*Setup*.exe' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $f) { if ($Installer) { Start-Process 'https://simagic.com/pages/download-center' }; Geste 'SimPro Manager' 'sur simagic.com, page Download Center : cliquer sur Download à côté de « SimPro Manager V3 » (environ 500 Mo), attendre la fin, ne pas ouvrir le fichier' }
    elseif (-not (Signe $f.FullName 'Simagic')) { Ligne 'CASSE' 'SimPro Manager' "$($f.Name) n'est pas signé par Simagic, ou le téléchargement est incomplet : ne l'ouvre pas, retélécharge-le"; $Casse = 1 }
    elseif (Get-Process steam -ErrorAction SilentlyContinue) { Geste 'SimPro Manager' 'fermer Steam complètement (menu Steam, Quitter) : SimPro le demande pour s''installer' }
    else { if ($Installer) { Start-Process $f.FullName }; Geste 'SimPro Manager' 'suivre la fenêtre d''installation de SimPro, répondre Oui à Windows, puis allumer la base et ouvrir SimPro une fois' }
  }
} elseif ($marque -eq 'autre') { Ligne 'OK' 'volant' "$vu (à vérifier avec la personne : est-il installé ?)" }
elseif ($marque -eq 'manette') { Ligne 'OK' 'manette' 'aucun logiciel à installer' }
else { Ligne '?' 'volant' 'rien reconnu : base éteinte, ou autre marque. Demande la marque, puis relance avec -Volant simagic, autre ou manette' }
# 5. Steam et le jeu
$steam = Poser 'Steam' 'Valve.Steam' 'https://cdn.akamai.steamstatic.com/client/installer/SteamSetup.exe' 'SteamSetup.exe' 'Valve' '/S' { [bool](DossierSteam) -or (Test-Path "${env:ProgramFiles(x86)}\Steam\steam.exe") }
$jeu = Jeu; $ace = Join-Path $env:USERPROFILE 'Saved Games\ACE'
if (-not $steam) { }
elseif (-not $jeu) { if ($Installer) { Start-Process 'steam://install/3058630' }; Geste 'Assetto Corsa EVO' 'se connecter à Steam soi-même, puis installer Assetto Corsa EVO (jeu payant, à acheter si besoin)' }
elseif (-not $jeu.complet) { Geste 'Assetto Corsa EVO' 'laisser Steam finir de télécharger ou de mettre à jour le jeu' }
else {
  Ligne 'OK' 'Assetto Corsa EVO' $jeu.dossier
  if (Test-Path (Join-Path $ace 'account.printabledriveraccount')) { Ligne 'OK' 'jeu déjà ouvert une fois' } else { Geste 'premier lancement du jeu' 'ouvrir Assetto Corsa EVO par Steam jusqu''au menu, régler le volant, rouler un tour avec la Ferrari SF-25, puis quitter le jeu' }
  # 6. EvoForge (après le jeu : il s'installe dedans)
  $evo = Join-Path $env:LOCALAPPDATA 'EvoForge\EvoForge.exe'
  if (Test-Path (Join-Path $jeu.dossier 'version.dll')) { Ligne 'OK' 'EvoForge' 'module en place dans le jeu' }
  elseif (Test-Path $evo) { if ($Installer) { Start-Process $evo }; Geste 'EvoForge' 'dans EvoForge, attendre qu''il ait fini de préparer ses données (se connecter soi-même s''il le demande), puis le fermer' }
  else {
    if ($Installer) { try { $f = Join-Path $Boite 'EvoForge-Setup.exe'; if (-not (Test-Path $f)) { Invoke-WebRequest -UseBasicParsing 'https://evoforge.fr/download/EvoForge-Setup.exe' -OutFile $f }; Write-Host "         téléchargé depuis evoforge.fr, SHA-256 $((Get-FileHash $f).Hash)"; Start-Process explorer.exe "/select,`"$f`"" } catch { Ligne 'CASSE' 'EvoForge' $_.Exception.Message; $Casse = 1 } }
    Geste 'EvoForge' 'double-cliquer sur EvoForge-Setup.exe (dossier Téléchargements), suivre la fenêtre, puis ouvrir EvoForge une fois. Ce fichier n''est pas signé : Windows peut avertir, c''est à la personne de décider'
  }
}
Write-Host ''
if ($Casse) { Write-Host 'Une installation a échoué : lis les lignes CASSE.' -ForegroundColor Red; exit 1 }
if ($Manque) { Write-Host 'Il manque des choses que je peux installer : relance avec -Installer.' -ForegroundColor Yellow; exit 10 }
if ($Gestes.Count) { Write-Host "PROCHAIN GESTE : $($Gestes[0])" -ForegroundColor Cyan; exit 10 }
Write-Host 'LE PC EST PRÊT. Suite : installation\installer.ps1' -ForegroundColor Green; exit 0
