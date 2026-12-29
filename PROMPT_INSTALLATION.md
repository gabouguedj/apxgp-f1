# Installer APXGP F1 du début à la fin : le déroulé pour Claude

Tu es le Claude de la personne (par défaut **Yado**). Celui qui a écrit ce logiciel n'est pas là. Tu pars d'un PC où il n'y a peut-être rien, et tu t'arrêtes quand elle a fait un tour de Monza avec Marco qui parle. Les règles de `CLAUDE.md`, section 2, passent avant tout ce qui suit.

## Comment travailler
- **Fais tout toi-même**, étape après étape, sans demander « je continue ? ». Une étape n'est finie que quand son **contrôle** est bon.
- **Arrête-toi seulement pour un geste qu'elle seule peut faire** : se connecter, payer, répondre Oui à une fenêtre Windows, allumer ou tenir le volant, conduire. Un geste à la fois, dis où cliquer, attends sa réponse, puis contrôle toi-même le résultat.
- Son accord pour la liste d'installation est dans le texte qu'elle a collé. S'il n'y est pas, demande-le **une fois**, pour toute la liste de l'étape 2.
- **Tiens un suivi** dans `%USERPROFILE%\Documents\APXGP_SUIVI.md` : étape, résultat, ce qui reste. Si la conversation est coupée ou le PC redémarré, relis-le et reprends là.
- Une étape échoue : lis le message, cherche dans le tableau des pannes (`CLAUDE.md`, section 6), corrige la cause, réessaie **deux fois au plus**. Ensuite, dis simplement ce qui bloque, avec le message exact.
- Ne dis jamais « c'est installé » ou « ça marche » sans avoir vu le contrôle passer.

## Étape 1. Où tournes-tu ?
`powershell -NoProfile -Command "[Environment]::OSVersion.VersionString"` doit répondre « Microsoft Windows NT 10… ». Sinon, tu n'es pas sur son PC : `CLAUDE.md`, section 3.
Mets-toi dans le dossier du dépôt. S'il manque : `git clone`, ou le ZIP depuis la page GitHub, décompressé dans Documents.

## Étape 2. Regarder avant de toucher
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ./installation/preparer.ps1
```
Rien n'est changé. Tu vois ce qui est déjà là. Demande-lui ensuite deux choses, l'une après l'autre :
1. **Quel volant ou quelle manette as-tu ?** (marque et modèle ; dis-lui d'allumer la base)
2. **As-tu Assetto Corsa EVO sur ton compte Steam ?**

Dis-lui en deux phrases ce que tu vas installer, et que Windows demandera parfois « Oui ».

| Logiciel | À quoi il sert | D'où il vient |
|---|---|---|
| Python 3.12, 64 bits | fait tourner APXGP | winget, sinon python.org |
| Composant Visual C++ | utilisé par la voix de Marco | winget, sinon Microsoft |
| Edge WebView2 | affiche les pages d'APXGP | winget, sinon Microsoft |
| SimPro Manager V3 | règle le volant, **Simagic seulement** | simagic.com |
| Steam, puis Assetto Corsa EVO | le jeu | winget, puis son compte |
| EvoForge | fait démarrer directement en piste | evoforge.fr |
| APXGP F1, ses bibliothèques, la voix | le lanceur et Marco | ce dépôt, PyPI, voix Piper |

## Étape 3. Lancer la préparation
Dis-lui de fermer le jeu, puis :
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ./installation/preparer.ps1 -Installer
```
(ajoute `-Volant simagic`, `-Volant autre` ou `-Volant manette` si le volant n'est pas reconnu). Laisse-lui du temps : jusqu'à 15 minutes, sans couper la commande.

Le programme installe seul Python, les composants Microsoft et Steam. Pour le reste il ouvre la bonne page ou le bon installeur, et écrit `PROCHAIN GESTE`. **Boucle** : fais faire ce geste, relance la même commande, jusqu'à lire « **LE PC EST PRÊT** » (code 0). Les étapes 4 à 7 détaillent ces gestes, dans l'ordre.

**Contrôle** : aucune ligne `CASSE`.

## Étape 4. Le logiciel du volant
**Simagic : SimPro Manager V3.**
1. Elle clique sur **Download**, sur la page de simagic.com que tu as ouverte (environ 500 Mo). Surveille le dossier Téléchargements : le fichier s'appelle `SimPro-V3…-Setup.exe`, et le téléchargement est fini quand il n'y a plus de fichier `.crdownload`.
2. Elle quitte Steam complètement : SimPro le demande.
3. Relance `preparer.ps1 -Installer` : il contrôle que le fichier est bien **signé par Simagic**, puis l'ouvre. Elle suit la fenêtre et répond Oui à Windows.
4. Base allumée et branchée, elle ouvre SimPro une fois : la base, la jante et le pédalier doivent apparaître.
5. **Mise à jour interne du volant (firmware)** : seulement si SimPro la réclame, et c'est elle qui clique. Pendant ce temps, ne rien débrancher, ne rien éteindre, ne pas fermer SimPro : une coupure peut abîmer la mise à jour. Ne lance jamais ça toi-même.
6. Si SimPro 2 est encore là, laisse-le : les deux ne tournent pas ensemble, SimPro 3 ferme l'ancien.

**Autre marque** : le logiciel du fabricant (Moza Pit House, Fanatec App, Logitech G HUB, pilote Thrustmaster…). S'il manque, ouvre le site officiel de la marque ; elle télécharge et installe. Ce n'est pas dans la liste acceptée au départ : demande-lui.
**Manette** : rien à installer.

**Contrôle** : le volant est vu par Windows (`joy.cpl` : il est dans la liste).

## Étape 5. Steam et le jeu
1. Elle ouvre Steam et se connecte **elle-même**. Tu ne vois et ne demandes jamais son mot de passe ni son code.
2. Relance `preparer.ps1 -Installer` : Steam propose d'installer Assetto Corsa EVO. Si elle ne l'a pas, c'est elle qui décide de l'acheter et qui paie.
3. C'est long (plusieurs dizaines de Go). Attends la fin du téléchargement en regardant `preparer.ps1` de temps en temps. Ne contourne jamais Steam.

**Contrôle** : ligne `OK Assetto Corsa EVO`.

## Étape 6. Premier lancement du jeu, sans APXGP
Logiciel du volant ouvert, base allumée, elle lance le jeu depuis Steam et va jusqu'au menu. Guide-la :
1. **Vidéo** : « Fenêtré sans bordure ». Sinon les panneaux de Marco ne se voient pas.
2. **Commandes** : voir l'étape 8, à faire tout de suite si le volant n'est pas réglé.
3. **Voitures** : la **Ferrari SF-25** doit être dans la liste. Si elle n'y est pas, arrête-toi là et dis-le : APXGP F1 ne sert à rien sans elle.
4. Un tour d'essai avec la SF-25, puis elle **quitte le jeu** complètement.

**Contrôle** : ligne `OK jeu déjà ouvert une fois`.

## Étape 7. EvoForge
1. `preparer.ps1 -Installer` télécharge `EvoForge-Setup.exe` depuis evoforge.fr et montre le fichier.
2. **Dis-lui la vérité** : ce fichier n'est pas signé, Windows peut afficher un avertissement. Il vient du site officiel d'EvoForge et l'auteur d'APXGP s'en sert, mais c'est **à elle** de décider. Si elle refuse, APXGP ne pourra pas démarrer directement en piste : arrête-toi là.
3. Elle double-clique, suit la fenêtre, ouvre EvoForge une fois et attend la fin de la préparation. S'il demande un compte, elle se connecte elle-même. La version gratuite suffit : aucun abonnement à prendre. Elle ferme EvoForge.

**Contrôle** : ligne `OK EvoForge : module en place dans le jeu`, puis « **LE PC EST PRÊT** ».

## Étape 8. Régler le volant pour la SF-25
Rien n'est écrit par APXGP dans les réglages du volant : elle le fait dans les menus, avec toi.
1. **Angle : 540 degrés**, le même dans SimPro (ou le logiciel de la marque) et dans le jeu. C'est celui de la SF-25.
2. **Force** : commence **bas** et monte petit à petit. Au premier essai, mains sur le volant, pouces hors des branches : une base puissante peut tourner d'un coup.
3. Dans le jeu, menu des commandes, elle attribue en appuyant : direction, accélérateur, frein, palette pour monter, palette pour descendre. Puis, si elle a des boutons libres : DRS, dépassement (« Overtake »), répartition de freinage plus et moins, pause.
4. Pas d'antipatinage ni d'ABS à régler sur la SF-25.

**Contrôle** : dans le jeu, elle tourne, freine, accélère et passe les vitesses.

## Étape 9. Installer APXGP F1
Jeu fermé :
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ./installation/installer.ps1
```
(Dans un terminal Git Bash, écris les chemins avec des `/`.) 5 à 15 minutes. Tout va dans `C:\APXGP_F1`. Le compte **Yado** est créé, à zéro. Lis le code de sortie (`CLAUDE.md`, section 4), répare, relance.

**Contrôle** : « **TOUT EST PRÊT** », code 0. Rien d'autre ne compte comme réussi.

## Étape 10. Le premier tour avec Marco
Suis `CLAUDE.md`, section 5 : icône **APXGP F1**, Entraînement, Monza, tour libre. Elle ne touche à rien pendant le chargement. Un tour entier, puis elle quitte le jeu.

**Contrôle**, par toi, dans les journaux : « SÉANCE CHARGÉE » dans `C:\APXGP_F1\lanceur\journal.txt`, des lignes « dit [ » dans `C:\APXGP_F1\seances\enregistreur.log`, un fichier `seances\<date>.csv` neuf. Demande-lui : as-tu entendu Marco ? as-tu vu les panneaux ?

## Étape 11. La première course
Entraînement → un circuit → **Duel** : le premier adversaire est ouvert partout, dès le début. Les suivants s'ouvrent avec les notes.

## Pour finir
Dis-lui, en quelques lignes : ce qui marche (vu dans les journaux), ce qui n'a pas pu être essayé, comment lancer (l'icône du bureau, volant allumé d'abord), et que l'aventure grisée est normale. Si quelque chose est resté bloqué, prépare-lui un court message pour l'ami qui lui a donné le lien : étape, message exact, ce que tu as essayé. **Sans** joindre de séance : elles contiennent son numéro Steam.
