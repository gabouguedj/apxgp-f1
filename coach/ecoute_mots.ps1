#
#   AU REPOS, une seule phrase est cherchée : « Marco Marco ». Les 80 commandes ne sont pas chargées dans la recherche : rien d'autre ne peut être compris de travers.
#   APRÈS L'APPEL, une fenêtre s'ouvre : les commandes sont cherchées, sans redire son nom. Elle se ferme après un silence, ou à « merci ».
#   1. jeu fermé au lancement -> on sort AVANT d'ouvrir le micro ;  2. une seule écoute à la fois (verrou nommé) ;
#   3. toutes les 3 à 5 secondes : jeu fermé, ou enregistreur parent arrêté -> le micro est rendu et le programme s'arrête.
# Fichier en UTF-8 AVEC BOM : sans lui, PowerShell 5 lit mal « précédent » et « répète ».
param([double]$SeuilAppel = 0.80, [double]$SeuilDoux = 0.70, [double]$SeuilDeuxFois = 0.50, [string]$Essai = "", [int]$Parent = 0, [string]$Jeu = "AssettoCorsaEVO", [double]$Fenetre = 8, [double]$Suite = 6, [double]$Maxi = 40)      # SeuilAppel : à régler en roulant [C]
#   Un appel est accepté : à 0,80 ; à 0,70 si Marco se tait ; ou deux presque-appels (0,50) en 7 secondes. Des leurres (« Marco il parle », « arrête », « voilà »…) prennent ce qui n'est pas l'appel.
# $Essai = "micro.wav|sortie.wav" : les essais, sans micro, sans jeu.
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch { }
$inv = [System.Globalization.CultureInfo]::InvariantCulture
function Dire([string]$t) { [Console]::Out.WriteLine($t); [Console]::Out.Flush() }
# Le jeu et l'enregistreur sont cherchés UNE fois, puis on regarde seulement s'ils vivent encore : relire la liste de tous les programmes de Windows toutes les 3 secondes coûtait pour rien.
$script:pj = $null; $script:pp = $null
function JeuOuvert {
    if ($script:pj -ne $null) { try { if (-not $script:pj.HasExited) { return $true } } catch { }; $script:pj = $null }
    $script:pj = Get-Process -Name $Jeu -ErrorAction SilentlyContinue | Select-Object -First 1; return ($script:pj -ne $null)
}
# marco_parle.txt : jusqu'à quand Marco parle (secondes depuis 1970), écrit par l'enregistreur.
function MarcoParlait([double]$duree) {
    try { $x = [double]::Parse([System.IO.File]::ReadAllText((Join-Path $PSScriptRoot "marco_parle.txt")).Trim(), $inv) } catch { return $false }
    return ((([DateTime]::UtcNow - (New-Object DateTime(1970, 1, 1, 0, 0, 0, [DateTimeKind]::Utc))).TotalSeconds - $duree - 0.6) -lt $x)
}
function ParentVivant {
    if ($Parent -le 0) { return $true }
    if ($script:pp -eq $null) { $script:pp = Get-Process -Id $Parent -ErrorAction SilentlyContinue; return ($script:pp -ne $null) }
    try { return (-not $script:pp.HasExited) } catch { return [bool](Get-Process -Id $Parent -ErrorAction SilentlyContinue) }
}
if ($Essai -eq "" -and -not (JeuOuvert)) { Dire "FIN|jeu_ferme"; exit 0 }
$cree = $false
$verrou = New-Object System.Threading.Mutex($true, ("Local\AtelierACE_ecoute_mots" + $(if ($Essai) { "_essai" } else { "" })), [ref]$cree)
if (-not $cree) { Dire "FIN|deja_une_ecoute"; exit 0 }
$moteur = $null; $script:oreille = $null; $script:tuyau = $null
function OreillePropre {
    # Le son nettoyé, par un tuyau en mémoire. Rend $true si tout est prêt.
    try {
        $py = Join-Path (Split-Path $PSScriptRoot) ".venv\Scripts\python.exe"; $prog = Join-Path $PSScriptRoot "oreille_propre.py"
        if (-not (Test-Path $py) -or -not (Test-Path $prog)) { return $false }
        Add-Type -TypeDefinition @"
using System; using System.IO;
public class TuyauSon : Stream {
    Stream s; long n; public bool Fini;
    public TuyauSon(Stream x) { s = x; }
    public bool Pret(int ms) { byte[] b = new byte[4]; int k = 0; DateTime f = DateTime.UtcNow.AddMilliseconds(ms); while (k < 4) { IAsyncResult r = s.BeginRead(b, k, 4 - k, null, null); if (!r.AsyncWaitHandle.WaitOne(Math.Max(1, (int)(f - DateTime.UtcNow).TotalMilliseconds))) return false; int q = s.EndRead(r); if (q == 0) return false; k += q; } return b[0] == 80 && b[3] == 84; }
    public override int Read(byte[] b, int o, int c) { int k = 0; while (k < c) { int q; try { q = s.Read(b, o + k, c - k); } catch { q = 0; } if (q == 0) { Fini = true; break; } k += q; } n += k; return k; }
    public override bool CanRead { get { return true; } } public override bool CanSeek { get { return false; } } public override bool CanWrite { get { return false; } }
    public override long Length { get { return -1; } } public override long Position { get { return 0; } set { } }
    public override long Seek(long a, SeekOrigin b) { return 0; } public override void Flush() { } public override void SetLength(long v) { } public override void Write(byte[] b, int o, int c) { }
}
"@
        $i = New-Object System.Diagnostics.ProcessStartInfo; $i.FileName = $py; $i.UseShellExecute = $false; $i.CreateNoWindow = $true; $i.RedirectStandardOutput = $true
        if ($Essai) { $x = $Essai.Split("|"); $i.Arguments = '-B "' + $prog + '" fichier "' + $x[0] + '" "' + $x[1] + '"' } else { $i.Arguments = '-B "' + $prog + '" direct ' + $script:pj.Id }
        $script:oreille = [System.Diagnostics.Process]::Start($i); $script:tuyau = New-Object TuyauSon($script:oreille.StandardOutput.BaseStream)
        if (-not $script:tuyau.Pret(9000)) { throw "pas pret" }
        $f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
        $moteur.SetInputToAudioStream($script:tuyau, $f); return $true
    } catch { FermerOreille; return $false }
}
function FermerOreille { if ($script:oreille -ne $null) { try { if (-not $script:oreille.HasExited) { $script:oreille.Kill() } } catch { }; $script:oreille = $null }; $script:tuyau = $null }
function Leurre($debut, $mots, [int]$fois) {
    $g = New-Object System.Speech.Recognition.GrammarBuilder; $g.Culture = $culture; if ($debut) { $g.Append($debut) }
    $c = New-Object System.Speech.Recognition.Choices; foreach ($m in $mots) { $c.Add($m) }; if ($fois -gt 1) { $g.Append($c, 1, $fois) } else { $g.Append($c) }
    $x = New-Object System.Speech.Recognition.Grammar($g); $x.Name = "leurre"; return $x
}
try {
    Add-Type -AssemblyName System.Speech
    $culture = New-Object System.Globalization.CultureInfo("fr-FR")
    $moteur = New-Object System.Speech.Recognition.SpeechRecognitionEngine($culture)
    $mots = @("prochain virage", "virage suivant", "chrono", "où je perds", "note", "silence", "parle", "merci")
    $liste = Join-Path $PSScriptRoot "mots_marco.txt"      # la liste complete est ecrite par commandes_vocales.py
    if (Test-Path $liste) { $lu = @([System.IO.File]::ReadAllLines($liste, [System.Text.Encoding]::UTF8) | Where-Object { $_.Trim() }); if ($lu.Count -gt 0) { $mots = $lu } }
    $ga = New-Object System.Speech.Recognition.GrammarBuilder; $ga.Culture = $culture; $ga.Append("Marco Marco")
    $appel = New-Object System.Speech.Recognition.Grammar($ga); $appel.Name = "appel"
    $choix = New-Object System.Speech.Recognition.Choices; foreach ($m in $mots) { $choix.Add($m) }
    $gc = New-Object System.Speech.Recognition.GrammarBuilder; $gc.Culture = $culture; $gc.Append($choix)
    $commandes = New-Object System.Speech.Recognition.Grammar($gc); $commandes.Name = "commandes"
    $leurres = @((Leurre $null @("Marco") 1), (Leurre "Marco" @("il parle", "il parle tout le temps", "il dit", "il est", "il a", "il me", "est", "a dit", "a raison", "parle", "tu", "arrête", "tais-toi", "c'est", "qui", "mais", "ça", "me dit", "polo", "attends", "non", "oui", "le", "la", "et", "encore") 1),
        (Leurre $null @("arrête", "attends", "non", "oui", "vas-y", "voilà", "regarde", "mais non", "ma corde", "à la corde", "à l'entrée", "en sortie", "encore", "d'accord", "pourquoi", "comment", "c'est bon", "parce que", "trop tard", "trop tôt", "trop lent", "freine plus tard", "virage suivant", "la dernière fois", "un deux trois", "quatre cinq six", "maman", "papa", "marque encore", "par quoi", "bah alors", "allez allez", "ouais ouais", "marron", "carreau", "barreau", "je te rappelle", "dans dix minutes", "il parle", "tout le temps", "c'est pas possible", "gauche", "droite") 3))
    foreach ($x in $leurres) { $moteur.LoadGrammar($x) }
    function Fenetre([bool]$o) { $appel.Enabled = -not $o; foreach ($x in $leurres) { $x.Enabled = -not $o }; $commandes.Enabled = $o }
    $moteur.LoadGrammar($appel); $moteur.LoadGrammar($commandes); $commandes.Enabled = $false      # chargée mais éteinte : l'ouvrir est immédiat
    $moteur.BabbleTimeout = [TimeSpan]::FromSeconds(4)      # un bruit continu (le moteur de la voiture) ne retient jamais la boucle plus de 4 secondes
    if ($Essai -eq "" -and -not (JeuOuvert)) { Dire "FIN|jeu_ferme"; exit 0 }
    $propre = OreillePropre                                # le micro s'ouvre ICI, pas avant
    if (-not $propre) { if ($Essai) { Dire "FIN|oreille absente"; exit 1 }; $moteur.SetInputToDefaultAudioDevice() }
    Dire "PRET|1"; Dire ("OREILLE|" + $(if ($propre) { "propre" } else { "simple" }))
    $h = [System.Diagnostics.Stopwatch]::StartNew(); $ouvert = $false; $fin = 0.0; $debut = 0.0; $presque = -99.0
    while ($true) {
        if ($Essai -eq "" -and -not (JeuOuvert)) { Dire "FIN|jeu_ferme"; break }
        if ($propre -and $script:tuyau.Fini) {             # le nettoyage s'est arrêté : l'écoute simple prend la suite
            FermerOreille; $propre = $false; if ($Essai) { Dire "FIN|essai fini"; break }
            $moteur.SetInputToNull(); $moteur.SetInputToDefaultAudioDevice(); Dire "OREILLE|simple"
        }
        if (-not (ParentVivant)) { Dire "FIN|enregistreur_arrete"; break }
        if ($ouvert -and $h.Elapsed.TotalSeconds -ge $fin) { $ouvert = $false; Fenetre $false; Dire "FERME|silence" }
        $attente = 3.0; if ($ouvert) { $attente = [Math]::Max(0.3, [Math]::Min(1.5, $fin - $h.Elapsed.TotalSeconds)) }
        $r = $moteur.Recognize([TimeSpan]::FromSeconds($attente))
        if ($r -eq $null) { continue }
        if ($r.Grammar.Name -eq "leurre") { continue }
        $c = [Math]::Round($r.Confidence, 2).ToString($inv); $d = 0.8; if ($r.Audio -ne $null) { $d = $r.Audio.Duration.TotalSeconds }; $ds = [Math]::Round($d, 2).ToString($inv)
        if (-not $ouvert) {
            # Les DEUX « Marco » doivent être bons, et la durée celle de deux mots : un seul « Marco » (sa voix à lui dans les enceintes, l'histoire) ne suffit pas.
            $pire = 1.0; foreach ($w in $r.Words) { if ($w.Confidence -lt $pire) { $pire = $w.Confidence } }
            $parlait = MarcoParlait $d; $franc = ($r.Confidence -ge $SeuilAppel -and $pire -ge ($SeuilAppel - 0.2)); $doux = ($r.Confidence -ge $SeuilDoux -and $pire -ge 0.3 -and -not $parlait)
            if (-not $franc -and -not $doux -and $r.Confidence -ge $SeuilDeuxFois -and $pire -ge 0.2 -and -not $parlait -and $d -ge 0.5 -and $d -le 2.6) { $q = $h.Elapsed.TotalSeconds; if ($q - $presque -le 7) { $doux = $true } else { $presque = $q } }
            if (($franc -or $doux) -and $d -ge 0.5 -and $d -le 2.6) {
                Dire ("APPEL|" + $c + "|" + $ds)
                Fenetre $true; $presque = -99.0
                Start-Sleep -Milliseconds 1300             # sa réponse « C'est bon, je t'écoute. » sort des enceintes : le micro ne l'écoute pas
                $ouvert = $true; $debut = $h.Elapsed.TotalSeconds; $fin = $debut + $Fenetre
            } elseif ($r.Confidence -ge 0.55) { Dire ("PRESQUE|" + $c + " (mot le plus faible " + [Math]::Round($pire, 2).ToString($inv) + ", " + $ds + " s" + $(if ($parlait) { ", Marco parlait" } else { "" }) + ")|" + $ds) }
        } elseif ($r.Confidence -ge 0.45) {                # l'enregistreur décide du seuil de chaque commande (commandes_vocales.py)
            Dire ($r.Text + "|" + $c + "|" + $ds)
            if ($r.Text -eq "merci" -or $r.Text -eq "c'est tout") { if ($r.Confidence -ge 0.52) { $ouvert = $false; Fenetre $false } }
            else { $fin = [Math]::Min([Math]::Max($fin, $h.Elapsed.TotalSeconds + $Suite), $debut + $Maxi) }
        } elseif ($r.Confidence -ge 0.25) { Dire ("RIEN|" + $c + "|" + $ds) }
    }
} finally {
    FermerOreille
    if ($moteur -ne $null) { $moteur.Dispose() }           # rend le micro
    try { $verrou.ReleaseMutex() } catch { }
    $verrou.Dispose()
}
