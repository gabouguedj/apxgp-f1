<#  RETIRE APXGP F1. Remet d'abord dans le jeu ce qui avait été changé (musique, carte, chrono), enlève l'icône, puis RENOMME le dossier. Rien n'est effacé : les tours et les notes restent dedans.  #>
param([string]$Dossier = 'C:\APXGP_F1')
$ErrorActionPreference = 'Continue'; [Console]::OutputEncoding = [Text.Encoding]::UTF8; $V = Join-Path $Dossier '.venv\Scripts\python.exe'; $env:PYTHONIOENCODING = 'utf-8'
if (Get-Process AssettoCorsaEVO -ErrorAction SilentlyContinue) { Write-Host 'Ferme le jeu d''abord.'; exit 3 }
if (Test-Path $V) {
  if (Test-Path (Join-Path $Dossier 'lanceur\musique_avant.json')) { & $V (Join-Path $Dossier 'lanceur\couper_musique.py') remettre }
  if (Test-Path (Join-Path $Dossier 'lanceur\hud_place_2712.json')) { & $V (Join-Path $Dossier 'lanceur\placer_hud.py') remettre }
}
$ici = [regex]::Escape($Dossier); Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -match $ici } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep 2
$l = Join-Path ([Environment]::GetFolderPath('Desktop')) 'APXGP F1.lnk'; if (Test-Path $l) { Remove-Item $l }
$n = $Dossier + '_retire_' + (Get-Date -Format 'yyyyMMdd_HHmmss'); Rename-Item $Dossier $n; Write-Host "Retiré. Tes données sont gardées dans $n"
