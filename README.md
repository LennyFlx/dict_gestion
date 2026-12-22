<div align="center">

<img src="resources/images/icon.png" alt="Logo DICT Gestion" width="120">

# DICT Gestion

**Plugin QGIS de gestion et de traitement des déclarations DT/DICT**

De la réception d'une déclaration à l'envoi du dossier de réponse, directement dans QGIS.

![Version](https://img.shields.io/github/v/release/LennyFlx/dict_gestion)
![QGIS](https://img.shields.io/badge/QGIS-589632?logo=qgis&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
[![Documentation](https://img.shields.io/badge/documentation-en_ligne-0078D4?logo=readthedocs&logoColor=white)](https://lennyflx.github.io/dict_gestion_docs/)
![Licence](https://img.shields.io/badge/licence-GPL--2.0--or--later-blue)

[Documentation utilisateur](https://lennyflx.github.io/dict_gestion_docs/) · [Téléchargement](../../releases) · [Signaler un problème](../../issues)

</div>

---

## Présentation

**DICT Gestion** est une extension QGIS libre et open source développée par la Régie des Eaux DLVAgglo pour accompagner les exploitants de réseaux dans le traitement des déclarations de travaux : DT, DICT, ATU et déclarations conjointes DT-DICT.

Le plugin centralise les différentes étapes de préparation d'une réponse au sein d'une même interface, en s'appuyant sur les données géographiques, les projets cartographiques et les outils de mise en page de QGIS.

Son objectif est de simplifier les opérations quotidiennes, de limiter les tâches répétitives et de faciliter la constitution de dossiers de réponse homogènes et traçables.

<!-- Ajouter ici une capture de l'interface principale après avoir créé le fichier :
<div align="center">
  <img src="assets/screenshots/interface.png" alt="Interface principale de DICT Gestion" width="900">
</div>
-->

## Fonctionnalités

| Fonctionnalité | Description |
| :--- | :--- |
| Gestion des déclarations | Chargement des déclarations et récupération des informations nécessaires à leur traitement. |
| Analyse cartographique | Consultation de l'emprise des travaux et analyse des réseaux concernés dans QGIS. |
| Production de plans | Préparation et export des folios cartographiques à partir de gabarits configurables. |
| Récépissés | Préparation du récépissé de réponse et renseignement automatique de certaines informations. |
| Export StaR-DT (en Bêta) | Production de données au format GML StaR-DT à partir des couches et correspondances configurées. Fonctionnalité optionnelle. |
| Finalisation | Constitution du dossier de réponse et regroupement des pièces nécessaires. |
| Envoi par mail | Transmission du dossier de réponse depuis le plugin, selon la configuration de messagerie. |
| Suivi des déclarations | Sauvegarde des déclarations traitées dans une couche de suivi configurée. |
| Journal et statistiques | Consultation du journal et des indicateurs de traitement. |
| Configuration | Adaptation du plugin aux données, gabarits et méthodes de travail de l'exploitant. |

## Installation

### Prérequis

- QGIS 3.44 ou QGIS 4.x.
- Un projet QGIS et des données de réseau adaptés à votre activité.
- Une configuration initiale du plugin selon votre environnement de travail.

### Installation depuis une archive ZIP

1. Télécharger l'archive du plugin depuis la page des [versions publiées](../../releases).
2. Ouvrir QGIS.
3. Accéder au menu **Extensions > Installer/Gérer les extensions**.
4. Sélectionner **Installer depuis un ZIP**.
5. Sélectionner l'archive téléchargée et installer l'extension.
6. Configurer DICT Gestion avant son premier traitement.

## Documentation

La documentation utilisateur est disponible sur un site dédié et accompagne la prise en main du plugin, de son installation à la finalisation d'une déclaration.

**[Consulter la documentation de DICT Gestion](https://lennyflx.github.io/dict_gestion_docs/)**

Vous y retrouverez notamment :

- L'installation et la découverte de l'interface ;
- Le traitement d'une déclaration ;
- La préparation des folios et les exports ;
- Le récépissé et la finalisation du dossier ;
- La sauvegarde des déclarations et l'envoi par mail ;
- Le dépannage et les ressources nécessaires à la configuration.

Le code source de la documentation est maintenu dans un [dépôt indépendant](https://github.com/LennyFlx/dict_gestion_docs).

## État du projet

DICT Gestion est actuellement en phase de stabilisation, avec une première publication en version **0.9.0**.

Cette version vise à permettre la prise en main du plugin et à recueillir les retours des utilisateurs avant la publication de la version 1.0.0. Certaines fonctionnalités ou modalités de configuration peuvent encore évoluer.

## Développement

DICT Gestion s'appuie principalement sur les technologies suivantes :

- **Python** — logique applicative et traitements métier ;
- **PyQGIS** — interaction avec les données et les outils cartographiques de QGIS ;
- **Qt** — interface graphique du plugin.

## Contributions et assistance

Les retours d'expérience, suggestions d'amélioration et signalements d'anomalies sont les bienvenus.

Pour signaler un problème, ouvrir une [issue](https://github.com/LennyFlx/dict_gestion/issues/new) en précisant, dans la mesure du possible :

- La version de DICT Gestion et de QGIS utilisée ;
- Le comportement rencontré et le comportement attendu ;
- Les étapes permettant de reproduire le problème ;
- Les éventuels messages d'erreur ou captures d'écran anonymisées.

Pour proposer une modification du code, ouvrir de préférence une issue afin de discuter de l'évolution avant de soumettre une pull request.

## Crédits

DICT Gestion est développé au sein de la Régie des Eaux DLVAgglo.

### Développement

- **[Lenny Felix](https://github.com/LennyFlx)** — Conception et développement du plugin.

### Contributions

- **Angela Tiziana LAVORE** — Expertise métier, tests et retours utilisateurs
- **Jérôme KEREBEL** — Expertise métier et validation fonctionnelle

---

*Projet initialement inspiré du [plugin DT/DICT d'Oslandia](https://gitlab.com/Oslandia/qgis/DICT).*

## Licence

DICT Gestion est distribué sous licence
[GNU General Public License v2.0 ou ultérieure](LICENSE)  
(GPL-2.0-or-later).  

Copyright © 2026 DLVAgglo.

Les licences et mentions relatives aux composants
et ressources tierces sont disponibles dans le fichier
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

<div align="center">

<img src="resources/images/logo_regie_dlva.jpg" alt="Régie des Eaux DLVAgglo" width="220">

**Développé par la Régie des Eaux DLVAgglo**

Durance Luberon Verdon Agglomération

</div>

