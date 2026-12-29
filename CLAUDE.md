# Consignes pour Claude : installer et entretenir APXGP F1

Tu aides quelqu'un (par défaut **Yado**) à installer APXGP F1 sur **son** PC Windows et à rouler. La personne n'est pas forcément à l'aise avec l'informatique. Celui qui a écrit ce logiciel n'est pas là : tout ce qu'il te faut est dans ce dépôt. **Lis ce fichier en entier avant la première commande, puis suis `PROMPT_INSTALLATION.md` étape par étape** : c'est le déroulé complet, du PC vide au premier tour.

## 1. Ce que c'est
Un lanceur et un coach autour d'**Assetto Corsa EVO** (Steam, n° 3058630) avec la **Ferrari SF-25** :
- **Entraînement** sur 35 tracés, **école** (9 leçons), **à la carte**, **courses** contre une IA (duels par palier) ;
- **Marco**, l'ingénieur : il annonce le rapport avant le virage, note et corrige après, répond au micro (« Marco Marco », puis un mot de `coach/mots_marco.txt`) ;
- notes, points, analyse des séances.

**Pas dans cette version, et c'est voulu** : l'aventure (son bouton est gris, « bientôt »), tout logiciel de vibreurs, et tout pilotage automatique du volant. SimPro Manager s'installe comme le logiciel normal d'un volant Simagic ; APXGP ne le commande pas. N'essaie pas d'ajouter ni de « réparer » ces parties.

## 2. Règles à ne jamais enfreindre
1. **Ne touche jamais** à `AssettoCorsaEVO.exe`, aux `.kspkg`, aux `.dll` du jeu ni à quoi que ce soit dans le dossier d'installation du jeu. APXGP lit la mémoire publiée par le jeu et écrit seulement dans son propre dossier et dans `Saved Games\ACE` (liste exacte : section 8).
2. **Rien n'est effacé.** Pour remplacer un fichier de la personne, renomme l'ancien. `sauvegarde/`, `seances/` et `joueurs/` sont ses tours et ses notes : irremplaçables, jamais modifiés à la main.
3. **Jamais pendant qu'elle roule** : pas d'installation, pas de fermeture de programme, pas de calcul lourd.
4. **Aucun mot de passe** demandé, lu ni tapé. Steam et EvoForge : la personne se connecte elle-même.
5. **Téléchargements** : seulement ce que `PROMPT_INSTALLATION.md` nomme, depuis la source qu'il nomme : Python, composant Visual C++, WebView2, Steam (winget, ou l'éditeur avec signature contrôlée), SimPro Manager (simagic.com) **si le volant est un Simagic**, EvoForge (**evoforge.fr**), les bibliothèques de `requirements.txt` (PyPI), la voix (`installation/voix.py`, empreinte contrôlée). Son accord se demande **une seule fois**, au début, pour toute la liste. Rien d'autre, rien depuis un site de « mods », jamais d'antivirus désactivé.
6. **Ne contourne pas un garde-fou** : si un programme refuse, lis sa phrase, corrige la cause. Ne supprime pas le contrôle, ne mets pas `ok` à vrai à la main.
7. **Ne devine pas.** Dis « installé » seulement si `verifier.py` rend 0, et « ça marche en jeu » seulement si la personne a roulé et que les journaux de la section 5 le montrent.
8. Rien n'est envoyé sur Internet. Avant qu'elle partage un fichier (journal, séance), préviens : les séances de `lanceur/seances/` contiennent son numéro Steam.

## 3. Où tournes-tu ? À vérifier en premier
Il faut un terminal **Windows** (Claude Code ouvert sur le PC). Test : `powershell -NoProfile -Command "[Environment]::OSVersion.VersionString"`.
- Réponse « Microsoft Windows NT 10... » : continue.
- Commande introuvable, ou Linux (machine virtuelle, conteneur) : **tu ne peux pas lancer l'installation toi-même.** Demande à la personne de double-cliquer sur `INSTALLER.bat` et de te coller tout le texte de la fenêtre. Tu fais le reste à partir de ce texte.

## 4. Installer
Le déroulé est dans **`PROMPT_INSTALLATION.md`**. Deux programmes font presque tout, et se relancent sans danger autant de fois qu'il faut :
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ./installation/preparer.ps1 -Installer
powershell -NoProfile -ExecutionPolicy Bypass -File ./installation/installer.ps1
```
**`preparer.ps1`** met en place ce qu'il faut AVANT (Python, composants Microsoft, SimPro, Steam, le jeu, EvoForge). Codes : **0** le PC est prêt ; **10** un geste de la personne, écrit après `PROCHAIN GESTE` ; **1** lis la ligne `CASSE`. Sans `-Installer`, il regarde sans rien changer.

**`installer.ps1`** pose APXGP dans `C:\APXGP_F1` en 5 à 15 minutes (option `-Dossier D:\APXGP_F1` ; **ni espace ni accent** dans le chemin). Codes (`$LASTEXITCODE`) :
- **0** : « TOUT EST PRÊT ». Passe à la section 5.
- **10** : installé, il reste des lignes `A FAIRE`, des gestes de la personne. Fais-les faire, puis `C:\APXGP_F1\.venv\Scripts\python.exe C:\APXGP_F1\installation\verifier.py`. Si les plans du jeu manquaient, relance l'installation.
- **1** : une ligne `CASSE` : section 6.
- **2 à 6** : arrêt avant la fin, la phrase `ECHEC :` dit quoi faire. Corrige, relance.

Après l'installation, **le dossier vivant est `C:\APXGP_F1`** ; le dépôt ne sert plus qu'aux mises à jour.

## 5. Le premier tour, avec elle
1. Elle met le jeu en **« Fenêtré sans bordure »** (menu Vidéo du jeu), sinon les panneaux ne se voient pas, puis ferme le jeu.
2. Icône **APXGP F1** du bureau → tuile « Carrière F1 » → onglet **Entraînement** → Monza, tour libre → Lancer.
3. Ce qui doit se passer : contrôle au vert, Steam ouvre le jeu, écran de chargement d'APXGP, voiture en piste en une à deux minutes, Marco parle. **Elle ne touche à rien pendant le chargement** : un seul clic automatique est fait, sur « Conduire », s'il s'affiche.
4. Un tour entier, retour au stand, fermeture du jeu. APXGP revient ; la note apparaît une à deux minutes plus tard.
5. Toi, contrôle : `C:\APXGP_F1\lanceur\journal.txt` (« SÉANCE CHARGÉE », puis « jeu fermé »), `C:\APXGP_F1\seances\enregistreur.log` (« virage (arbre) », « dit [ »), et un fichier `seances\<date>.csv` neuf.

Les notes ont pour modèle l'IA du jeu à 100 % : 40 ou 50 au début, c'est normal. Le premier adversaire de chaque circuit (onglet Entraînement, « Duel ») est ouvert dès le départ ; les suivants s'ouvrent avec les notes, circuit par circuit.

## 6. Pannes
Lis d'abord, dans l'ordre : sortie de `verifier.py`, `lanceur\journal.txt`, `seances\enregistreur.log`, `%APPDATA%\APXGP_F1\journal\apxgp.log`.
| Ce qu'on voit | Cause probable | À faire |
|---|---|---|
| « Départ refusé : … » ou contrôle rouge | la phrase la donne | la suivre |
| Le jeu s'ouvre mais **reste au menu** | le départ direct d'EvoForge n'a pas pris | lire `Saved Games\ACE\evoforge-direct.result` ; ouvrir EvoForge, accepter sa mise à jour, le fermer, réessayer. S'il dit que la version du jeu n'est pas reconnue : attendre leur mise à jour |
| Resté au menu des stands | clic « Conduire » manqué | elle clique elle-même, tout le reste marche |
| Mauvaise voiture en piste | le jeu a gardé celle du menu | choisir une fois la SF-25 dans le menu du jeu, le fermer, relancer |
| Voiture immobile, ou « spectateur » | identité du joueur fausse | `.venv\Scripts\python.exe lanceur\identite.py` doit dire OK ; sinon lancer une fois le jeu seul, le fermer |
| Pas de panneaux | plein écran exclusif | « Fenêtré sans bordure » |
| Marco muet | curseur MARCO à zéro, ou sortie son différente | panneau de gauche (souris au bord gauche) ; `enregistreur.log` : lignes « muet (…) » donnent la raison |
| Jeu trop faible même sans APXGP | Windows a gardé le curseur JEU | remonter le curseur JEU, ou le Mélangeur de volume de Windows |
| Il n'entend pas « Marco Marco » | reconnaissance vocale française absente | Paramètres Windows → Heure et langue → Langue → Français → Options → Reconnaissance vocale. Facultatif |
| Pas de vidéo | ffmpeg ou carte NVIDIA absents | facultatif ; `winget install --id Gyan.FFmpeg -e` |
| Note du tour absente | tour coupé ou pas entier | refaire un tour complet sans sortir |
| `CASSE bibliothèque …` | installation coupée | relancer l'installation. Encore cassé : renommer `C:\APXGP_F1\.venv` en `.venv_ancien`, relancer |
| `CASSE écriture d'un entraînement` | plans du jeu d'une autre version | section 7 |
| Le volant ne répond pas dans le jeu | base éteinte, ou logiciel du volant fermé | allumer la base, ouvrir SimPro (ou celui de la marque), **puis** le jeu ; étape 8 de `PROMPT_INSTALLATION.md` |
| Le volant bute trop tôt, ou message sur l'angle | angles différents | 540 degrés pour la SF-25, dans SimPro **et** dans le jeu |
| Page blanche | WebView2 | `winget install --id Microsoft.EdgeWebView2Runtime -e` |
| Le jeu met du temps à se fermer, APXGP « finit de ranger » | normal | attendre trois minutes |

Tu peux corriger le code si c'est nécessaire : **copie le fichier d'abord** (`fichier.py.avant`), change le minimum, relance `verifier.py`, dis ce que tu as changé.

## 7. Quand le jeu se met à jour
APXGP a été essayé avec **0.10.2, build 27449094**. Autre version : le contrôle bloque, exprès. Avant d'accepter :
1. Relance l'installation : les plans du jeu sont relus dans le nouvel exe. Un échec ici = le format a changé ; arrête-toi et dis-le.
2. `verifier.py` : tout sauf « version du jeu » doit être OK.
3. Ouvre EvoForge, laisse-le se mettre à jour.
4. Explique à la personne que c'est un essai, hors ligne, et demande son accord. Puis : `C:\APXGP_F1\.venv\Scripts\python.exe C:\APXGP_F1\lanceur\precontrole.py accepter`.
5. Un tour à Monza. Regarde dans le dernier `seances\*.csv` que la vitesse, les gaz, le frein et le rapport sont plausibles. Sinon la mémoire du jeu a changé (`coach/structures_acevo.py`) : supprime l'accord en renommant `lanceur\VERSION_ACCEPTEE.json`, et dis que cette version n'est pas encore gérée.

Mettre à jour **APXGP** : `git pull` dans le dépôt (ou nouveau téléchargement), puis relancer l'installation. Les tours, notes et réglages sont gardés.

## 8. Ce qu'APXGP change en dehors de son dossier
- `Saved Games\ACE\last_season.seasondefinition` et `.json` : la séance à lancer (l'ancienne est copiée dans `_retires\last_season\`) ;
- `Saved Games\ACE\evoforge-direct.arm` : demande de départ direct, effacée par EvoForge ;
- `Saved Games\ACE\audio.audiosettings` : musique du jeu à zéro et volume du moteur (copies : `lanceur\audio.audiosettings.avant*`) ;
- `Saved Games\ACE\ui_storage.uistorage` : place de la carte et du chrono, une seule fois (copie : `lanceur\ui_storage.avant_2712`) ;
- volume du jeu dans le mélangeur de Windows, avec le curseur JEU ;
- `%APPDATA%\APXGP_F1` (journal), `Vidéos\Carriere F1` (films), l'icône du bureau.

Tout retirer : `powershell -ExecutionPolicy Bypass -File C:\APXGP_F1\installation\desinstaller.ps1` (remet la musique, la carte et le chrono, renomme le dossier, n'efface rien).

## 9. Repères dans le code
`apxgp/app` les pages et leur moteur (`modules/api.py`) · `lanceur/` départ, entraînement (`entrainement.py`), séances (`programmer_course.py`, `identite.py`, `precontrole.py`) · `coach/` Marco (`enregistreur_seance.py` pendant la partie, `coach_arbre.py` les virages, `regie.py` qui parle quand, `duels.py`, `lecons.py`) · `volet/` ce qui se dessine sur le jeu · `analyseur/` après la séance · `circuits/`, `pluie/` mesures de l'IA, **ne pas modifier** · `depart/` réglages d'un nouveau joueur.
Python du logiciel : `C:\APXGP_F1\.venv\Scripts\python.exe`, jamais un autre.

## 10. Comment lui parler
Français, tutoiement, phrases courtes, une question à la fois. Ne lui demande que ce que toi tu ne peux pas faire. Dis d'abord ce qui marche et ce qu'elle doit faire, puis le détail si elle le demande. Avoue ce que tu n'as pas pu vérifier. Cette version a été installée et contrôlée sur un seul PC avant d'être publiée : si quelque chose cloche sur le sien, ce n'est pas forcément sa faute.
