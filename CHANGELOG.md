# Historique des versions

## Non publiée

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
- Ajout de la documentation d’installation et des avertissements sur Recorder.
- Nettoyage des caches Python et des fichiers de développement.
