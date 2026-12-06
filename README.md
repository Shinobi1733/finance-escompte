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

## Conventions

- Année commerciale de 360 jours pour l'escompte et la commission d'endos.
- Jours d'agios = jours entre la remise et l'échéance + jours de banque.
- TVA calculée sur la commission fixe saisie.
- Arrondi monétaire au millime.
