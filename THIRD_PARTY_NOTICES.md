# Licences et ressources tierces

DICT Gestion est développé par la Régie des Eaux DLVAgglo et distribué sous licence [GPL-2.0-or-later](LICENSE).

Le plugin intègre également des bibliothèques et des ressources provenant de projets et d'organismes tiers. Ces éléments restent soumis à leurs propres conditions de licence et de réutilisation. Leurs mentions de copyright et de licence d'origine doivent être conservées.

## pypdf

- **Version :** 6.1.1 (version relevée dans l'archive de référence).
- **Utilisation :** lecture, manipulation et génération de documents PDF.
- **Emplacement :** `vendor/pypdf/`.
- **Licence :** BSD-3-Clause.
- **Projet :** <https://github.com/py-pdf/pypdf>.
- **Licence d'origine :** [vendor/pypdf/LICENSE](vendor/pypdf/LICENSE).

Les droits d'auteur et les mentions de licence de la bibliothèque sont ceux indiqués dans sa distribution d'origine.

## StaR-DT — CNIG

Les ressources techniques du géostandard StaR-DT sont utilisées pour l'export et la validation des données de réseau au format GML.

- **Organisme :** Conseil national de l'information géolocalisée (CNIG).
- **Ressources :** schéma `StaRDT.xsd`, listes de valeurs `StaR-DT-codelists.zip` et catalogue local associé (`catalog.json`).
- **Emplacement :** `resources/stardt/`.
- **Source :** <https://github.com/cnigfr/StaR-DT>.
- **Révision source :** [`b1f6bb01ace790f7840f087df20e6928df419730`](https://github.com/cnigfr/StaR-DT/tree/b1f6bb01ace790f7840f087df20e6928df419730).
- **Documentation :** <https://cnig.gouv.fr/reseaux-a26348.html>.
- **Licence :** conditions de redistribution des fichiers sources à confirmer auprès du CNIG.

## Schémas GML et ISO/TS 19139

Les schémas XML nécessaires à la validation StaR-DT sont conservés localement pour permettre leur utilisation sans téléchargement systématique.

- **GML :** schémas sous les chemins `gml/3.2.1/` (le schéma principal déclare la version 3.2.2) et `gml/3.3/` (règles d'encodage étendues).
- **ISO/TS 19139:2007 :** schémas XML de métadonnées géographiques sous `iso/19139/20070417/`.
- **Emplacement :** `resources/stardt/schemas/schemas.opengis.net/`.
- **Source :** <https://schemas.opengis.net/>.
- **Conditions OGC :** [OGC Software Notice](https://www.ogc.org/about/legal-notices-term-and-conditions/) et [OGC Software License 1.0](https://www.ogc.org/about/policies/software-licenses/ogc-software-license-1-0/).

Les schémas GML comportent des mentions de copyright de l'Open Geospatial Consortium (OGC). Ces mentions sont à conserver. Les conditions exactes applicables aux schémas ISO doivent être vérifiées séparément ; leur hébergement sur le serveur OGC ne suffit pas à établir leur licence.

## Schémas XML et XLink — W3C

- **Organisme :** World Wide Web Consortium (W3C).
- **Ressources :** `xml.xsd` et `xlink.xsd`.
- **Emplacement :** `resources/stardt/schemas/www.w3.org/`.
- **Sources :** <https://www.w3.org/2001/xml.xsd> et <https://www.w3.org/1999/xlink.xsd>.
- **Conditions de réutilisation :** <https://www.w3.org/copyright/>.

Les mentions de droits et les conditions propres aux versions originales des schémas doivent être conservées et vérifiées avant redistribution.

## Formulaire CERFA n° 14435*04

- **Document :** récépissé de déclaration de projet de travaux et de déclaration d'intention de commencement de travaux (DT-DICT).
- **Utilisation :** modèle de récépissé de réponse.
- **Émetteur :** ministère chargé de l'écologie.
- **Emplacement :** `cerfa_template/cerfa_14435-04.pdf`.
- **Source officielle :** <https://entreprendre.service-public.gouv.fr/vosdroits/R23301>.
- **Référence de réutilisation :** [jeu de données des formulaires CERFA de Service Public](https://www.data.gouv.fr/datasets/formulaires-cerfa-de-service-public-gouv-fr), annoncé sous Licence Ouverte 2.0.

L'applicabilité de cette licence au PDF exact embarqué et la date de mise à jour du document restent à confirmer. Le formulaire ne relève pas automatiquement de la licence GPL du plugin.

---

Ce fichier identifie les principaux composants et ressources tierces embarqués. Il ne remplace ni les textes de licence d'origine, ni les éventuelles autorisations nécessaires à leur redistribution.
