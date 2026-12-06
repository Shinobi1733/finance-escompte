# Finance — Escompte commercial

Application de bureau: escompte simple,
bordereau d'escompte commercial et équivalence d'effets.

## Utiliser l'application

### Depuis les sources

Prérequis : Python 3.10 ou plus récent.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Dans PowerShell, si l'activation de l'environnement virtuel est bloquée, lancez
directement :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Onglets

- **Escompte simple** : comparaison entre escompte commercial et rationnel et
  calcul du taux de revient.
- **Bordereau d'escompte** : saisie des effets, dates avec calendrier,
  commissions, jours de banque, TVA et export CSV.
- **Échéances et équivalence** : échéance moyenne pondérée et calcul d'un effet
  de remplacement.

## Obtenir l'exécutable Windows avec GitHub Actions

Le dépôt contient un workflow qui compile l'application sur un runner Windows.
L'exécutable inclut Python et Qt : l'utilisateur final n'a pas à installer
Python, PySide6 ou Qt.

Les commits envoyés sur `main` créent un artifact de compilation. Pour publier
l'exécutable dans une Release, créez et poussez un tag de version :

```bash
git tag v2.0.1
git push origin v2.0.1
```

Le workflow compile l'application, crée une Release GitHub pour ce tag et y
joint `FinanceEscompte.exe`. Téléchargez-le depuis la Release correspondant au
tag, dans la section **Assets**. L'archive artifact
**FinanceEscompte-windows-x64** reste aussi
disponible dans l'exécution correspondante de GitHub Actions ; elle contient
également `FinanceEscompte-Debug.exe`, une version console utile au diagnostic.
Si l'application normale se ferme sans afficher de fenêtre, lancez la version
Debug depuis PowerShell pour voir les erreurs :

```powershell
.\FinanceEscompte-Debug.exe
```

Une compilation manuelle est possible depuis **Actions → Build Windows
executable → Run workflow**.

Le workflow est défini dans
`.github/workflows/build-windows.yml`. L'artifact est privé comme le dépôt et
n'est accessible qu'aux personnes ayant accès au dépôt GitHub. L'exécutable
n'est pas signé numériquement ; Windows SmartScreen peut afficher un
avertissement.

Pour compiler localement sous Windows, exécutez `build_windows.bat`. Le fichier
sera créé dans `dist_windows/FinanceEscompte.exe`.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Conventions

- Année commerciale de 360 jours pour l'escompte et la commission d'endos.
- Jours d'agios = jours entre la remise et l'échéance + jours de banque.
- TVA calculée sur la commission fixe saisie.
- Arrondi monétaire au millime.
