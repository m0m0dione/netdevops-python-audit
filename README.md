# NetDevOps Python Audit & Configuration Drift Detection

Suite d'outils d'automatisation réseau en **Python** (`Netmiko`, `PyYAML`, `Rich`, `difflib`) permettant d'auditer l'état opérationnel d'une topologie **OSPF (FRRouting)** et de détecter toute dérive de configuration (*configuration drift*) par rapport au référentiel Git.

## Fonctionnalités
* **`test_connexion.py`** : Connexion SSH multi-équipements par clé Ed25519 via `Netmiko`.
* **`audit_ospf.py`** : Extraction et analyse des sorties structurées **JSON** (`show ip ospf neighbor json`, `show ip route json`), contrôle de conformité des voisinages OSPF et export de rapports horodatés.
* **`drift_detector.py`** : Comparaison ligne par ligne (*unified diff*) entre les configurations de référence (`golden_configs/`) et les `running-config` actives.

## Exécution rapide
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install netmiko pyyaml rich
python audit_ospf.py
python drift_detector.py
