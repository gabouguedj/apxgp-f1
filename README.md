# APXGP F1

Un coach et un lanceur pour **Assetto Corsa EVO** avec la **Ferrari SF-25** : entraînement sur 35 tracés, école de pilotage, courses contre l'IA, et Marco, l'ingénieur qui te parle pendant que tu roules.

L'aventure est grisée : elle arrive plus tard.

## Il te faut
- un PC Windows 10 ou 11 avec 5 Go libres, plus la place du jeu ;
- **Assetto Corsa EVO** sur ton compte Steam (jeu payant), avec la SF-25 ;
- un volant ou une manette ;
- **Claude Code** sur ce PC (dans l'application Claude pour Windows, onglet Code).

Le reste (Python, SimPro Manager si ton volant est un Simagic, EvoForge, la voix de Marco…), ton Claude s'en occupe.

## Installer avec Claude
Ouvre **Claude Code** sur ton PC et colle ce texte en entier :

```text
Installe APXGP F1 sur mon PC Windows, du début à la fin. Je m'appelle Yado, je ne suis pas informaticien : fais tout ce que tu peux faire toi-même.

1. Télécharge https://github.com/gabouguedj/apxgp-f1 dans mon dossier Documents (git clone, ou le ZIP si git manque).
2. Lis CLAUDE.md puis PROMPT_INSTALLATION.md EN ENTIER avant toute autre commande. Ce sont tes consignes.
3. Suis les étapes de PROMPT_INSTALLATION.md dans l'ordre, sans en sauter, jusqu'à la dernière. Contrôle chaque étape avant de passer à la suivante.

Je suis d'accord pour que tu installes : Python 3.12, le composant Visual C++, WebView2, Steam, SimPro Manager (seulement si mon volant est un Simagic), EvoForge, et APXGP F1 avec ses bibliothèques et sa voix. Seulement depuis les sources écrites dans PROMPT_INSTALLATION.md. Pour toute autre chose, demande-moi.

Ne m'arrête que pour ce que toi tu ne peux pas faire (un mot de passe, une fenêtre Windows, le volant, conduire). Une seule chose à la fois, avec des mots simples, et attends ma réponse.
Ne touche jamais aux fichiers du jeu, n'efface rien, ne contourne aucun contrôle, ne me demande aucun mot de passe. Si tu n'es pas sûr, dis-le au lieu de deviner. Parle-moi en français.
```

## Installer sans Claude
Suis les étapes 3 à 7 de `PROMPT_INSTALLATION.md` à la main, puis double-clique sur `INSTALLER.bat`, lis la dernière ligne, puis l'icône « APXGP F1 » du bureau.

## Bon à savoir
- Rien ne part sur Internet : tes tours restent dans `C:\APXGP_F1`.
- Essaie d'abord hors ligne. APXGP ne sert qu'en solo.
- La voix de Marco est une voix libre (Piper) : un peu robotique, c'est normal.
- Tout retirer : `installation\desinstaller.ps1`. Rien n'est effacé.

Projet d'amateur, sans lien avec Kunos Simulazioni, Ferrari, la Formule 1, ni aucun film. Licences des éléments repris : `LICENCES.md`.
