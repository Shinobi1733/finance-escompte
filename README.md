# Finance — Escompte commercial

Application de bureau en français pour les calculs d'escompte commercial.

## Utiliser l'application

L'application propose trois onglets :

- **Escompte simple** : compare l'escompte commercial et l'escompte rationnel,
  puis calcule le taux de revient.
- **Bordereau d'escompte** : saisit les effets et calcule les escomptes,
  commissions, jours de banque, TVA et montant net. Les résultats peuvent être
  exportés en CSV.
- **Échéances et équivalence** : calcule l'échéance moyenne pondérée et les
  caractéristiques d'un effet de remplacement.

Pour les dates des effets, utilisez le calendrier intégré. Les tableaux peuvent
défiler horizontalement si toutes les colonnes ne tiennent pas dans la fenêtre.

## Télécharger le code source

Le dépôt est privé : connectez-vous à GitHub avec un compte qui y a accès.

- **Télécharger une archive** : ouvrez le dépôt, choisissez **Code → Download
  ZIP**, puis extrayez l'archive.
- **Cloner avec Git** :

```bash
git clone https://github.com/Shinobi1733/finance-escompte.git
cd finance-escompte
```

## Lancer depuis les sources

Prérequis : Python 3.10 ou plus récent.

### Windows

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Si l'activation de l'environnement virtuel est bloquée dans PowerShell :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Linux et macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

## Compiler un exécutable Windows depuis les sources

Prérequis : Windows, Python 3 et le lanceur `py`. Une connexion Internet est
nécessaire pour installer les outils de compilation.

À la racine du dossier extrait ou cloné, exécutez :

```powershell
.\build_windows.bat
```

Le fichier autonome sera créé ici :

```text
dist_windows\FinanceEscompte.exe
```

L'exécutable inclut Python et Qt ; l'ordinateur qui le lance n'a pas besoin
d'installer Python, PySide6 ou Qt.
