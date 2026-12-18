# 📊 WiFiTIC

[![Release](https://img.shields.io/github/v/release/AuroreVgn/wifiTIC?label=release&style=flat-square)](https://github.com/AuroreVgn/wifiTIC/releases)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-brightgreen?style=flat-square)](LICENSE)
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5?style=flat-square)](https://www.hacs.xyz/)
[![Maintainer](https://img.shields.io/badge/maintainer-%40AuroreVgn-0078D7?style=flat-square)](https://github.com/AuroreVgn)
[![Ko--fi](https://img.shields.io/badge/Ko--fi-Soutenir-FF5E5B?logo=kofi&logoColor=white&style=flat-square)](https://ko-fi.com/aurorevgn)

Intégration personnalisée **Home Assistant** pour les compteurs **Linky** équipés du module **[WiFiTIC de Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html)** : suivi de la consommation, de l'injection réseau, des index tarifaires et de l'historique REST.

> [!IMPORTANT]
> Projet communautaire non officiel, indépendant de [Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html) et d'Enedis. Les index d'injection correspondent à l'export réseau et non à la production solaire totale.

## 🏠 Mes projets Home Assistant

[Découvrir mes projets Home Assistant](https://erra.me)

## ☕ Soutenir le projet

Si cette intégration vous est utile et que vous souhaitez soutenir son développement et sa maintenance :

<p>
  <a href="https://ko-fi.com/aurorevgn">
    <img src="https://storage.ko-fi.com/cdn/kofi4.png?v=3"
         alt="Support me on Ko-fi"
         height="45">
  </a>
</p>

## 📑 Sommaire

- [✨ Fonctionnalités](#toc-section-1)
- [⚠️ Avertissement et responsabilité](#toc-section-2)
- [📦 Installation](#toc-section-3)
- [⚙️ Configuration](#toc-section-4)
- [📊 Entités créées](#toc-section-5)
- [🕰️ Importation de l'historique énergétique](#toc-section-6)
- [🧩 Carte Lovelace intégrée](#toc-section-7)
- [ℹ️ Fonctionnement et limites](#toc-section-8)
- [🤝 Signaler un problème](#toc-section-9)
- [📄 Licence](#toc-section-10)

<a name="toc-section-1"></a>

## ✨ Fonctionnalités

- Configuration depuis l'interface Home Assistant, sans capteurs YAML à créer manuellement.
- **MQTT en temps réel** : puissance apparente soutirée, puissance soutirée estimée, intensité, tension, puissance injectée, index de consommation et d'injection, période tarifaire et informations fournisseur.
- **REST local** : nom du contrat, libellés des périodes tarifaires, informations du compteur et diagnostics de transmission TIC.
- **Index dynamiques** : récupération des libellés de périodes depuis le module ; prise en charge des contrats à plusieurs périodes, notamment **EDF Zen Flex** (code contrat `11`), **Tempo** et des contrats personnalisés.
- Pour **Zen Flex**, adaptation des libellés « pointe » en « sobriété » dans les index.
- **Huit relais Linky R1 à R8**, exposés comme capteurs binaires de diagnostic, désactivés par défaut.
- **Énergie soutirée et injectée aujourd'hui**, calculée à partir des variations d'index MQTT, avec restauration d'état après redémarrage.
- **Historique REST** : prévisualisation, puis fusion contrôlée des historiques de soutirage et d'injection avec les statistiques natives du tableau de bord Énergie.
- **Bouton d'actualisation REST**, diagnostics des trames valides et des erreurs CRC.
- Interface traduite en **français et anglais**.
- **Carte Lovelace WiFiTIC Energy Card incluse dans l'intégration** : installation et mises à jour conjointes, sans plugin HACS supplémentaire.

Les données du compteur sont lues à travers le module **[WiFiTIC de Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html)** ; l'intégration ne nécessite pas de connexion à un compte Enedis ou EDF.

<a name="toc-section-2"></a>

## ⚠️ Avertissement et responsabilité

L'installation physique du **[module WiFiTIC de Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html)** sur un compteur Linky peut présenter des risques électriques. Elle doit être réalisée **dans le respect des instructions du fabricant, des règles de sécurité applicables et des prescriptions du gestionnaire de réseau**, par une personne habilitée ou un professionnel qualifié lorsque cela est nécessaire.

**L'autrice de cette intégration décline toute responsabilité, dans les limites autorisées par la loi, pour les dommages matériels ou corporels, les dysfonctionnements, les pertes de données ou les conséquences d'une installation, d'un raccordement ou d'une utilisation incorrecte du module WiFiTIC.**

Cette intégration est fournie **« en l'état »**, sans garantie de fonctionnement ni de compatibilité avec toutes les installations. Elle n'est ni un guide de câblage ni une validation de la sécurité de l'installation électrique.

> [!CAUTION]
> Ne jamais intervenir sur des parties sous tension, ouvrir un compartiment scellé ou modifier le compteur Linky. En cas de doute sur le raccordement, faire appel à un professionnel qualifié et consulter la documentation officielle de Cartelectronic.

<a name="toc-section-3"></a>

## 📦 Installation

### Option A — Marketplace (anciennement HACS ; Home Assistant >= 2026.11)

1. Ouvrez **Paramètres → Marketplace**.
2. Recherchez **WiFiTIC** dans le catalogue.
3. Ouvrez la fiche de l'intégration et choisissez **Installer**.
4. Suivez les indications affichées par Home Assistant. Redémarrez uniquement si cela vous est demandé.
5. Ajoutez ensuite l'intégration depuis **Paramètres → Appareils et services → Ajouter une intégration → WiFiTIC**.

### Option B — HACS classique

Sur Home Assistant 2026.10 et versions antérieures, retrouvez **WiFiTIC** directement dans le catalogue HACS, sans ajouter de dépôt personnalisé.

[![Ouvrir le dépôt dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?category=integration&repository=wifiTIC&owner=AuroreVgn)

Ou depuis HACS :

1. Ouvrez **HACS → Intégrations**.
2. Recherchez **WiFiTIC**.
3. Sélectionnez l'intégration et choisissez **Télécharger**.
4. Redémarrez Home Assistant si nécessaire, puis ajoutez l'intégration depuis **Paramètres → Appareils et services**.

### Option C — Installation manuelle

1. Téléchargez l'archive de la [dernière release](https://github.com/AuroreVgn/wifiTIC/releases/latest).
2. Dans le répertoire contenant `configuration.yaml`, créez si nécessaire `custom_components`.
3. Placez le contenu du composant dans `/config/custom_components/wifitic`.
4. Redémarrez Home Assistant, puis ajoutez l'intégration depuis **Paramètres → Appareils et services**.

<a name="toc-section-4"></a>

## ⚙️ Configuration

L'intégration associe **MQTT** (mesures en temps réel) et **REST** (informations du module, contrat, diagnostics et historiques).

```text
Compteur Linky ── téléinformation TIC ──► WiFiTIC
                                          │
                           ┌──────────────┴──────────────┐
                           │                             │
                          MQTT                          REST
                           │                             │
                   Broker MQTT                    API HTTP locale
                           │                             │
                           └───────────┬─────────────────┘
                                       ▼
                              Home Assistant
```

### 1. Configurer le broker MQTT dans Home Assistant

Home Assistant et le **[module WiFiTIC de Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html)** doivent se connecter au **même broker MQTT**. Le broker reçoit les messages du module ; l'intégration MQTT officielle de Home Assistant permet ensuite à WiFiTIC de s'abonner à ces messages.

#### A. Installer Mosquitto broker (Home Assistant OS)

1. Dans Home Assistant, ouvrir **Paramètres → Modules complémentaires** (ou **Paramètres → Applications**, selon la version).
2. Ouvrir la boutique des modules complémentaires, rechercher **Mosquitto broker** et l'installer.
3. Dans la page du module, activer **Démarrer au démarrage** et, si souhaité, **Watchdog**.
4. Démarrer **Mosquitto broker**.
5. Ouvrir l'onglet **Journal** et vérifier l'absence d'erreur au démarrage.

> [!NOTE]
> Sur Home Assistant Container ou Core, le magasin de modules complémentaires n'est pas disponible. Il faut utiliser un broker Mosquitto externe, par exemple sur un autre hôte ou conteneur Docker, puis configurer l'intégration MQTT avec son adresse.

#### B. Créer un utilisateur MQTT

1. Aller dans **Paramètres → Personnes → Utilisateurs** (ou l'écran de gestion des utilisateurs de votre version).
2. Créer un utilisateur dédié, par exemple `mqtt_wifitic`, avec un **mot de passe fort**.
3. Utiliser ces identifiants dans la configuration MQTT du **module WiFiTIC**.
4. Vérifier que Mosquitto accepte bien les connexions de cet utilisateur.

Le broker Mosquitto fourni par Home Assistant peut utiliser les comptes Home Assistant pour l'authentification. Il est aussi possible de définir des comptes supplémentaires dans la configuration du module complémentaire, selon son mode d'authentification. **Ne pas publier le mot de passe dans une issue GitHub ou dans des captures d'écran.**

#### C. Configurer l'intégration MQTT officielle

1. Aller dans **Paramètres → Appareils et services → Ajouter une intégration**.
2. Rechercher **MQTT** et sélectionner l'intégration officielle.
3. Avec le module complémentaire Mosquitto, Home Assistant peut détecter automatiquement le broker ; accepter la découverte si elle correspond au bon broker.
4. Sinon, renseigner l'**hôte**, le **port** (généralement `1883` sans TLS), l'**identifiant** et le **mot de passe** du broker.
5. Vérifier que l'intégration MQTT apparaît **configurée et connectée**.

L'adresse du broker à saisir dans **WiFiTIC** est une adresse **joignable depuis le module physique** sur le réseau local. Ce n'est pas forcément l'adresse utilisée en interne par Home Assistant.

#### D. Vérifier l'accès réseau

- Le port TCP **1883** doit être accessible du module WiFiTIC vers le broker pour une connexion MQTT non chiffrée.
- Si un pare-feu ou un VLAN sépare les appareils, autoriser cette connexion.
- Ne **pas** exposer le port 1883 sur Internet.
- Le protocole et le port doivent correspondre : `mqtt://` pour une connexion classique, `mqtts://` uniquement si TLS est effectivement configuré.

**Aucun capteur MQTT YAML ni MQTT Discovery n'est nécessaire** : l'intégration WiFiTIC crée elle-même les entités.

### 2. Configurer MQTT sur le module WiFiTIC

Ouvrir l'interface Web du **[WiFiTIC de Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html)**, puis **CONFIGURATION → MQTT**. Les champs ci-dessous correspondent à l'interface du module.

| Champ affiché dans WiFiTIC | Valeur / rôle |
| --- | --- |
| **Activation** | Activer MQTT |
| **Serveur MQTT** | URL du broker, sous la forme `mqtt://ADRESSE_IP_DU_BROKER` (et non une simple IP) |
| **Authentification** | Activer si le broker exige un utilisateur et un mot de passe |
| **Identifiant** | Compte MQTT dédié, par exemple `mqtt_wifitic` |
| **Mot de passe** | Mot de passe du compte MQTT |
| **QoS** | `QoS 0` dans la configuration illustrée ; laisser cette valeur pour commencer |
| **Topic Racine MQTT** | `wifitic` dans le champ |
| **Ajout du sous-élément racine '/'** | **Coché** dans la configuration illustrée |
| **ENREGISTRER** | Enregistrer les paramètres sur le module |
| **DISCOVERY** | Fonction distincte de l'intégration personnalisée WiFiTIC ; ne pas l'activer pour créer des entités en double |

Exemple **anonymisé**, reproduisant les réglages de l'interface :

```text
Activation                     : Activée
Serveur MQTT                   : mqtt://192.168.1.100
Authentification               : Activée
Identifiant                    : mqtt_wifitic
Mot de passe                   : ********
QoS                            : QoS 0
Topic Racine MQTT              : wifitic
Ajout du sous-élément racine / : Coché
```

L'adresse `192.168.1.100` est **fictive** : la remplacer par l'adresse locale réelle du broker Mosquitto. Les identifiants sont des exemples et ne correspondent pas à ceux de la capture.

> [!IMPORTANT]
> **Ne pas saisir `/wifitic` dans le champ « Topic Racine MQTT » si l'option « Ajout du sous-élément racine '/' » est cochée.** Avec le champ `wifitic` et cette case cochée, le module publie sous la racine `/wifitic`, attendue par défaut par l'intégration Home Assistant. Si vous décochez la case, vérifiez les sujets réellement publiés et adaptez le sujet racine dans l'intégration.

Après avoir cliqué sur **ENREGISTRER**, vérifier l'indicateur d'état de connexion MQTT en haut à droite du panneau. Un indicateur positif est utile, mais **la réception des messages dans Home Assistant reste la vérification déterminante**.

Si le module propose **DISCOVERY**, ce mécanisme est destiné à la découverte automatique MQTT. Il n'est **pas nécessaire** pour l'intégration personnalisée `wifiTIC`, qui gère ses propres entités. Éviter de déclencher une découverte supplémentaire si vous ne souhaitez pas de doublons.

### 3. Vérifier les publications MQTT

Dans **Paramètres → Appareils et services → MQTT → Configurer → Écouter un sujet**, écouter :

```text
/wifitic/#
```

Les deux sujets attendus par le code, pour un sujet racine `/wifitic`, sont :

| Sujet | Contenu |
| --- | --- |
| `/wifitic/teleinfo` | Message JSON contenant les mesures, index, tarifs et relais |
| `/wifitic/online` | Disponibilité du module (`true`, `1`, `online`, `on` pour l'état en ligne) |

Exemple **simplifié** de message sur `/wifitic/teleinfo` :

```json
{
  "consumption": {
    "phases": [{"app": 1189, "iinst": 5}],
    "runningPeriod": "Heures pleines jour normal",
    "counters": [{"value": 37327777}, {"value": 23593133}],
    "relay": {"r1": false, "r2": false}
  },
  "production": {"counter": 8979143, "pprod": 0},
  "counter": {"state": "ok", "contract": 11, "psous": 9, "pcoup": 9,
              "phases": [{"voltage": 230}]}
}
```

La structure exacte et le nombre d'index dépendent des informations envoyées par le compteur.

Si aucun message n'arrive, vérifier **l'adresse du broker**, les identifiants, la connexion réseau, la publication MQTT du module et surtout le **slash initial** du sujet.

### 4. Ajouter l'intégration WiFiTIC

Dans **Paramètres → Appareils et services → Ajouter une intégration → WiFiTIC**, renseigner :

| Champ | Description |
| --- | --- |
| Hôte | IP ou nom d'hôte du module WiFiTIC (API REST locale en HTTP) |
| Utilisateur | Identifiant REST si une authentification est configurée |
| Mot de passe | Mot de passe REST correspondant |
| Sujet MQTT racine | `/wifitic` par défaut ; doit correspondre exactement au topic configuré sur le module |

L'assistant teste l'API `/rest/teleinfo` et identifie le compteur pour éviter les doublons. Les identifiants REST ne sont **pas nécessairement** ceux du broker MQTT.

Pour changer plus tard l'adresse, les identifiants ou le topic MQTT, utiliser **Reconfigurer** dans le menu de l'intégration : les entités et leur historique sont conservés. Le module doit rester relié au même compteur.

L'intégration attend l'arrivée des données MQTT et retente son abonnement si MQTT n'est pas encore disponible. Les données REST restent accessibles indépendamment.

### 5. Actualisation et historique

Les informations REST sont actualisées automatiquement **toutes les 5 minutes** ; les données MQTT sont reçues dès leur publication. Les compteurs de diagnostic CRC sont désactivés par défaut.

Pour l'importation des données historiques, consulter la rubrique **🕰️ Importation de l'historique énergétique** plus bas.

<a name="toc-section-5"></a>

## 📊 Entités créées

### Consommation et injection

| Capteur | Source | Unité / particularité |
| --- | --- | --- |
| Puissance apparente soutirée | MQTT `consumption.phases[].app` (ou `consumption.papp_g`) | VA ; triphasé : somme des phases |
| Puissance soutirée du réseau (estimée) | MQTT, calcul à partir de la puissance apparente | W ; facteur estimé **0,95** |
| Puissance soutirée du réseau (mesurée) | MQTT, variation de l'index d'énergie sur 2 minutes | W ; précision 30 W |
| Facteur de puissance | Puissance mesurée / puissance apparente moyenne sur 2 minutes | Rapport entre 0 et 1 |
| Intensité instantanée | MQTT `consumption.phases[].iinst` | A ; triphasé : phase la plus chargée |
| Tension réseau | MQTT `counter.phases[].voltage` | V ; triphasé : moyenne des phases (mode standard uniquement) |
| Puissance injectée sur le réseau | MQTT `production.pprod` | W |
| Index énergie injectée au réseau | MQTT `production.counter` | Wh, cumul croissant |
| Index énergie soutirée – *nom de période* | MQTT `consumption.counters[n].value` | Wh, un capteur par index |
| Énergie soutirée aujourd'hui | Variations des index MQTT | Wh, remise à zéro quotidienne |
| Énergie injectée aujourd'hui | Variations de l'index d'injection MQTT | Wh, remise à zéro quotidienne |

Le compteur ne transmet pas de puissance active instantanée, seulement la puissance apparente (VA). Deux capteurs donnent donc la puissance soutirée en watts :

- **estimée** : `VA × 0,95`, mise à jour à chaque trame, mais le facteur 0,95 est une hypothèse, souvent optimiste ;
- **mesurée** : déduite de la progression de l'index d'énergie (l'énergie active facturée) sur les 2 dernières minutes. C'est une vraie mesure, mais une moyenne : elle réagit plus lentement, et l'index avançant par pas de 1 Wh, sa précision est de 30 W. Elle est indisponible pendant les 2 premières minutes après un démarrage.

Le **facteur de puissance** compare cette puissance mesurée à la puissance apparente moyenne sur la même période. Proche de 1, la consommation est surtout résistive (chauffage, eau chaude) ; plus bas, moteurs et électronique pèsent davantage. Les deux capteurs d'énergie quotidienne restaurent leur état après redémarrage et gèrent le changement de jour.

Les index cumulés sont compatibles avec les statistiques longue durée de Home Assistant (`device_class: energy`, `state_class: total_increasing`). Ils sont utilisables dans le tableau de bord **Énergie**.

### Compteurs triphasés

Sur un compteur triphasé (`counter.type` = 2), les capteurs ci-dessus couvrent **les trois phases** et portent un attribut `phase_aggregation` (`sum`, `max` ou `mean`) qui indique comment les phases sont combinées :

- **Puissance apparente** : somme des trois phases, ou total transmis par le compteur (`papp_g`) en mode historique, qui ne fournit pas la puissance par phase.
- **Intensité** : intensité de la **phase la plus chargée**. C'est elle qui atteint en premier la limite de la phase et fait déclencher le disjoncteur. Une moyenne masquerait une phase surchargée.
- **Tension** : moyenne des trois phases.

Pour un compteur monophasé, ces valeurs sont celles de l'unique phase.

L'intégration ajoute aussi, pour les compteurs triphasés uniquement :

| Capteur | Source | Particularité |
| --- | --- | --- |
| Déséquilibre entre phases | Calcul | %, écart maximal d'une phase à la moyenne ; activé par défaut |
| Utilisation de la puissance souscrite | Calcul | %, phase la plus chargée par rapport à sa part de l'abonnement ; activé par défaut |
| Puissance apparente phase 1 à 3 | MQTT `consumption.phases[n].app` | VA ; mode standard uniquement ; désactivés par défaut |
| Intensité phase 1 à 3 | MQTT `consumption.phases[n].iinst` | A ; désactivés par défaut |
| Tension phase 1 à 3 | MQTT `counter.phases[n].voltage` | V ; mode standard uniquement ; désactivés par défaut |

Le **déséquilibre** est calculé sur la puissance apparente par phase quand le compteur la transmet (mode standard), sinon sur l'intensité (mode historique), ce qu'indique l'attribut `basis`. L'intensité étant transmise en ampères entiers, ce calcul est grossier à faible charge : 2 A contre 3 A donne déjà un écart important.

L'**utilisation de la puissance souscrite** compare la phase la plus chargée à sa part de l'abonnement (le tiers de la puissance souscrite : 3 kVA par phase pour 9 kVA), car le compteur surveille chaque phase séparément. Une seule phase surchargée suffit donc à provoquer une coupure, même si le total reste sous l'abonnement. Ses attributs indiquent la phase concernée (`phase`), l'utilisation de chaque phase (`phases_usage`) et la zone (`zone`) :

- `normal` : jusqu'à 100 % ;
- `tolerated` : de 100 à 130 %, dépassement que le compteur tolère sans couper ;
- `cut_possible` : au-delà de 130 %, le compteur peut couper, d'autant plus vite que le dépassement est important.

En mode historique, faute de puissance par phase, le calcul utilise l'intensité de la phase et l'intensité souscrite (attribut `basis`).

Les capteurs par phase sont **désactivés par défaut** car ils sont mis à jour environ chaque seconde : les activer dans **Paramètres → Appareils et services → WiFiTIC → Entités** pour suivre l'équilibre des phases.

### Contrat et période courante

| Capteur | Source | Rôle |
| --- | --- | --- |
| Période tarifaire | MQTT `consumption.runningPeriod` | Période active remontée par le compteur |
| Contrat électrique | REST `/rest/teleinfo` | Nom du contrat déterminé à partir des informations du compteur |
| État de la téléinformation | MQTT `counter.state` | État du compteur |
| Puissance souscrite au contrat | MQTT `counter.psous` | Valeur en kVA ; en mode historique, déduite de l'intensité souscrite `isous` (30 A → 6 kVA en monophasé, 15 A par phase → 9 kVA en triphasé) |
| Seuil de coupure Linky | MQTT `counter.pcoup` | Valeur en kVA |
| Profil tarifaire fournisseur aujourd'hui | MQTT `consumption.currentDaySupplier` (TIC `NJOURF`) | Code fournisseur du jour |
| Profil tarifaire fournisseur demain | MQTT `consumption.nextDaySupplier` (TIC `NJOURF+1`) | Code fournisseur du lendemain |

Les libellés des index tarifaires sont récupérés via **REST `/rest/teleinfo/periods`**. Pour **EDF Zen Flex** (code contrat `11`), les libellés « pointe » sont présentés comme « sobriété ». Les périodes HC/HP disposent d'icônes adaptées.

Les profils fournisseur sont exposés sous leur **code brut** : ils ne constituent pas une prévision de prix du kWh.

### Diagnostics

| Entité | Type | Particularité |
| --- | --- | --- |
| Trames TIC valides | Capteur REST | Diagnostic, désactivé par défaut |
| Erreurs de transmission TIC (CRC) | Capteur REST | Diagnostic, désactivé par défaut |
| Relais 1 à 8 | Huit capteurs binaires MQTT | Diagnostic, désactivés par défaut |
| Actualiser les données REST | Bouton | Actualisation manuelle du coordinateur REST |

Les relais lisent `consumption.relay.r1` à `r8`. Leur état est informatif : le bouton d'actualisation ne commande pas les relais.

### Diagnostics à joindre à un signalement

Le menu de l'intégration propose **Télécharger les diagnostics** : un fichier avec les données REST et MQTT reçues, utile pour signaler un problème. Les mots de passe (API REST et broker MQTT), les adresses réseau et le numéro du compteur y sont masqués.

### Provenance des données

| API / sujet | Utilisation |
| --- | --- |
| `/wifitic/teleinfo` | Puissances, mesures, index, tarifs, relais |
| `/wifitic/online` | Disponibilité du module |
| `/rest/teleinfo` | Informations générales du compteur et contrat |
| `/rest/teleinfo/periods` | Libellés des périodes tarifaires |
| `/rest/teleinfo/jour` | Données journalières REST consultées par l'intégration |
| `/rest/debug/teleinfo` | Trames TIC valides et erreurs CRC |
| `/rest/configuration` et `/rest/configuration/MQTT` | Informations de configuration |
| `/rest/data/{year}/{day}` | Historique énergétique |

Les API REST sont locales au module **[WiFiTIC de Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html)**.

### Documentation de l'API REST (Swagger)

Cartelectronic met à disposition une **documentation Swagger de l'API WiFiTIC**, consultable en ligne : **[Swagger WiFiTIC — version 1.4.1](https://cartelectronic-cloud.fr:8005/wifiTIC/1.4.1)**.

Cette documentation permet de consulter les points d'accès et les modèles de données de l'API. La version indiquée dans le lien est **1.4.1** ; les fonctionnalités effectivement disponibles peuvent varier selon le firmware installé sur le module.


<a name="toc-section-6"></a>

## 🕰️ Importation de l'historique énergétique

L'intégration peut compléter les **statistiques natives MQTT** de Home Assistant avec les données historiques REST antérieures à la mise en service de l'intégration. Elle traite l'**injection** et le **soutirage**, y compris les index de consommation par période.

### 1. Sauvegarder Home Assistant

Avant toute modification, réaliser une **sauvegarde incluant Recorder**. La fusion modifie les statistiques longue durée et ne constitue pas une simple mise à jour d'entité.

### 2. Prévisualiser l'historique REST

Dans **Outils de développement → Actions**, sélectionner `wifitic.preview_history` et fournir une plage de dates :

```yaml
action: wifitic.preview_history
data:
  start_date: "2026-10-05"
  end_date: "2026-10-08"
```

Cette action n'écrit pas dans Recorder.

### 3. Simuler la fusion avec les statistiques natives

```yaml
action: wifitic.merge_native_energy_history
data:
  start_date: "2026-10-05"
  end_date: "2026-10-08"
  include_injection: true
  include_consumption: true
  confirm_write: false
```

- `include_injection` : traiter l'énergie exportée vers le réseau.
- `include_consumption` : traiter les index de soutirage.
- `confirm_write: false` : **prévisualisation uniquement**.
- `config_entry_id` : facultatif lorsqu'une seule intégration WiFiTIC est configurée.

### 4. Confirmer après contrôle

Vérifier les périodes, les valeurs et le raccordement avec la première heure MQTT native. Relancer ensuite la même action avec `confirm_write: true` **uniquement si le résultat est cohérent**.

> [!CAUTION]
> Les écritures Recorder ne sont **pas atomiques**. Après une erreur, certaines heures peuvent déjà avoir été importées. Ne pas relancer sans vérifier les statistiques existantes. Éviter tout chevauchement et tout double comptage.

### 5. Configurer le tableau de bord Énergie

Après l'installation de WiFiTIC et la réception des premières trames MQTT, ouvrir **Paramètres → Tableaux de bord → Énergie** (ou ouvrir le tableau de bord **Énergie** puis **Configuration**, selon la version de Home Assistant).

#### A. Consommation du réseau

Voici un exemple de configuration du réseau électrique avec les quatre index Zen Flex, l'index d'injection et la puissance soutirée estimée :

<img src="assets/wifitic-dashboard-energie.webp" alt="Configuration du tableau de bord Énergie Home Assistant avec les capteurs WiFiTIC" width="450">

> [!NOTE]
> La capture montre également la puissance soutirée estimée (W). Ce capteur de puissance instantanée ne remplace pas les index d'énergie cumulée (Wh) pour le calcul de la consommation.

1. Dans **Réseau électrique**, choisir **Ajouter une consommation du réseau**.
2. Sélectionner le capteur WiFiTIC **Index énergie soutirée – nom de période** correspondant à la première période tarifaire.
3. Ajouter une nouvelle consommation pour **chaque autre index tarifaire** à suivre (heures pleines, heures creuses, périodes spécifiques Zen Flex, Tempo, etc.).
4. Vérifier que chaque index représente bien une **énergie cumulée**, en **Wh**, et non une puissance instantanée en W ou VA.

**Important :** les index tarifaires WiFiTIC sont des compteurs cumulés **distincts**, chacun progressant pendant sa propre période. Ne pas ajouter simultanément un total général de soutirage et tous ses sous-index : cela compterait deux fois la même énergie.

| Section du tableau Énergie | Capteur WiFiTIC à choisir |
| --- | --- |
| Consommation du réseau | Un capteur **Index énergie soutirée – [période tarifaire]** par index souhaité |
| Retour au réseau | **Index énergie injectée au réseau** |
| Production solaire | **Aucun capteur WiFiTIC d'injection** : utiliser les capteurs de production de l'onduleur / de l'installation solaire |

#### B. Retour au réseau (injection)

1. Dans **Réseau électrique**, choisir **Ajouter un retour au réseau**.
2. Sélectionner **Index énergie injectée au réseau**.
3. Vérifier que l'entité est bien issue de `production.counter` et exprime une **énergie cumulée en Wh**.

> [!IMPORTANT]
> Dans les messages du **[WiFiTIC de Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html)**, le champ `production.counter` désigne **l'énergie injectée vers le réseau**, et `production.pprod` la **puissance injectée instantanée**. Ni l'un ni l'autre ne représente la production photovoltaïque totale.

#### C. Production solaire et batterie (si présentes)

Si vous disposez d'une installation photovoltaïque ou d'une batterie, configurer les rubriques **Panneaux solaires** et **Stockage sur batterie** à partir des capteurs d'énergie fournis par les équipements concernés (onduleur, micro-onduleurs, batterie).

Ne pas utiliser le capteur d'injection WiFiTIC comme production solaire : l'énergie autoconsommée et celle stockée dans la batterie ne sont pas nécessairement injectées.

#### D. Tarifs et coûts (facultatif)

Lors de l'ajout d'un index de consommation du réseau, Home Assistant peut proposer une configuration de coût selon la version et les entités disponibles.

- Pour un **tarif fixe**, renseigner le prix correspondant à la période tarifaire, si cette option est proposée.
- Pour un **tarif variable**, sélectionner une entité de prix en **€/kWh** correctement configurée, si disponible.
- Avec plusieurs index HP/HC ou Zen Flex, vérifier que le tarif choisi correspond bien à **l'index concerné**.
- L'intégration WiFiTIC remonte les **index du compteur** ; elle ne garantit pas à elle seule la connaissance du **prix contractuel** applicable.

#### E. Vérifier les données et éviter les doublons

- Attendre la création des statistiques longue durée : les graphiques peuvent ne pas se remplir immédiatement.
- Dans **Outils de développement → États**, vérifier que les index évoluent et ne sont pas `unknown` ou `unavailable`.
- Dans **Outils de développement → Statistiques**, vérifier l'absence d'erreurs sur les entités utilisées.
- Ne pas sélectionner les capteurs **Énergie soutirée aujourd'hui** ou **Énergie injectée aujourd'hui** à la place des index cumulés pour ce paramétrage.
- Si d'autres intégrations (Enedis, Linky, onduleur) fournissent déjà la **même énergie du réseau**, éviter de les ajouter en parallèle à WiFiTIC.
- Si vous avez fusionné l'historique REST avec `wifitic.merge_native_energy_history`, conserver **les mêmes index MQTT natifs** dans le tableau de bord Énergie : la fusion complète leur historique, elle ne crée pas une nouvelle source à sélectionner.

> [!NOTE]
> Le tableau de bord Énergie travaille sur les **statistiques d'énergie** (Wh ou kWh). Les capteurs de **puissance** en W ou VA servent aux vues temps réel et ne doivent pas être sélectionnés comme index énergétiques.

L'historique REST peut comporter différents formats selon le micrologiciel du module ; les données sont rapprochées des heures de statistiques Home Assistant avant fusion.

<a name="toc-section-7"></a>

## 🧩 Carte Lovelace intégrée

La **WiFiTIC Energy Card** est désormais fournie directement avec l'intégration WiFiTIC : **il n'est plus nécessaire d'installer le dépôt `wifiTIC_card` séparément**.

### Aperçus de la carte Lovelace

| Mode sombre | Mode clair |
| :---: | :---: |
| <img src="assets/wifitic-card-gauge-dark.webp" alt="WiFiTIC Energy Card en mode jauges, thème sombre : puissance soutirée sur un compteur triphasé avec un anneau par phase" width="340"> | <img src="assets/wifitic-card-gauge-light.webp" alt="WiFiTIC Energy Card en mode jauges, thème clair : puissance soutirée sur un compteur triphasé avec un anneau par phase" width="340"> |

Affichage en jauges, compteur triphasé : la jauge de soutirage est graduée d'après la puissance souscrite, et les anneaux intérieurs (numérotés 1 à 3) montrent la charge de chaque phase par rapport à sa part de l'abonnement. Sur un compteur monophasé, la jauge n'a pas d'anneaux.

| Mode détaillé, jauges | Mode détaillé, tuiles |
| :---: | :---: |
| <img src="assets/wifitic-card-detailed-gauges-dark.webp" alt="WiFiTIC Energy Card en mode détaillé avec jauges, thème sombre : graphique des puissances gradué, index tarifaires et mesures" width="340"> | <img src="assets/wifitic-card-detailed-tiles-light.webp" alt="WiFiTIC Energy Card en mode détaillé avec tuiles, thème clair : utilisation de chaque phase, graphique des puissances gradué, index tarifaires et mesures" width="340"> |

Le mode détaillé ajoute le graphique des puissances, gradué en W ou kW selon les valeurs affichées, les index tarifaires et les mesures. Le graphique se construit à partir de l'ouverture de la carte, sur une heure au plus.

### Installation et ajout au tableau de bord

1. Installer ou mettre à jour l'intégration **WiFiTIC** depuis Marketplace / HACS, puis redémarrer Home Assistant.
2. Dans un tableau de bord, ajouter une **carte manuelle** avec :

   ```yaml
   type: custom:wifitic-energy-card
   ```

3. L'intégration expose le fichier JavaScript à l'adresse `/wifitic/wifitic-energy-card.js` et tente d'enregistrer automatiquement la ressource Lovelace.
4. Si la carte ne s'affiche pas, vérifier **Paramètres → Tableaux de bord → Ressources** (emplacement variable selon la version) et ajouter cette adresse comme **Module JavaScript**, si elle n'est pas déjà présente. Recharger ensuite le navigateur.

### Migration depuis l'ancien dépôt WiFiTIC Card

Si vous utilisiez auparavant le plugin autonome :

1. Mettre à jour l'intégration WiFiTIC et vérifier que la ressource `/wifitic/wifitic-energy-card.js` est disponible.
2. Dans **Ressources**, supprimer l'ancienne ressource du plugin, généralement `/hacsfiles/wifiTIC_card/wifitic-energy-card.js` ou `/local/wifitic-energy-card.js`. **Conserver** la nouvelle ressource `/wifitic/wifitic-energy-card.js`.
3. Désinstaller l'ancien dépôt **WiFiTIC Card** depuis HACS / Marketplace lorsqu'il est encore installé.
4. Recharger complètement le navigateur pour éviter qu'une ancienne version JavaScript reste en cache.

**Ne chargez pas simultanément l'ancienne et la nouvelle ressource** : les deux scripts enregistrent le même type de carte. Vos configurations existantes `type: custom:wifitic-energy-card` restent inchangées.

### Fonctionnalités et configuration

- Modes **Détaillé** et **Compact**.
- Affichage des puissances en **tuiles** ou en **jauges circulaires**.
- Jauge de soutirage graduée d'après la **puissance souscrite**, avec les zones de dépassement toléré et de coupure possible ; maximum configurable **indépendamment** pour les jauges de soutirage et d'injection.
- Graphique local des puissances (depuis l'ouverture de la carte), gradué en W ou kW avec l'heure de début et de fin, index tarifaires, mesures et diagnostics.
- Éditeur graphique pour les entités, le mode et les options d'affichage.
- Thèmes clair/sombre et actualisation ciblée pour limiter les sauts de défilement sur Safari iOS.

Exemple de configuration :

```yaml
type: custom:wifitic-energy-card
title: WiFiTIC — Électricité
mode: detailed
show_graph: true
power_display: gauges
power_gauge_max_export: 6000
```

Sans maximum renseigné, la **jauge de soutirage** s'étend jusqu'à 150 % de la puissance souscrite (capteur « Puissance souscrite au contrat »). Un **repère** marque la puissance souscrite, suivi de deux zones :

- **orange, de 100 à 130 %** : dépassement que le compteur tolère sans couper, la valeur passe en orange et la jauge indique par exemple « Dépassement : +5 % · toléré » ;
- **rouge, au-delà de 130 %** : le compteur peut couper, d'autant plus vite que le dépassement est important ; la jauge indique « coupure possible ».

L'aiguille et les zones suivent la **puissance apparente** rapportée à l'abonnement, ce que surveille le compteur, que la valeur affichée en W soit mesurée ou estimée. Si la puissance souscrite n'est pas connue, le maximum reste de 6 000 W.

Sur un compteur **triphasé**, chaque phase est limitée au tiers de l'abonnement. L'aiguille montre toujours la puissance totale, mais le dépassement est celui de la phase la plus chargée (capteur « Utilisation de la puissance souscrite ») : une phase surchargée est signalée, par exemple « Phase 3 : +17 % · toléré », même si le total reste sous l'abonnement.

Trois **anneaux numérotés** à l'intérieur de la jauge montrent chaque phase sur la même échelle (chacune rapportée au tiers de l'abonnement) : le repère et les zones s'appliquent aussi à elles, et l'anneau d'une phase prend la couleur de sa zone.

En affichage **tuiles**, une ligne sous la puissance soutirée donne les mêmes informations : « Souscrit : 9 kVA · 58 % », ou « Phases : 14 · 19 · 20 % de 3 kVA » sur un compteur triphasé ; en cas de dépassement, elle l'indique et la valeur passe en orange ou en rouge.

La carte affiche la **puissance soutirée mesurée** lorsque le capteur existe, et sinon la puissance estimée (`VA × 0,95`) ; le pied de la carte indique laquelle.

Un maximum renseigné (`power_gauge_max_import`, ou l'ancien maximum commun `power_gauge_max`) remplace ce calcul. Dans l'éditeur, laisser le champ vide pour revenir au calcul automatique. La jauge d'injection garde un maximum de 6 000 W par défaut.

Les captures sont affichées ci-dessus. Pour les anciennes versions uniquement, consulter le [dépôt historique WiFiTIC Card](https://github.com/AuroreVgn/wifiTIC_card).

<a name="toc-section-8"></a>

## ℹ️ Fonctionnement et limites

- **MQTT** fournit les mesures en temps réel ; **REST** fournit notamment le contrat, les périodes, les diagnostics et l'historique.
- L'intégration interroge REST toutes les **300 secondes** et renouvelle une tentative d'abonnement MQTT toutes les **30 secondes** lorsque nécessaire.
- Le sujet MQTT racine doit correspondre exactement à celui du module, slash initial compris.
- Les index de consommation dépendent du contrat et des périodes réellement exposées.
- Les mesures instantanées et les index ne sont pas reconstruits à partir de REST si MQTT est indisponible.
- Les capteurs de diagnostic et relais sont désactivés par défaut.
- La puissance soutirée en W est une **estimation**, non une mesure certifiée.
- Les historiques disponibles dépendent des données conservées par le **[module WiFiTIC de Cartelectronic](https://cartelectronic.fr/accueil/136-wifitic.html)**.
- L'injection réseau n'est pas la production photovoltaïque totale.
- La migration historique nécessite une sauvegarde et un contrôle des statistiques existantes.

<a name="toc-section-9"></a>

## 🤝 Signaler un problème

Ouvrir une [issue GitHub](https://github.com/AuroreVgn/wifiTIC/issues) en indiquant la version de Home Assistant, la version de l'intégration, le comportement attendu et les journaux utiles **sans données personnelles**.

<a name="toc-section-10"></a>

## 📄 Licence

Ce projet est distribué sous licence **MIT**. Consultez le fichier [LICENSE](LICENSE).

---

**WiFiTIC** est un projet indépendant, développé pour la communauté Home Assistant.
