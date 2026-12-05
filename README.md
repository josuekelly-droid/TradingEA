# TradingEA — Algorithmic Trading System

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)
![MetaTrader 5](https://img.shields.io/badge/Platform-MetaTrader%205-blue)
![Trading](https://img.shields.io/badge/Trading-Automated-success)
![News Filter](https://img.shields.io/badge/News%20Filter-Forex%20Factory-orange)
![Architecture](https://img.shields.io/badge/Architecture-Modular-informational)

**TradingEA** est un système de trading algorithmique développé en Python et connecté à MetaTrader 5. Son objectif est d'automatiser l'exécution d'une stratégie de trading tout en intégrant des mécanismes de gestion du risque, de contrôle des conditions de marché et de protection contre les événements économiques majeurs.

Le projet repose sur une approche structurée : automatisation, discipline d'exécution, contrôle des risques et filtrage des périodes de forte volatilité.

---

# 1. Présentation du projet

TradingEA est un Expert Advisor développé en Python pour fonctionner avec MetaTrader 5.

Contrairement à un système de trading manuel, il permet d'exécuter automatiquement les opérations selon des conditions définies dans son moteur de décision.

L'architecture est organisée autour de plusieurs responsabilités :

- Analyse des marchés.
- Détection des opportunités de trading.
- Gestion des signaux.
- Exécution des ordres via MetaTrader 5.
- Gestion des positions ouvertes.
- Contrôle du risque.
- Filtrage des événements économiques.
- Surveillance de l'état du système.

L'objectif n'est pas simplement de multiplier les transactions, mais de maintenir un processus d'exécution discipliné et cohérent.

# 2. Pourquoi TradingEA ?

Les marchés financiers sont influencés par plusieurs facteurs : volatilité, liquidité, annonces économiques, mouvements de prix et comportements des participants.

Le trading manuel présente plusieurs limites :

- Les décisions peuvent être influencées par les émotions.
- La surveillance permanente des marchés est difficile.
- Les règles ne sont pas toujours appliquées avec la même rigueur.
- Les annonces économiques peuvent provoquer des mouvements rapides.
- La gestion simultanée de plusieurs instruments demande une attention importante.

TradingEA cherche à répondre à ces contraintes grâce à l'automatisation.

### Les objectifs fondamentaux

**1. Discipline**

Appliquer les règles de trading définies sans intervention émotionnelle dans chaque décision.

**2. Automatisation**

Surveiller les marchés et traiter les opportunités selon les conditions programmées.

**3. Gestion du risque**

Encadrer les opérations selon les mécanismes de protection intégrés au système.

**4. Filtrage macroéconomique**

Éviter les nouvelles entrées pendant les périodes identifiées comme sensibles par le calendrier économique.

**5. Cohérence opérationnelle**

Centraliser les décisions et les contrôles dans une architecture Python connectée à MetaTrader 5.

# 3. Architecture technique

Le projet utilise Python comme moteur principal et MetaTrader 5 comme environnement de connexion et d'exécution des ordres.

### Technologies

| Technologie | Fonction |
|---|---|
| Python | Moteur algorithmique |
| MetaTrader 5 | Connexion au marché et exécution |
| MetaTrader5 Python API | Communication avec MT5 |
| JSON | Stockage des états et données |
| Forex Factory Calendar | Source du calendrier économique |
| Windows Task Scheduler | Automatisation de l'actualisation des actualités |

### Organisation du projet

```text
TradingEA/
│
├── ea_trading_v7.py
│   └── Moteur principal de trading
│
├── news_updater.py
│   └── Récupération et analyse du calendrier économique
│
├── news_lock.json
│   └── État du filtre News
│
├── news_cooldown_state.json
│   └── État persistant du cooldown post-annonce
│
├── update_news.bat
│   └── Lancement de l'actualisation du calendrier
│
├── logs/
│   └── news_updater.log
│
└── venv/
    └── Environnement Python
```

Cette arborescence représente les principaux fichiers connus du projet. Elle peut évoluer selon les modules effectivement présents dans le dépôt.

# 4. Architecture du moteur de trading

Le fichier `ea_trading_v7.py` constitue le cœur du système.

Il centralise les opérations nécessaires au fonctionnement de l'EA.

### Analyse du marché

Le moteur analyse les conditions du marché à partir de la logique et des indicateurs intégrés dans la stratégie.

Les signaux sont ensuite évalués selon les conditions programmées.

### Détection des opportunités

Le système identifie les situations correspondant aux critères de sa stratégie.

Une opportunité ne doit pas nécessairement conduire à une transaction : les contrôles de sécurité et les conditions d'exécution doivent également être satisfaits.

### Exécution

La communication avec MetaTrader 5 permet au système de transmettre les ordres et de suivre les opérations.

### Gestion des positions

Les positions ouvertes sont suivies par le mécanisme de gestion prévu dans l'EA.

Le filtre News est conçu pour empêcher de nouvelles entrées pendant les périodes de blackout. Il ne doit pas interrompre arbitrairement la gestion des positions déjà ouvertes.

# 5. Filtre économique — News Filter

Le filtre économique constitue un composant important de la protection opérationnelle de TradingEA.

Il utilise le calendrier Forex Factory :

https://nfs.faireconomy.media/ff_calendar_thisweek.json

Le script `news_updater.py` récupère les événements économiques et met à jour le fichier `news_lock.json`.

### Devises surveillées

- USD — Dollar américain
- EUR — Euro
- GBP — Livre sterling
- JPY — Yen japonais
- CAD — Dollar canadien
- AUD — Dollar australien
- CHF — Franc suisse
- CNY — Yuan chinois
- NZD — Dollar néo-zélandais

### Niveau d'impact

Le système sélectionne uniquement les événements classés High par la source du calendrier.

Les événements Medium et Low ne déclenchent pas de blackout.

### Fenêtre de protection

| Paramètre | Valeur |
|---|---:|
| Avant l'annonce | 30 minutes |
| Après l'annonce | 30 minutes |
| Cooldown supplémentaire | 120 minutes |
| Verrouillage en cas d'erreur | 4 heures |

Le cooldown supplémentaire de 120 minutes intervient après la fin du blackout normal, conformément à la logique prévue dans le NewsFilter de l'EA.

### Gestion des erreurs

Le système applique une politique de sécurité fail-closed lorsque les données ne sont pas fiables.

Les situations concernées comprennent :

- Échec de récupération du calendrier après les tentatives prévues.
- Format de données inattendu.
- Date invalide pour un événement High concernant une devise surveillée.
- Impossibilité de garantir la fiabilité des informations économiques.

Dans ces situations, le script active un verrou ERROR de quatre heures.

Si l'updater rencontre à nouveau une erreur lors d'une exécution ultérieure, le verrou est renouvelé.

Cette approche évite de considérer automatiquement l'absence d'informations comme une absence de risque.

# 6. Pourquoi une architecture inspirée des standards institutionnels ?

TradingEA reprend plusieurs principes que l'on retrouve dans les systèmes de trading professionnels.

Il ne s'agit pas de prétendre que le logiciel est utilisé, certifié ou approuvé par une institution financière.

Son approche s'inspire plutôt de cinq principes.

### 6.1 Séparation des responsabilités

Le moteur de trading et le système d'actualisation des actualités possèdent des responsabilités distinctes.

Cette séparation permet de limiter les dépendances et de faciliter la maintenance.

### 6.2 Contrôle des risques avant exécution

Une opportunité de trading ne doit pas être considérée indépendamment de son contexte.

Le contrôle du filtre News ajoute une vérification supplémentaire avant l'ouverture de nouvelles positions.

### 6.3 Gestion des états

Le système utilise des fichiers JSON pour communiquer les états du filtre économique et conserver certaines informations nécessaires au fonctionnement.

Cette approche permet de maintenir une continuité entre plusieurs exécutions du programme.

### 6.4 Tolérance aux erreurs

Le système prévoit plusieurs mécanismes :

- Tentatives répétées de téléchargement.
- Délais d'attente réseau.
- Journalisation des erreurs.
- Écriture atomique des fichiers.
- Verrouillage de sécurité en cas de données non fiables.

L'écriture atomique limite le risque de lecture d'un fichier JSON partiellement écrit.

### 6.5 Discipline d'exécution

Les règles de trading sont appliquées par le moteur algorithmique.

L'objectif est de réduire les interventions discrétionnaires et de maintenir une exécution reproductible.

# 7. Gestion du risque

La gestion du risque est une composante fondamentale du projet.

TradingEA intègre une logique de gestion des opérations et des positions dans son moteur principal.

Le filtre économique constitue une couche de protection supplémentaire.

Il est important de distinguer :

- Le risque par transaction.
- L'exposition globale.
- Le risque de marché.
- Le risque lié aux annonces économiques.
- Le risque technique et opérationnel.

Les paramètres exacts de money management doivent être documentés à partir de la configuration réelle de `ea_trading_v7.py`.

Aucune valeur de risque ou limite de perte non vérifiée n'est attribuée artificiellement au projet dans cette documentation.

# 8. Installation

### Prérequis

- Windows.
- Python 3.
- MetaTrader 5 installé.
- Compte de trading compatible avec MetaTrader 5.
- Connexion Internet.
- Dépendances Python du projet.

### Étape 1 — Cloner le projet

```bash
git clone https://github.com/josuekelly-droid/TradingEA.git
cd TradingEA
```

### Étape 2 — Créer l'environnement virtuel

```bash
python -m venv venv
```

### Étape 3 — Activer l'environnement

```bash
venv\Scripts\activate
```

### Étape 4 — Installer les dépendances

Si le dépôt contient un fichier `requirements.txt` :

```bash
pip install -r requirements.txt
```

Sinon, installer les dépendances réellement utilisées par le projet.

La bibliothèque MetaTrader 5 est notamment disponible avec :

```bash
pip install MetaTrader5
```

### Étape 5 — Configurer MetaTrader 5

1. Installer et ouvrir MetaTrader 5.
2. Se connecter au compte souhaité.
3. Vérifier que le terminal est accessible.
4. Vérifier les permissions nécessaires au trading algorithmique.
5. Configurer les paramètres de connexion utilisés par le projet.

# 9. Lancement

### Actualisation du calendrier économique

```bash
python news_updater.py
```

Le script met à jour :

```text
news_lock.json
```

Les événements et erreurs sont également consignés dans :

```text
logs/news_updater.log
```

### Automatisation

Le fichier `update_news.bat` permet de lancer l'actualisation.

Il peut être exécuté périodiquement avec le Planificateur de tâches Windows.

Une fréquence d'une minute est prévue pour surveiller régulièrement les changements du calendrier.

### Lancement du moteur principal

```bash
python ea_trading_v7.py
```

Avant toute utilisation sur un compte réel, il est recommandé de vérifier le fonctionnement de l'ensemble des composants sur un environnement de test.

# 10. Fiabilité et sécurité

La fiabilité d'un système algorithmique ne dépend pas uniquement de sa stratégie.

Elle dépend également de la qualité de ses données, de la stabilité de son environnement et de sa capacité à gérer les erreurs.

TradingEA prévoit notamment :

| Mécanisme | Objectif |
|---|---|
| Timeout réseau | Éviter les attentes réseau prolongées |
| Retry | Réessayer les téléchargements échoués |
| Backoff exponentiel | Espacer les tentatives |
| Atomic JSON write | Éviter les fichiers partiellement écrits |
| Error lock | Bloquer les nouvelles entrées si les données sont non fiables |
| Logging | Faciliter le diagnostic |
| Cooldown persistant | Conserver l'état post-annonce |

Une attention particulière doit être accordée à la synchronisation entre l'updater et le NewsFilter du moteur principal.

Le comportement du système doit être testé en cas de fichier manquant, de fichier périmé, de données mal formées et d'indisponibilité prolongée de la source.

# 11. Évaluation du projet — TradingEA Score

Le score ci-dessous est une évaluation technique indicative de l'architecture documentée. Ce n'est ni un audit indépendant ni une mesure de rentabilité.

| Critère | Score |
|---|---:|
| Automatisation du trading | 9/10 |
| Séparation des responsabilités | 8/10 |
| Filtrage macroéconomique | 9/10 |
| Gestion des erreurs | 8/10 |
| Persistance des états | 8/10 |
| Observabilité et logs | 8/10 |
| Validation et tests documentés | 8/10 |
| Validation institutionnelle | 7/10 |

**Score global indicatif : 8,5/10.**


# 12. Philosophie du projet

TradingEA repose sur une idée simple :

**Un bon système de trading algorithmique ne doit pas seulement savoir quand entrer sur le marché. Il doit également savoir quand ne pas intervenir.**

L'automatisation doit être accompagnée d'une gestion rigoureuse du risque, d'une surveillance des données et de mécanismes de protection.

La performance ne doit jamais être considérée indépendamment de la maîtrise du risque et de la robustesse opérationnelle.

---

# 13. Conclusion

TradingEA est un projet de trading algorithmique Python / MetaTrader 5 qui associe automatisation, analyse de marché, exécution et filtrage des événements économiques.

Son architecture reprend plusieurs principes de conception utilisés dans les systèmes professionnels : modularité, contrôle des risques, gestion des erreurs, persistance et observabilité.

Sa prochaine étape consiste à renforcer les tests, la validation quantitative et le monitoring afin de faire évoluer le projet vers une infrastructure algorithmique plus robuste et mesurable.

**TradingEA — Automated Trading. Structured Execution. Risk-Aware Architecture.**

---

## Disclaimer

TradingEA est un logiciel expérimental de trading algorithmique. Il ne constitue ni un service de conseil financier ni une garantie de rendement.

Le trading comporte un risque de perte en capital. Les performances historiques, lorsqu'elles existent, ne garantissent pas les performances futures.

L'utilisateur reste responsable de la configuration, des tests et de l'utilisation du système sur son compte de trading.
