# Historique des versions

## Non publiée

- Carte : le graphique des puissances a une échelle (lignes de repère en W ou kW) et indique l'heure de début et de fin.
- **Puissance souscrite au contrat** disponible en mode historique, déduite de l'intensité souscrite (`isous`) : la jauge et la ligne d'utilisation de la carte fonctionnent aussi dans ce mode.
- Carte : la puissance apparente est retrouvée même quand les entités n'ont pas leur identifiant par défaut et que les capteurs par phase sont activés (elle affichait « — »).
- Carte, affichage tuiles : l'utilisation de la puissance souscrite est indiquée sous la puissance soutirée (par phase sur un compteur triphasé), avec la même signalisation des dépassements que la jauge.
- Carte : affiche la puissance soutirée mesurée lorsqu'elle est disponible, et ne répète plus le coefficient 0,95 dans les tuiles : l'origine de la valeur est indiquée une fois, en pied de carte. L'aiguille de la jauge suit la puissance apparente rapportée à l'abonnement.
- Carte : les jauges occupent toute la largeur de leur tuile, avec les textes en dessous, pour rester lisibles sur deux colonnes ; le texte orange est assombri pour rester lisible en thème clair.
- Carte, compteurs triphasés : le dépassement signalé par la jauge de soutirage est celui de la phase la plus chargée, et un anneau numéroté par phase montre la charge de chacune.
- Carte : la jauge de soutirage est graduée d'après la puissance souscrite (jusqu'à 150 %) au lieu d'un maximum fixe de 6 000 W, avec un repère, une zone de dépassement toléré jusqu'à 130 % et une zone de coupure possible au-delà.

## 0.0.6 — 2026-12-18

- **Carte – index tarifaires** : les index sont désormais détectés quel que soit le contrat (Base, HP/HC, Tempo, Zen Flex…) et indépendamment du nom des entités. Chaque capteur d'index expose son numéro dans l'attribut `tariff_index`, utilisé par la carte pour retrouver le bon capteur.
- **Puissance soutirée mesurée** (W) : nouveau capteur calculé à partir de la progression de l'index d'énergie active sur une fenêtre glissante de deux minutes. Il complète la puissance estimée (`VA × 0,95`) et reflète l'énergie réellement comptabilisée par le compteur. Il s'agit d'une moyenne sur la fenêtre, pas d'une mesure instantanée ; sa résolution est de 30 W et il est indisponible pendant les deux premières minutes après le démarrage.
- **Facteur de puissance** : nouveau capteur calculé en comparant la puissance active mesurée à la puissance apparente moyenne sur la même fenêtre. Il représente le facteur de puissance réel (harmoniques incluses), et non le seul cosinus phi.

## 0.0.5 — 2026-12-18

- **Utilisation de la puissance souscrite** (%) sur les compteurs triphasés : charge de la phase la plus chargée par rapport à sa part de l'abonnement, avec la zone (normale, dépassement toléré jusqu'à 130 %, coupure possible au-delà). Activé par défaut.
- **Déséquilibre entre phases** (%) sur les compteurs triphasés : écart maximal d'une phase à la moyenne, calculé sur la puissance apparente, ou sur l'intensité en mode historique (attribut `basis`). Activé par défaut.
- **Capteurs par phase** sur les compteurs triphasés : puissance apparente, intensité et tension de chaque phase, selon ce que le compteur transmet (intensité seule en mode historique). Ils sont créés désactivés : les activer dans les paramètres de l'entité pour suivre l'équilibre des phases.
- **Compteurs triphasés** : la puissance apparente, la puissance soutirée estimée, l'intensité et la tension couvrent désormais les trois phases (somme des puissances, intensité de la phase la plus chargée, tension moyenne) au lieu de la seule phase 1. Rien ne change pour un compteur monophasé.
- **Diagnostics** téléchargeables depuis le menu de l'intégration, avec les données REST et MQTT reçues ; mots de passe, adresses réseau et numéro du compteur masqués.
- **Reconfigurer** : l'adresse, les identifiants REST et le topic MQTT peuvent être modifiés sans supprimer l'intégration ; les entités et leur historique sont conservés.
- Un capteur d'index est créé par période du contrat (un seul en Base) au lieu de quatre au minimum. Les capteurs d'index inutilisés déjà créés apparaissent comme « non fournis » : ils peuvent être supprimés depuis les paramètres de l'entité.
- Carte : l'adresse de la ressource Lovelace comporte la version de la carte, pour que les navigateurs et l'application compagnon chargent la nouvelle carte après une mise à jour au lieu de garder l'ancienne en cache.
- Prévisualisation de l'historique : tous les index sont pris en compte, au-delà des six premiers (contrats personnalisés jusqu'à dix index).
- Fusion de l'historique : l'écriture (`confirm_write: true`) échouait sur les versions récentes de Home Assistant (« Statistics metadata must specify mean_type »), après avoir déjà décalé les sommes existantes. L'historique est désormais importé avant tout décalage.
- Fusion de l'historique pour **tous les contrats** (Base, HP/HC, Tempo…) : les séries sont associées aux index d'après les périodes du contrat (`/rest/teleinfo/periods`). Seul Zen Flex était reconnu. Les jours enregistrés sous un autre contrat sont ignorés.
- Fusion de l'historique : les libellés accentués (« sobriété ») sont reconnus ; seuls les anciens libellés « pointe » l'étaient.
- **Énergie soutirée aujourd'hui** fonctionne quel que soit le nombre d'index du contrat (Base, HP/HC, EJP, Zen…) ; elle restait indisponible avec moins de 4 index.
- Un changement du nombre d'index (changement de contrat) repart d'une nouvelle référence au lieu de compter le saut d'index comme une consommation.
- Les capteurs d'énergie du jour utilisent la classe d'état `total_increasing` : la remise à zéro de minuit n'est plus enregistrée comme une énergie négative dans les statistiques long terme.
- Après un redémarrage à cheval sur minuit, la consommation de la veille n'est plus attribuée au jour courant.
- Le changement de jour suit le fuseau horaire de Home Assistant et non celui du système (conteneurs en UTC).
- Les messages MQTT JSON qui ne sont pas des objets sont ignorés au lieu de provoquer des erreurs.
- Déclaration de `mqtt` dans `after_dependencies` du manifeste.
- Ajout d'une suite de tests (`pytest-homeassistant`) et de son exécution en intégration continue.

## 0.0.1 — 2026-10-13

- Première version destinée à publication.
- Conservation des capteurs REST et MQTT de la version 1.0.45.
- Conservation de la fusion native injection/soutirage et de sa prévisualisation.
- Retrait des deux services redondants `import_history` et `merge_native_consumption_history`.
- Ajout de la documentation d'installation et des avertissements sur Recorder.
- Nettoyage des caches Python et des fichiers de développement.
