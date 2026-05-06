# Projet d'Algorithmique Répartie

Ce projet implémente divers algorithmes classiques des systèmes répartis en Python 3, avec une communication par véritables sockets TCP (chaque processus est un script indépendant).
L'interface visuelle dans le terminal s'appuie sur la bibliothèque `rich` pour fournir des logs dynamiques et colorés, affichant en temps réel les états et les messages.

## Installation

Prérequis : Python 3.

```bash
# Installation de la bibliothèque requise pour l'affichage
pip install rich
```

## Structure et Lancement

Le projet est divisé en trois grandes catégories : **Exclusion Mutuelle**, **Élection** et **Snapshot**.
Chaque algorithme dispose d'un script `lancer.py` (ou `lancer_snapshot.py`) qui lance un scénario de démonstration automatique sans intervention manuelle.

Pour chaque algorithme, placez-vous dans son dossier et exécutez le script de lancement. **Appuyez sur `Ctrl+C` pour arrêter l'exécution**.

### 1. Exclusion Mutuelle

#### Lamport (1978)
Algorithme basé sur les estampilles. Les requêtes sont ordonnées par estampille, nécessitant un acquittement de tous les autres processus.
```bash
cd exclusion_mutuelle/lamport
python3 lancer.py
```

#### Ricart-Agrawala (1981) - Permissions
Optimisation de Lamport supprimant les acquittements inutiles. Les réponses sont différées si le processus destinataire a une demande prioritaire.
```bash
cd exclusion_mutuelle/ricart_agrawala_permissions
python3 lancer.py
```

#### Le Lann (1977) - Jeton circulant
Un jeton circule en permanence sur un anneau virtuel unidirectionnel. Seul le possesseur du jeton peut entrer en Section Critique.
```bash
cd exclusion_mutuelle/le_lann_jeton
python3 lancer.py
```

#### Ricart-Agrawala (1983) - Jeton à la demande
Le jeton ne circule que lorsqu'il est demandé. Il contient un tableau des dernières requêtes satisfaites.
```bash
cd exclusion_mutuelle/ricart_agrawala_jeton
python3 lancer.py
```

### 2. Algorithmes d'Élection

#### Algorithme Bully (Le Tyran)
Sur réseau complet. Chaque processus cherche à s'élire en s'imposant aux processus ayant un identifiant plus grand.
```bash
cd election/bully
python3 lancer.py
```

#### Le Lann (1977) - Élection sur anneau
Chaque processus fait circuler son ID sur un anneau unidirectionnel. Le processus ayant reçu le plus petit ID gagne l'élection.
```bash
cd election/le_lann_election
python3 lancer.py
```

#### Chang-Roberts (1979)
Optimisation de l'algorithme sur anneau. Un processus relaie une candidature uniquement si elle est prioritaire par rapport à la sienne, réduisant le nombre de messages.
```bash
cd election/chang_roberts
python3 lancer.py
```

### 3. Snapshot (Capture d'état global)

#### Chandy-Lamport
Permet de capturer l'état global (états locaux + messages en transit) sans arrêter le système. Les processus s'échangent des messages, et un initiateur démarre la capture en envoyant un marqueur.
```bash
cd snapshot
python3 lancer_snapshot.py
```

## Lecture des logs

L'interface console utilise un système de couleurs pour faciliter la compréhension :
- **Heure locale** : Précise à la milliseconde près, très utile pour suivre l'ordre des événements TCP.
- **Flèches (➔)** : Représentent l'envoi d'un message d'un processus P_x à P_y.
- **États d'exclusion mutuelle** : 
  - Blanc : `DEHORS` (hors de la section critique)
  - Jaune : `DEMANDEUR` (en attente d'entrer)
  - Vert : `DEDANS` (en section critique)
- **Niveaux de log** :
  - `[INFO]` (Cyan) : Événements normaux.
  - `[AVERTISSEMENT]` (Jaune) : Situations particulières (différer une demande, envoi de jeton).
  - `[SUCCES]` (Vert) : Victoire d'élection, exécution de la SC, fin d'initialisation.
  - `[DEBUG]` (Gris) : Messages de trace (passage de relais transparent).
- **Tableaux et Anneaux** : Affichés dynamiquement pour illustrer les structures de données (tableaux de jetons, état du système, anneau).
