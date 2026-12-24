# Best IPTV

Un lecteur de playlists IPTV M3U pour Windows. Version 1.2.1.
Il ouvre une playlist depuis un fichier ou un lien direct, affiche le guide des programmes XMLTV (de la
playlist ou de sources tierces), l’archive et le déplacement dans le temps pour les chaînes avec catchup.

## Données et confidentialité

- **L’application ne collecte rien** : pas de serveurs propres, pas de comptes, d’analytique, de
  télémétrie ni d’envoi de rapports. Le journal d’erreurs reste sur votre ordinateur (`%APPDATA%\BestIPTV`).
- Accès réseau : flux, logos et guide de votre playlist ; playlists et adresses XMLTV saisies par
  vous ; videolan.org (téléchargement et vérification du VLC intégré).
- Best IPTV ne contient ni ne vend aucune chaîne : c’est un lecteur pour votre propre playlist.

## Apparence

Une barre de titre personnalisée avec recherche (Ctrl+K), un rail « Chaînes / Favoris / Récents », des cartes de
chaînes avec l’émission en cours et sa progression, la vidéo avec une barre de commandes par-dessus, des cartes
« Maintenant / Ensuite », un guide des programmes par jour, et un mode plein écran avec un bandeau de chaînes
(←/→ changent de chaîne, ↑/↓ le volume ; les panneaux se masquent après 3 s sans mouvement de la souris — réglable
de 0,5 à 5 s dans « Paramètres → Masquer la barre après »).
Dans la fenêtre, la barre de commandes et les pastilles « ● LIVE » / nom de la chaîne se masquent aussi : tant que le
curseur est sur la vidéo, elles restent visibles ; quand le curseur quitte la vidéo, elles disparaissent après le
même délai et réapparaissent aussitôt à son retour. Elles ne se masquent pas tant que la vidéo est en pause (ou
qu’aucune chaîne n’est choisie), qu’un menu de la barre (audio, qualité…) est ouvert, qu’un curseur est déplacé ou
que le pointeur est sur la barre elle-même ; les touches du lecteur (flèches, Espace, Retour arrière) affichent la
barre pendant ce délai. Pour que la barre soit toujours visible dans la fenêtre : « Paramètres → Ne pas masquer la
barre dans la fenêtre » (en plein écran la barre se masque comme d’habitude). Le mode Image dans l’image existe aussi.
Dans une fenêtre étroite, le panneau « Programme » disparaît automatiquement et les boutons secondaires (volume,
PiP, format d’image) sont masqués dans la barre de commandes.
La fenêtre se réduit et se restaure d’un clic sur son icône dans la barre des tâches Windows, avec les animations du
système, l’ombre et l’aimantation aux bords de l’écran (la barre de titre personnalisée est conservée). En plein
écran, la barre a les mêmes boutons que dans la fenêtre : « EN DIRECT », volume, format d’image, image dans l’image,
audio, sous-titres, qualité (plus « Programme ») ; si l’écran est étroit, le volume est masqué en dernier.
La barre de commandes et le bandeau de chaînes sont semi-transparents (20 % par défaut) : la transparence de chacun
se règle séparément dans « Paramètres → Panneaux sur la vidéo », de 0 % (opaque) à 80 %, avec aperçu immédiat. Seul
le fond devient transparent — les boutons et le texte restent nets. Pour cela, les panneaux sont des fenêtres sans
cadre appartenant à la fenêtre principale (VLC dessine la vidéo dans sa propre fenêtre Windows, et les widgets
ordinaires n’y apparaissent pas par transparence) : ils sont toujours au-dessus de la vidéo, se déplacent et se
réduisent avec le programme et ne prennent jamais le focus. Le fond du plein écran est noir, sans cadre Windows — sur
les portables avec une mise à l’échelle de 125 à 150 %, il ne reste pas de bande claire sur les bords.
En haut à droite se trouve l’avatar : un cercle dégradé avec la première lettre du
nom de la playlist ; chaque playlist a sa couleur constante.
Le programme s’exécute en une seule instance : relancer le programme (raccourci, menu Démarrer, exe) n’ouvre pas une
seconde copie mais affiche et met au premier plan la fenêtre déjà ouverte, même réduite. Si la copie précédente est
justement en train de se fermer (la fenêtre a disparu mais le processus arrête encore le flux VLC — jusqu’à quelques
secondes), elle répond « je me ferme », et le nouveau lancement l’attend et ouvre la fenêtre lui-même : le programme
s’ouvre du premier coup. Le verrou « une seule copie » est libéré dès que la fenêtre est fermée ; une copie bloquée
qui ne répond pas n’empêche pas non plus le lancement.
Le menu principal (compact, lignes de 30 px) : un en-tête avec l’avatar, le nom de la playlist et sa source ; des éléments avec
icônes, le raccourci clavier dans une pastille à droite (« Ctrl P ») ; l’élément surligné (souris ou flèches) est en
bleu. « À propos » → « Description (README)… » — ce texte même dans le programme, avec recherche (Ctrl+F, Entrée —
suivant).
La fenêtre des paramètres est compacte : deux colonnes (à gauche — source, apparence, panneaux sur la vidéo ; à
droite — lecture, programme et accès), sans barre de titre — elle se déplace par n’importe quel endroit libre.
Le menu principal (avatar en haut à droite) et la fenêtre des paramètres sont opaques ; leur ombre et leurs coins
arrondis sont ceux du système, comme les fenêtres et menus de Windows 11 (sous Windows 10 — ombre système, coins
droits).

Les polices Inter (version avec hinting pour Windows) et JetBrains Mono sont intégrées (licence SIL OFL ; les
fichiers de licence sont dans `bestiptv/assets/fonts`).

## Fond Windows 11 (Mica)

Par défaut, le fond d’écran flouté du bureau apparaît sous la fenêtre, teinté selon le thème (sombre — presque noir,
clair — presque blanc), comme dans les applications Windows 11 ; les panneaux et cartes par-dessus sont
semi-transparents. Le fond « reste en place » : en déplaçant la fenêtre, on voit la partie du fond d’écran située
sous elle. Une fenêtre inactive est d’une couleur unie du thème (Windows fait de même). Le fond d’écran est relu
quand la fenêtre redevient active. Il se désactive dans « Paramètres → Apparence → Fond Windows 11 (Mica) »
(immédiatement ; « Annuler » rétablit). Le vrai Mica du système n’est volontairement pas utilisé : Windows exige
pour lui une fenêtre transparente, et la vidéo VLC ne s’affiche pas dans une telle fenêtre — c’est donc le
programme qui dessine le fond (le fond d’écran est réduit et flouté une fois, en arrière-plan).
La part de fond d’écran visible se règle dans « Paramètres → Apparence → Transparence du fond Mica » (0–40 %,
10 % par défaut ; 0 % — fond uni). Les panneaux « Chaînes » et « Programme » sont plus denses que le centre de la
fenêtre : sous le texte, le fond est calme. Le texte gris (légendes, heures, numéros) s’adapte au fond d’écran : le
programme trouve la zone la plus claire (en thème clair — la plus sombre) sous les panneaux et éclaircit
(assombrit) les légendes pour que le contraste reste d’au moins 4,5:1.

**Contraste élevé du texte** (« Paramètres → Apparence ») : le texte principal est blanc (noir en thème clair), les
légendes et les heures ont un contraste d’au moins 7:1 et sont un peu plus grasses.

## Liste des chaînes

- Quand on change de catégorie, la liste s’ouvre sur la première chaîne ; quand la playlist est actualisée dans la
  même catégorie, la position de défilement est conservée.
- Les logos des chaînes ne sont chargés que pour les lignes visibles (au fil du défilement), et non pour toute la
  catégorie d’un coup. L’image est décodée et réduite à 144 px dans un thread d’arrière-plan ; une petite copie est
  gardée en mémoire, si bien que l’affichage de la liste est léger. Les logos téléchargés sont dans un cache disque
  (dossier `icons`).
- « Ce qui passe maintenant » pour les lignes de la liste : au changement de catégorie, les requêtes de l’ancienne
  sont annulées (seules les chaînes visibles de la nouvelle restent en file), et les réponses redessinent la liste
  en un seul lot, pas une par une.

### Tuiles

Le bouton à droite au-dessus de la liste des chaînes change l’affichage : « Liste » ⇄ « Tuiles » (le choix est
mémorisé, clé `channel_view`). Une tuile est un grand logo, le nom, ce qui passe maintenant (pour les tailles
moyenne et grande) et une barre de progression de l’émission ; la chaîne en cours de lecture a un cadre de la
couleur d’accentuation, ★ marque un favori. L’info-bulle indique le nom et l’émission avec son heure. La taille se
règle dans « Paramètres → Apparence → Taille des tuiles » (petites / moyennes / grandes, visible immédiatement, clé
`tile_size`) ; le nombre de colonnes est celui qui tient dans la largeur du panneau — élargissez le panneau sur un
grand écran et davantage de tuiles tiennent sur une ligne. C’est la même liste : la recherche, les catégories, les
favoris, le clic droit, Entrée / double-clic fonctionnent comme d’habitude. Quand le focus est dans les tuiles, les
flèches déplacent la sélection dans la grille (Entrée lance la chaîne) ; ailleurs dans la fenêtre ← / → feuillettent
toujours les chaînes. L’ordre des favoris se change par glisser-déposer uniquement dans la vue « Liste ». Le bandeau
de chaînes en plein écran ne change pas.

## Couleur d’accentuation

« Paramètres → Apparence → Couleur d’accentuation » : vert (par défaut), bleu, orange, violet ou « Comme Windows »
(la couleur de « Personnalisation → Couleurs », relue quand la fenêtre redevient active). La couleur change
immédiatement, « Annuler » rétablit la précédente ; clé `accent`. Toutes les nuances (boutons, curseurs, chaîne et
jour sélectionnés, progression, texte) sont dérivées d’une seule couleur séparément pour le thème sombre et le thème
clair, afin que le texte reste lisible (contraste d’au moins 4,5:1) ; le texte sur un bouton d’accentuation est noir
ou blanc selon la luminosité. « ● LIVE » et les erreurs restent rouges.

## Recherche

Le champ de recherche (Ctrl+K) cherche les chaînes par nom et par émission en cours — toujours parmi toutes les
chaînes de la playlist, même si une catégorie est sélectionnée. Jusqu’à 8 catégories, toutes sont visibles ; au-delà,
les 8 premières sont affichées et les autres sont sous « Plus ». À partir de 3 lettres, une section
**« Émissions »** apparaît sous la liste des chaînes — une recherche par titres d’émissions de toutes les chaînes de
la playlist sur les jours à venir (« Programme : jours à venir ») et passés (pour les chaînes avec archive) : « Où
est le foot aujourd’hui ? ». En haut, ce qui passe maintenant (l’étiquette « EN DIRECT »), puis les émissions à venir
par heure, puis les passées (« ARCHIVE »). Clic : en cours — la chaîne en direct ; déjà terminée — la chaîne depuis
l’archive, au début de l’émission ; à venir — la chaîne en direct, et l’émission est surlignée dans le guide à
droite. La casse et « ё/е » n’ont pas d’importance. Le programme des chaînes qui n’est pas encore chargé est chargé
par le programme en arrière-plan (4 requêtes à la fois, progression dans le titre « recherche dans le programme
120/350… »), les résultats apparaissent au fil du chargement ; un programme chargé est utilisé pour la recherche
pendant 3 heures. La correspondance est surlignée dans les noms des chaînes et des émissions.

Au clavier : **↓** depuis le champ de recherche — vers les résultats (↑ au début de la liste — retour), **Entrée**
dans le champ — lancer la première chaîne (ou émission) trouvée, **Échap** — effacer la recherche.

## Guide des programmes

Un clic sur une émission dans le guide à droite : une émission passée — on la regarde aussitôt depuis l’archive,
l’émission en cours — en direct (comme avant), et en même temps une **carte** s’ouvre en bas : jour et heure,
durée, description ; « Depuis le début » pour l’émission en cours (avec archive), « Commence dans 2 h 10 min » pour
une émission à venir, « Pas d’archive » pour une émission passée sans archive. Un clic sur la carte elle-même —
regarder cette émission (une émission passée — depuis l’archive). Si, au lieu d’un programme, le fournisseur envoie
des textes de remplissage (« EPG not found », « No EPG », « N/A »…), ils ne sont pas affichés — la chaîne indique
« Pas de programme ».

## EPG tiers

Le guide principal vient de la playlist (`url-tvg` / `x-tvg-url` ou le lien défini sur la source).
Un EPG tiers (XMLTV) le complète : pour les chaînes sans guide dans la playlist (pas d’EPG, vide,
seulement des textes de remplacement « EPG not found » / « N/A », une erreur ou un guide périmé) et
pour celles où l’EPG tiers a une archive plus longue. À égalité, le guide de la playlist reste ; les
trous de l’un sont comblés par l’autre.

- **Paramètres → Lecture, guide et accès → EPG tiers → « Configurer… »** : liens (`.xml` / `.xml.gz`)
  et fichiers XMLTV dans l’ordre ; la case active ou désactive une source sans la supprimer. Pour
  chacune : chaînes du fichier, correspondances avec les vôtres, ou erreur. « Mettre à jour » ; les
  sources sont retéléchargées toutes les 12 h (réglage « Mettre à jour » ; cache — dossier `epg`).
- Les chaînes sont associées par nom (sans casse, espaces, ponctuation ni suffixes HD/FHD/4K/+2).
  **« Associer les chaînes… »** — tableau « chaîne → chaîne de l’EPG tiers » (par défaut seulement les
  chaînes sans guide dans la playlist) ; double-clic pour choisir à la main ou ne pas utiliser l’EPG tiers.
- Quand le guide vient de l’EPG tiers, une étiquette jaune « EPG » est affichée. L’archive fonctionne
  comme d’habitude (si la chaîne a une archive).
- Le fichier est analysé en arrière-plan ; le résultat est enregistré (`epg/ext_snapshot.json.gz`) et
  au démarrage suivant le guide apparaît en une seconde.

## Icône du programme

Une seule icône — blanche, un écran fait de crochets rouge et bleu foncé, un « play » et une pastille rouge LIVE
(fenêtres, barre des tâches, exe, raccourcis, installateur). Les fichiers sources sont dans `packaging/icon_source`
(ICO 16–256 px avec les petites tailles dessinées séparément, PNG 256/512, SVG) ; `python packaging/make_icons.py`
les copie dans `bestiptv/assets` et fabrique les images de l’installateur. Après l’installation, l’Explorateur
actualise aussitôt les icônes des raccourcis (sans redémarrage).

## Source de la playlist

Au premier lancement (et via « Paramètres → Changer » ou « Changer de source… » dans le
menu), une fenêtre de choix s’ouvre :

- **Fichier** — une playlist M3U/M3U8/TXT sur l’ordinateur.
- **Lien direct** — l’adresse de la playlist (http/https) et, au choix, un lien vers un guide XMLTV (`.xml` ou
  `.xml.gz`). Un bouton « Coller depuis le presse-papiers » ; un lien du presse-papiers est inséré automatiquement.
  Téléchargement avec un délai de 25 s ; erreurs en clair (404, pas de réseau, pas une playlist, vide…).

Plus bas — **récents** : toutes les playlists ouvertes (clic droit — renommer, indiquer le lien EPG,
retirer de la liste ; Suppr — retirer). Les playlists M3U enregistrées sont visibles dans la liste des playlists de la
fenêtre principale et l’on peut passer de l’une à l’autre (Ctrl+P). La dernière source s’ouvre automatiquement au
lancement suivant ; si le fichier a disparu ou si le lien ne répond pas, la fenêtre affiche une erreur et un bouton
« Changer de source… ».

Ce que comprend l’analyseur M3U : `#EXTINF` avec `tvg-id`, `tvg-name`, `tvg-logo`, `group-title`, `#EXTGRP`,
`url-tvg` / `x-tvg-url` dans l’en-tête (plusieurs liens séparés par des virgules), `catchup`, `catchup-source`,
`catchup-days`, `tvg-rec`, les valeurs par défaut d’archive dans l’en-tête `#EXTM3U`, une playlist compressée
(`.gz`), les encodages UTF-8 / Windows-1251. Les liens `file://`, `smb://`, `\\serveur\…` sont ignorés.

**Archive et retour en arrière pour M3U** (frise, ±10/±30 s, retour depuis le direct) — pour les chaînes avec
catchup : `shift` (`?utc=…&lutc=…`), `flussonic` / `fs` / `flussonic-hls` / `flussonic-ts`, `xc` (Xtream Codes),
`append` et `default` avec un modèle `catchup-source` (`{utc}`, `${start}`, `{lutc}`, `${end}`, `{duration}`,
`{duration:60}`, `{offset}`, `{Y}{m}{d}{H}{M}{S}`, `${(b)yyyy-MM-dd}`, etc.). La profondeur de l’archive est
`catchup-days` (7 jours par défaut) ; le retour en arrière ne va pas plus loin.

**Actualisation** : une playlist par lien est conservée sur le disque (`%APPDATA%\BestIPTV\playlists`) et
retéléchargée à l’intervalle « Actualiser la playlist » (toutes les 1/3/6/12 heures, chaque jour — par défaut,
tous les 3 jours, chaque semaine), par F5 ou par le bouton « Actualiser la playlist » des paramètres. Au lancement,
la copie enregistrée est ouverte si elle est plus récente que cet intervalle, sinon la playlist est téléchargée. Sans
réseau, la copie enregistrée est ouverte avec un avertissement. Le guide XMLTV est mis en cache dans
`%APPDATA%\BestIPTV\epg` (actualisé au moins toutes les 12 heures). Les chaînes avec EPG sont associées par `tvg-id`,
sinon par nom.

## Thème et langue

- **Thème** (« Paramètres → Thème ») : *Comme le système* (par défaut), *Clair*, *Sombre*. Change immédiatement, sans
  redémarrage et sans arrêter la vidéo. En mode « Comme le système », le programme bascule tout seul quand Windows
  change de thème clair/sombre. La barre de commandes et les icônes sur la vidéo sont toujours sombres.
- **Langue** (« Paramètres → Langue ») : *Comme le système* (par défaut ; si la langue de Windows n’est pas dans la
  liste — anglais), Русский, English, Français, Deutsch, Nederlands, Español, Українська. Change immédiatement, sans
  redémarrage : la fenêtre est reconstruite dans la nouvelle langue, la chaîne continue de jouer au même endroit
  (dans l’archive — à la même seconde), la catégorie choisie est conservée. Les boutons standard de Qt (Oui/Non,
  Annuler) sont dans la même langue. Les noms des chaînes, groupes et émissions viennent du serveur et ne sont pas
  traduits. Les traductions sont dans `bestiptv/translations.py` et `bestiptv/translations_es_uk.py`. La description
  (README) s’ouvre dans la langue de l’interface. « Comme le système » est la langue d’affichage de Windows
  (« Paramètres → Heure et langue → Langue et région → Langue d’affichage de Windows »), puis les « Langues
  préférées » dans l’ordre ; le format de date et la disposition du clavier ne sont pas pris en compte. La langue
  trouvée est visible directement dans la liste : « Comme le système (Français) », l’info-bulle de l’élément
  énumère toutes les langues du système.

## Pistes audio

Le bouton **« Audio 1/2 »** de la barre de commandes du lecteur (et l’élément « Piste audio » du menu du clic droit
sur la vidéo) choisit la piste sonore de la chaîne ; la touche **A** — la piste suivante. Si la chaîne n’a qu’une
piste, le bouton est inactif. Le choix est mémorisé pour chaque chaîne et appliqué automatiquement à l’ouverture
suivante (clé `audio_tracks` dans les paramètres).

## Sous-titres

Le bouton **« CC »** de la barre de commandes (il apparaît quand le flux a des sous-titres) et l’élément « Sous-titres »
du menu du clic droit sur la vidéo — choisir une piste de sous-titres ou « Désactivés » ; la touche **C** — la piste
suivante. Des sous-titres activés mettent le bouton en surbrillance. Le choix est mémorisé pour chaque chaîne (clé
`subtitle_tracks`). Avec VLC, c’est VLC qui dessine les sous-titres ; sans VLC (Qt Multimedia), le programme les
dessine lui-même — du texte blanc avec contour en bas de l’image.

## Qualité vidéo (HLS)

Si le flux est en HLS avec plusieurs variantes de qualité (une playlist maître `.m3u8` avec `#EXT-X-STREAM-INF`), un
bouton **« Auto » / « 1080p » / « 720p »…** apparaît sur la barre (et l’élément « Qualité vidéo » dans le menu du clic
droit). *Auto* — le lecteur s’adapte tout seul à la vitesse du réseau ; *1080p / 720p / 480p* — la meilleure variante
qui ne dépasse pas celle choisie (si toutes sont plus hautes — la plus basse). Le choix est commun à toutes les chaînes
(« Paramètres → Qualité vidéo (HLS) », clé `video_quality`) ; un changement s’applique aussitôt — le flux est rouvert
au même endroit. Les variantes sont connues grâce à la playlist maître que le programme télécharge lui-même (jusqu’à
512 Ko, délai de 6 s) ; pour les flux TS ordinaires, il n’y a pas de connexions superflues — le fournisseur ne le
comptera pas comme un second visionnage.

## Pause du direct et vitesse de l’archive

- **Pause du direct** sur une chaîne avec archive : après « Reprendre », la lecture reprend là où l’on a mis en pause
  (via l’archive), et non au moment présent ; la frise reste sur l’instant de la pause. Une courte pause (moins de
  30 s) reprend simplement le direct. « EN DIRECT » — revenir au direct.
- **« ⏮ Depuis le début »** dans la barre (chaînes avec archive) : l’émission à l’écran reprend depuis son début
  via l’archive ; « ● DIRECT » revient au direct.
- **Pause avec VLC.** VLC ne peut pas mettre en pause beaucoup de directs (flux sans retour en arrière) — le programme
  met alors lui-même en pause : le son est coupé aussitôt, la dernière image reste à l’écran et le flux est arrêté.
  « Reprendre » : sur une chaîne avec archive — depuis l’instant de la pause (comme ci-dessus), sans archive — le
  direct ; dans l’archive — à la même seconde. Si VLC a accepté la pause mais que le flux continue à jouer, la même
  pause est appliquée après 0,7 s.
- **Vitesse de l’archive** : le bouton « 1× » de la barre (visible uniquement dans l’archive) et l’élément « Vitesse »
  du menu de la vidéo — 1×, 1,25×, 1,5×, 2×. La vitesse est conservée pendant le retour en arrière ; en direct, elle
  est toujours de 1×.

## Informations sur le flux

La touche **I** ou « Informations sur le flux » dans le menu du clic droit sur la vidéo : résolution, fréquence
d’images, codec vidéo et audio, débit actuel, variante HLS, tampon, images perdues, serveur, lecteur. Mis à jour une
fois par seconde ; le bouton « Copier » copie tout en texte.

## Flux lourds (4K)

- Si un flux ne démarre pas pendant plus de 5 s (connexion ou mise en mémoire tampon), « Connexion lente au serveur de
  la chaîne… Patientez ou choisissez une autre chaîne » apparaît au centre de la vidéo — on voit que le programme ne
  s’est pas figé mais attend le serveur. Lecture, arrêt, erreur ou autre chaîne — l’indication disparaît.

- Le changement de chaîne n’attend pas l’arrêt du flux précédent dans le thread principal du programme : l’ancien
  lecteur VLC s’arrête en arrière-plan (son son est coupé aussitôt, sa fenêtre vidéo est masquée), et la nouvelle
  chaîne démarre dès que l’arrêt est terminé. Pendant ce temps, le programme ne touche pas du tout à libVLC : à
  l’arrêt, la fenêtre vidéo de VLC envoie des messages à la fenêtre du programme et attend une réponse — si le thread
  principal attendait lui-même à l’intérieur de libVLC à ce moment, le programme se figerait. Si le flux précédent ne
  s’est pas arrêté en 1,5 s, le nouveau démarre dans une instance libVLC distincte. En cas de défilement rapide,
  seule la dernière chaîne choisie démarre. À la sortie, le programme attend l’arrêt au plus 3 s.
- Sans VLC (Qt Multimedia), la vidéo jusqu’au Full HD est affichée comme avant : chaque image aussitôt. Les images plus
  grandes (4K) sont converties en image dès leur arrivée, mais pas plus souvent que le budget le permet : la
  conversion prend au plus la moitié du temps du thread principal, et entre-temps des images sont ignorées (la
  dernière ignorée est affichée plus tard grâce à l’image que garde QVideoSink lui-même — le programme ne retient pas
  les images), et la 4K est aussitôt réduite à la taille de la fenêtre. La conversion se fait uniquement dans le
  thread principal.
- La vidéo sans VLC s’est arrêtée (le flux « se met en mémoire tampon » plus de 3 s après la lecture) — des détails
  sont écrits dans le journal : combien d’images sont arrivées et ont été affichées, le type et le format d’image,
  l’état du lecteur.
- « Informations sur le flux » (touche I) → section « Réseau et affichage » : le délai jusqu’au serveur du flux
  (durée de connexion TCP, comme un « ping »), la vitesse de téléchargement, la marge de vitesse par rapport au débit
  du flux (HLS : d’après les derniers segments ; en dessous de ×1 — internet est plus lent que le flux, jusqu’à ×1,5 —
  juste suffisant), combien de fois et combien de temps la vidéo s’est arrêtée, combien d’images par seconde sont
  réellement affichées — et une conclusion : ce qui n’y arrive pas — internet, le serveur ou l’ordinateur. Pour le
  HLS, le réseau est vérifié dès l’ouverture de la fenêtre, pour un flux continu — par le bouton « Vérifier le
  réseau » (seconde connexion au serveur : chez les fournisseurs qui limitent les connexions, le visionnage peut être
  interrompu un instant).
- Chien de garde des blocages : si la fenêtre ne répond pas pendant plus de 8 s, « Le programme ne répond pas depuis
  N s » est écrit dans le journal des erreurs avec la pile de tous les threads — on voit exactement où le programme
  s’est arrêté.

## Tampon et reconnexion

- **Tampon réseau** (« Paramètres → Tampon réseau ») : 0,5 s, 1 s (par défaut), 1,5 s, 3 s, 5 s, 10 s. Plus le tampon
  est grand, moins il y a de saccades sur un internet lent, mais la chaîne démarre plus lentement ; 0,5 s — seulement
  pour une connexion rapide et stable. Une valeur par défaut de 1,5 s enregistrée auparavant devient 1 s à la mise à
  jour. Fonctionne avec VLC (`:network-caching`) ; la nouvelle taille s’applique aussitôt, au même endroit.
- **Reconnexion automatique** : si le flux se coupe (erreur, le serveur a fermé la diffusion, l’image est figée plus de
  15 s ou la connexion reste bloquée plus de 30 s), le programme fait 3 tentatives avec des pauses de 2, 4 et 8 s
  (« Liaison avec le flux perdue — reconnexion (1/3)… »). Dans l’archive, la lecture continue à la même seconde. Après
  3 échecs — un message dans la barre d’état ; choisir une chaîne, mettre en pause ou « Arrêter » annule les
  tentatives. Si, après la reprise, le flux joue de façon stable pendant 20 s, le compteur de tentatives est remis à
  zéro.

## Volume et format d’image par chaîne

- **Normalisation du volume** (« Paramètres → Lecture », activée par défaut) : les chaînes faibles et fortes sonnent à
  peu près pareil — le filtre VLC « normalisateur de volume » (`normvol`). Ne fonctionne qu’avec VLC ; après le
  changement, le flux est rouvert au même endroit.
- **Volume par chaîne** : le volume réglé sur une chaîne est mémorisé pour elle et rétabli à la prochaine lecture. Une
  chaîne sans volume propre garde le volume actuel.
- **Format d’image par chaîne** : le 16:9, le 4:3, « Recadrer » ou « Étirer » choisi est mémorisé pour la chaîne et
  appliqué automatiquement ; « Orig. » — rien à mémoriser. Désactivez l’interrupteur et le format d’image redevient
  commun à toutes les chaînes.
- **« Recadrer »** est une nouvelle option de format : la vidéo remplit toute la fenêtre, les bords qui dépassent
  sont coupés (pratique pour du 4:3 avec des bandes noires intégrées dans du 16:9). « Recadrer » et « Étirer »
  s’adaptent à la taille de la fenêtre.
- Conservé dans `settings.json` (clé `chan_prefs`, au plus 2000 chaînes — les plus anciennes sont évincées).

## Image dans l’image

On peut faire glisser la fenêtre par la vidéo n’importe où sur l’écran (avec aimantation aux bords, comme les fenêtres
Windows ordinaires) ; un double-clic agrandit toujours la vidéo. L’emplacement et la taille sont mémorisés — la
prochaine fois, la fenêtre s’ouvrira au même endroit (si cet écran est connecté).

## Périphérique de sortie audio

Le son va vers le périphérique de sortie par défaut de Windows. Si on le change (haut-parleurs ↔ casque, Bluetooth,
HDMI), le programme bascule aussitôt le son sur le nouveau périphérique, sans redémarrage — « Son basculé vers : … »
apparaît dans la barre d’état. Avec VLC, le basculement se fait à la volée ; si VLC ne connaît pas le nouveau
périphérique, le flux est rouvert au même endroit (dans l’archive — à la même seconde).

## Catégorie et actualisation de la playlist

- « Revenir à la dernière catégorie choisie au démarrage » — au démarrage s’ouvre le groupe (ou « Favoris ») choisi la
  fois précédente ; si désactivé — « Toutes les chaînes ».
- « Actualiser la playlist » : toutes les heures / 3 heures / 6 heures / 12 heures, chaque jour (par défaut), tous les
  trois jours, chaque semaine. Playlist par lien : au démarrage, la copie enregistrée est prise si elle est plus récente que l’intervalle. Tant que le
  programme est ouvert, la playlist est actualisée en arrière-plan à l’intervalle choisi (la mise en veille de
  l’ordinateur est prise en compte). La chaîne en cours n’est pas interrompue, la catégorie et la recherche sont
  conservées. F5 — actualiser à la main.

## Panneaux latéraux

« Chaînes » et « Programme » changent de largeur à la souris — faites glisser le séparateur (le curseur devient ↔, la
ligne est mise en surbrillance).

| | minimum | maximum | par défaut |
|---|---|---|---|
| Chaînes | 240 px | 480 px | 300 px |
| Programme | 260 px | 520 px | 340 px |
| Lecteur (centre) | 480 px | — | tout l’espace restant |

- Un double-clic sur le séparateur — la largeur par défaut du panneau voisin.
- Réduisez un panneau en dessous du minimum et il se replie. Pour le rétablir : tirer depuis le bord, Ctrl+[
  (chaînes), Ctrl+] (programme), les éléments de menu « Afficher les chaînes / le programme » ou le bouton « Chaînes »
  du rail.
- En plein écran, les panneaux sont masqués ; après la sortie, ils reviennent à leur largeur précédente.
- Les largeurs et l’état replié sont conservés entre les lancements ; s’ils ne tiennent pas dans la fenêtre — valeurs
  par défaut. L’élément du menu principal « Réinitialiser la disposition des panneaux » remet tout comme avant.
- Les tailles sont en pixels logiques ; à une mise à l’échelle de 100–200 %, les proportions sont les mêmes.

## Densité des listes

« Paramètres → Apparence → Densité de la liste du programme » : **Compacte**, **Normale** (par défaut), **Aérée** et
un curseur « Espacement des lignes » 0–24 px (un préréglage règle simplement le curseur).

| préréglage | espacement | ligne (px logiques) | à une échelle de 125 % |
|---|---|---|---|
| Compacte | 2 px | 26 | ≈ 32 px |
| Normale | 8 px | 32 | ≈ 40 px |
| Aérée | 24 px | 48 | ≈ 60 px |

Un curseur distinct « Densité de la liste des chaînes ». Les changements sont visibles tout de suite, « Annuler » les
annule. Les valeurs sont conservées dans `%APPDATA%\BestIPTV\settings.json` — clés `epg_spacing` et
`channel_spacing`.

## Installation (Windows)

1. Python 3.10+ — https://www.python.org/downloads/ (cocher « Add to PATH »).
2. **VLC 64 bits** — https://www.videolan.org/ (facultatif : si VLC n’est pas installé, le programme télécharge lui-même
   un VLC intégré, voir « VLC intégré »).
3. Lancement : double-clic sur `run.bat` (il installe lui-même les dépendances) ou à la main :

```
pip install -r requirements.txt
python -m bestiptv
```

## VLC intégré

L’ordre de choix du lecteur : 1) le VLC installé dans Windows (comme avant — s’il y en a un, il est utilisé) ; 2) le
VLC intégré du programme ; 3) Qt Multimedia. Si VLC n’est pas installé dans Windows et que le VLC intégré n’a pas
encore été téléchargé, 15 s après le démarrage le programme **propose** de le télécharger (une notification
« Télécharger le VLC intégré ? » — « Télécharger » / « Pas maintenant » ; après « Pas maintenant » — de nouveau dans
30 jours ; « Lecteur : VLC » — il est téléchargé aussitôt, sans demander). Il est téléchargé depuis le serveur
officiel videolan.org (≈40 Mo), en arrière-plan, dans `%LOCALAPPDATA%\BestIPTV\vlc\<version>`. Une fois par semaine,
une nouvelle version de VLC 3 est recherchée (à la même adresse que celle d’où VLC se met à jour lui-même) et, s’il y
en a une, téléchargée ; la nouvelle version est activée au prochain lancement du programme, l’ancien dossier est
supprimé. Vérification du téléchargement : le SHA-256 de l’archive depuis le serveur officiel (en HTTPS uniquement)
et la signature VideoLAN sur libvlc.dll et libvlccore.dll ; si la somme de contrôle n’a pas pu être obtenue — la
signature VideoLAN sur chaque bibliothèque. Un échec — le programme continue de fonctionner (avec Qt Multimedia) et
réessaie une heure plus tard. Seul ce qui est nécessaire à la lecture est décompressé (sans l’interface de VLC, les
skins, les traductions, le SDK).
Après la décompression, le cache des modules VLC (`plugins.dat`) est construit avec le `vlc-cache-gen.exe` officiel
de la même archive (la signature VideoLAN est vérifiée, le fichier est supprimé après usage) : le cache de l’archive
ne convient pas — les fichiers décompressés ont une autre date de modification, et sans le cache libVLC ouvrait les
~250 modules à chaque lancement (chacun étant en plus vérifié par l’antivirus) — le programme démarrait plus
lentement de quelques secondes. Un VLC téléchargé par des versions antérieures (sans cache) est retéléchargé une
fois. Un démarrage lent (plus de 5 s ou libVLC plus de 2 s) est écrit dans le journal : « Le démarrage du programme a
pris … s — libVLC s’est chargé en … s ».
Pendant le téléchargement de VLC, une notification « Téléchargement du VLC intégré » est affichée dans le coin
inférieur droit de la fenêtre (au-dessus du programme, pas au-dessus de la vidéo) — la version, combien de Mo sur
combien sont téléchargés, le pourcentage. Une fois prêt — « VLC est prêt » avec les boutons « Redémarrer » (le
programme se ferme et se rouvre aussitôt sur la même chaîne et la même position d’archive) et « Plus tard ». Une
erreur — « Impossible de télécharger VLC » avec la cause et un bouton « Réessayer ». La croix masque la notification
(le téléchargement continue). En plein écran et en image dans l’image, la notification n’est pas affichée — elle
apparaît après le retour à la fenêtre normale. Si VLC est déjà là et qu’il n’y a pas de mises à jour, il n’y a pas de
notifications.

**Depuis l’installateur.** Sur la page des composants — « VLC intégré (≈40 Mo) — pour les chaînes 4K », **non coché**
par défaut ; au-dessus de la liste — un conseil de le cocher si vous regardez de la 4K (avec VLC, la 4K et les flux
lourds passent bien). Si VLC est déjà installé dans Windows (la même clé HKLM que celle que vérifie le programme),
l’élément est grisé : « inutile (Windows a VLC …) ». Après la copie des fichiers, l’installateur lance
`BestIPTV.exe --install-vlc "<dossier du programme>\vlc"` : le programme télécharge et vérifie lui-même VLC (comme
pour une mise à jour) et affiche une petite fenêtre avec la progression et un bouton « Annuler ». VLC est placé dans
le dossier du programme (seul un administrateur y écrit ; disponible pour tous les utilisateurs). En cas d’échec,
l’installation se termine quand même, et la dernière page indique : « VLC n’a pas été téléchargé — le programme le
téléchargera lui-même au démarrage ». À la désinstallation du programme, le dossier `vlc` n’est supprimé que s’il a
été créé par Best IPTV (le fichier marqueur `bestiptv-vlc.txt`).

**Lecteur** (« Paramètres → Lecture ») : « Auto : VLC si disponible » (par défaut — le VLC de Windows, puis l’intégré,
sinon le lecteur intégré Qt), « VLC » (uniquement VLC ; s’il n’y en a pas — il est téléchargé) ou « Lecteur intégré
(Qt) » (sans VLC : il n’est ni téléchargé ni mis à jour). Sous le nom — par quoi passe la vidéo en ce moment. Un
changement prend effet après un redémarrage : une notification avec un bouton « Redémarrer » apparaît. Clé
`player_backend`.

L’état et le bouton « Télécharger » / « Vérifier » — « Paramètres → Lecture → VLC intégré » ; quel VLC est utilisé
(version et « intégré » / « VLC de Windows ») — dans « À propos » et dans « Informations sur le flux ». Si un dossier
`vlc` avec VLC se trouve à côté de BestIPTV.exe, il est lui aussi considéré comme intégré (le plus récent des deux
est pris).

## Fonctionnalités

| Fonctionnalité | Comment ça marche |
|---|---|
| Playlists M3U/M3U8 | fichier ou lien direct, guide XMLTV (`.xml`/`.xml.gz`), archive par `catchup`, actualisation automatique, sources récentes |
| Archive | ✔ la carte de l’émission « Regarder depuis l’archive » ou double-clic (`?utc=…&lutc=…`), le bouton « En direct » |
| Retour en arrière dans l’archive | ✔ frise (clic/glisser/molette), boutons ±10/±30 s, touches, retour depuis le direct |
| Pistes audio | ✔ choix, mémorisé par chaîne |
| Sous-titres | choix d’une piste, mémorisé par chaîne |
| Qualité HLS | auto / 1080p / 720p / 480p |
| Recherche dans le guide de toutes les chaînes | avec saut vers le direct ou l’archive |
| Pause du direct | avec reprise via l’archive, **vitesse de l’archive** jusqu’à 2× |
| Informations sur le flux | ✔ |
| Journal des erreurs | dans « À propos » : plantages, arrêts anormaux, erreurs de lecture |
| Tampon réseau | 0,5–10 s et **reconnexion automatique** (3 tentatives, dans l’archive — à la même seconde) |
| Thèmes | comme le système / clair / sombre — immédiatement, sans redémarrage |
| Langues | russe, anglais, français, allemand, néerlandais, espagnol, ukrainien — immédiatement, sans redémarrage |
| Le son suit le périphérique de sortie de Windows (haut-parleurs ↔ casque) sans redémarrage | ✔ |
| Favoris, mot de passe parental, 18+ | ✔ (local) ; l’ordre des favoris — par glisser-déposer à la souris |
| Format d’image (bouton de la barre du lecteur), volume, plein écran, image dans l’image | ✔ |
| Dernière chaîne au démarrage | ✔ |

### Retour en arrière (archive et retour dans le direct)

Fonctionne sur les playlists avec archive (⏪ dans le nom).

- La **frise** sous la vidéo couvre l’émission en cours du guide : un clic — saut au point voulu, le glisser — avec
  une info-bulle d’heure, la **molette de la souris** — ±30 s par cran (avec Maj — ±5 min). Au franchissement de la
  limite de l’émission, la frise passe à la suivante.
- **Boutons** −10s · ⏮ chaîne précédente · ⏸ · chaîne suivante ⏭ · +10s (maintenir −10/+10 pour un retour continu).
- **Touches** : Maj+←/→ — 10 s, Alt+←/→ — 30 s, Ctrl+←/→ — 1 min, Alt+Maj+←/→ — 5 min (← / → sans modificateur —
  chaînes).
- Depuis le **direct**, on peut revenir en arrière — le lecteur passe dans l’archive ; avancer jusqu’à « maintenant »
  ramène au direct.

Comment ça marche (`bestiptv/timeline.py`) : l’archive s’ouvre comme `href?utc=<début>&lutc=<maintenant>`, la
position = `utc` + le temps joué par le lecteur. Lors du déplacement :
1. la cible est à moins de 30 s de « maintenant » → direct ;
2. le flux est déplaçable et la cible est dans la partie déjà disponible (MP4 ou HLS avec `#EXT-X-ENDLIST`) →
   déplacement à l’intérieur du flux ;
3. sinon (HLS/TS « en direct » ordinaire) → le flux est rouvert avec un nouvel `utc`, `lutc` = l’heure actuelle.

Les appuis rapides sont fusionnés en une seule requête (0,45 s). Si le serveur a fermé le flux d’archive (on a atteint
`lutc`), la lecture continue au même endroit, et non au début ni en direct.

### Touches
**← / →** — chaîne précédente / suivante (dans la fenêtre et en plein écran) · **Retour arrière** — revenir à la
chaîne regardée avant l’actuelle (encore une fois — retour) · **↑ / ↓** — volume ±5 % — où que soit le focus dans la
fenêtre (liste, guide, boutons) ; seulement lors de la saisie dans la recherche, ←/→ déplacent le curseur, tandis que
↓ / ↑ passent entre le champ de recherche et les résultats · Espace — pause / reprise (également où que soit le
focus ; lors de la saisie dans la recherche — un espace ordinaire) · F / F11 — plein écran · Échap — en sortir ·
PgUp/PgDn — chaîne · M — muet · Ctrl+↑/↓ — volume · A — piste audio · C — sous-titres · I — informations sur le
flux · Ctrl+F / Ctrl+K — recherche · Ctrl+D — ajouter aux favoris · F5 — actualiser.
Retour en arrière : Maj+←/→ — 10 s, Alt+←/→ — 30 s, Ctrl+←/→ — 1 min, Alt+Maj+←/→ — 5 min, la molette de la
souris sur la frise.
Clic droit sur une chaîne — favoris, mot de passe parental, copier le lien.

## Sécurité

- Les liens d’une playlist ne sont ouverts qu’avec les schémas http(s), rtmp(s), rtsp, rtp, udp, mms ; `file://`,
  `smb://`, `\\serveur\dossier` et les chaînes commençant par `-` sont rejetés (protection contre la lecture de
  fichiers locaux, la fuite d’un hachage NTLM et l’injection d’options du lecteur). Icônes — http(s) uniquement.
- Le texte venant du serveur (noms, descriptions d’émissions, erreurs) est échappé — le HTML et les liens n’y
  fonctionnent pas.
- Mot de passe parental : PBKDF2-SHA256 (300 000 itérations, sel aléatoire), après 3 erreurs — une pause de 30 s qui
  double. C’est une protection contre les enfants, pas contre l’administrateur de l’ordinateur : le mot de passe est
  conservé localement.
- libvlc.dll n’est chargée que par son chemin complet : depuis le dossier VLC indiqué dans HKLM, ou depuis le dossier du
  VLC intégré (pas depuis PATH ni depuis le dossier courant). Le VLC intégré est uniquement un VLC vérifié (somme de
  contrôle / signature VideoLAN, voir « VLC intégré »).
- Le désinstallateur ne supprime que ses propres fichiers. Le journal des erreurs est limité à 1 Mo.

## Construction du .exe et de l’installateur

Un installateur prêt : `BestIPTV-Setup-<version>.exe` (Windows 10 1903+ / 11, 64 bits). L’installateur fait ~31 Mo, le
programme installé ~99 Mo : `BestIPTV.spec` laisse de côté les parties inutiles de Qt (QML/Quick, OpenGL logiciel,
SVG, plateformes superflues, styles, formats d’image et traductions de Qt pour d’autres langues). UPX n’est pas
utilisé — les bibliothèques Qt compressées par lui se cassent souvent et effraient les antivirus.

Code de la fenêtre : `modern.py` (construction de la fenêtre, chaînes, menus, thème) et des parties dans `ui_*.py` —
`ui_widgets` (widgets communs, menu principal, barre de titre), `ui_delegates` (dessin des lignes), `ui_bar` (la barre
sur la vidéo), `ui_program` (le guide et la carte de l’émission), `ui_search` (recherche), `ui_fullscreen` (plein
écran, PiP, touches du lecteur).
Pour reconstruire soi-même (sous Windows) :

```
pip install -r requirements.txt pyinstaller
cd packaging
pyinstaller --noconfirm BestIPTV.spec           # -> packaging\dist\BestIPTV\BestIPTV.exe
"C:\Program Files (x86)\NSIS\makensis.exe" installer.nsi   # -> BestIPTV-Setup-<version>.exe
```

## Journal des erreurs

« À propos » indique combien d’entrées il y a dans le journal et combien sont des plantages ; le bouton
**« Journal des erreurs… »** ouvre une liste : heure, type d’entrée, titre, et en dessous — les détails (la pile
d’appels). Un filtre « Toutes / Plantages et arrêts anormaux / Erreurs / Lecture », des boutons « Copier l’entrée »
(avec les versions du programme et de Windows — pratique à envoyer), « Ouvrir le dossier », « Effacer le journal ».

Ce qui est enregistré (`%APPDATA%\BestIPTV\error.log`, jusqu’à 1 Mo, la partie ancienne — `error.log.1`) :
- **plantage du programme** — une sortie à l’intérieur de Qt / VLC / Python : la pile de tous les threads au moment du
  plantage ;
- **arrêt anormal** — le programme ne s’est pas fermé de lui-même (il s’est figé et a été terminé dans le Gestionnaire
  des tâches, l’ordinateur s’est éteint) ; visible au lancement suivant ;
- **erreurs** — exceptions non gérées, y compris dans les threads et tâches d’arrière-plan, messages critiques de Qt ;
- **lecture** — le flux ne s’est pas ouvert, la reconnexion a échoué (chaîne, mode, serveur) ; une même erreur de
  chaîne — pas plus d’une fois par minute.
Les situations attendues (pas de réseau, le serveur n’a pas répondu) ne sont pas journalisées — c’est la fenêtre du
programme qui les signale.

## Tests automatiques

`tests/test_*.py`, lancement : `python tests/test_<nom>.py`. Les fenêtres sont vérifiées avec une
playlist de test (`tests/fake_source.py`) sans réseau. `test_features.py` vérifie les pistes audio,
`test_playback.py` — sous-titres, qualité HLS, tampon, reconnexion et changement de langue (certaines
vérifications demandent ffmpeg).
