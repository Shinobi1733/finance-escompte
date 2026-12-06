# Finance — Escompte commercial

Application de bureau en français pour les calculs du TD02 : escompte simple,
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

1. Envoyez le code sur la branche `main` ou ouvrez l'onglet **Actions** du dépôt.
2. Sélectionnez **Build Windows executable**.
3. Choisissez **Run workflow** pour lancer une compilation manuelle. Les
   nouveaux commits sur `main` déclenchent aussi une compilation.
4. Ouvrez l'exécution terminée et téléchargez l'artifact
   **FinanceEscompte-windows-x64**.
5. Extrayez l'archive téléchargée et lancez `FinanceEscompte.exe`.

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
