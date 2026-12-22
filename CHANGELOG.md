# Changelog

Toutes les modifications notables de DICT Gestion sont documentées dans ce fichier.

Le format s'inspire de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) et le projet suit le [versionnement sémantique](https://semver.org/lang/fr/).

## [0.9.2] - 2026-12-22

### Corrigé

- Mise à jour des énumérations PyQGIS pour assurer la compatibilité avec Qt6 et QGIS 4.
- Réorganisation des métadonnées de provenance du catalogue StaR-DT afin d'éliminer les faux positifs lors de l'analyse
de sécurité du dépôt officiel QGIS.

## [0.9.1] - 2026-12-22

### Modifié

- Ajout d'une description en anglais.
- Précision du périmètre d'utilisation du plugin.
- Déclaration des dépendances Python dans les métadonnées.

## [0.9.0] - 2026-12-22

Première publication officielle de DICT Gestion, développé par la Régie des Eaux DLVAgglo.

### Ajouté

- Chargement et traitement des déclarations DT, DICT, ATU et DT-DICT conjointes.
- Analyse cartographique des déclarations et des réseaux concernés.
- Préparation et export des folios.
- Préparation du récépissé de réponse.
- Export optionnel des données de réseau au format StaR-DT (*Bêta*).
- Finalisation des dossiers de réponse et envoi par mail.
- Sauvegarde des déclarations dans une couche de suivi.
- Journal de traitement et statistiques quotidiennes et mensuelles.
- Configuration du plugin adaptée à l'environnement de travail de chaque exploitant.
- Documentation utilisateur dédiée et mise à disposition de ressources.
