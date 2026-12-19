# NicoStream

Dépôt personnel CloudStream, sans hébergement de vidéos ni de comptes privés.

## Installation

Dans CloudStream : Paramètres → Extensions → Ajouter le repository.

- Nom : NicoStream
- URL : `https://raw.githubusercontent.com/TheGreatNicoco/NicoStream/main/repo.json`

Le dépôt référence les fichiers de l'équipe ReCloudStream à une révision Git immuable ; il ne redistribue pas leurs binaires. Installer uniquement les extensions nécessaires. Si un fournisseur est déjà installé depuis un autre dépôt, éviter de l'installer une seconde fois.

## Version initiale

| Extension | Usage |
|---|---|
| InternetArchiveProvider | Œuvres dont la diffusion est autorisée |
| YoutubeProvider | Chaînes et contenus accessibles et autorisés |
| DailymotionProvider | Vidéos accessibles et autorisées |
| TwitchProvider | Diffusions accessibles et autorisées |

Les empreintes SHA-256 et tailles des quatre fichiers .cs3 ont été vérifiées à partir de la révision `fcb6101ce646951f5055a6aff67ee2e9f3e1fd54`. Cela valide l'intégrité des fichiers, pas la fiabilité du code ou la lecture sur chaque appareil.

## Gestion des mises à jour

- `repo.json` : manifeste stable du dépôt.
- `plugins.json` : catalogue généré, avec URLs immuables et empreintes des fichiers.
- `sources.json` : sélection explicite des extensions du dépôt officiel.
- `sync_plugins.py` : résolution de la révision officielle, validation des versions, tailles et empreintes (.cs3 et .jar), écriture atomique du manifeste.
- `test_sync.py` : tests unitaires hors ligne.
- GitHub Actions : test puis synchronisation quotidienne ou manuelle. Si une validation échoue, l'ancien catalogue est conservé.

Commandes de maintenance (Python 3.11+) :

```sh
python3 -m unittest -v test_sync
python3 sync_plugins.py
```

## Suite du projet

Le catalogue initial ne comprend pas Movix, French-Stream, WatchWrestling ni AnimeSama : aucune extension compatible et autorisée n'a été validée pour ces fournisseurs. Les playlists IPTV personnelles doivent rester privées (ne jamais mettre d'identifiants ou d'URL privées dans ce dépôt public). Une extension de bibliothèque personnelle et un mécanisme VF → VOSTFR → VO pourraient être développés ultérieurement pour des sources autorisées. Le regroupement des fournisseurs ne crée pas une recherche inter-fournisseurs ni une bascule de langue automatique.

Les extensions restent maintenues par leurs auteurs respectifs. Respecter les droits de diffusion et les conditions des services ; aucune protection ne doit être contournée.
