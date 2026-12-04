// Français
const a = (m, f = m) => ({ m, f }); // adjective forms for masculine / feminine nouns

export default {
  'type.workspace': 'Espace de travail', 'type.category': 'Catégorie', 'type.group': 'Groupe', 'type.folder': 'Dossier', 'type.link': 'Lien',
  'def.category': 'Général',
  'name.window': 'Fenêtre {date}',
  'name.untitled': '(sans titre)',
  'noext.title': 'Extension tabcat introuvable.',
  'noext.allowTitle': 'Autoriser cette page à utiliser tabcat ?',
  'noext.allowText': 'tabcat a ouvert une petite fenêtre pour demander si cette page peut l’utiliser. Choisissez Autoriser, et cette page ouvrira votre tabcat.',
  'noext.allowAgain': 'Redemander',
  'noext.need': 'tabcat fonctionne avec une extension de navigateur.',
  'noext.store.html': 'Installez <a href="https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib" target="_blank" rel="noopener">tabcat depuis le Chrome Web Store</a>.',
  'noext.manual.html': 'Vous pouvez aussi l’installer à la main. Ouvrez <a href="chrome://extensions" data-copy>chrome://extensions</a>, activez le <b>Mode développeur</b>, cliquez sur <b>Charger l’extension non empaquetée</b> et installez le dossier de l’<a href="https://github.com/nda111/tabcat/releases/latest"><span class="gh-mark"></span>extension tabcat</a>.',
  'noext.step3': 'Rechargez cette page.',
  'noext.retry': 'Réessayer', 'noext.askTitle': 'Utiliser tabcat sur ce serveur ?', 'noext.askText': 'Connectez-vous, et vous pourrez utiliser tabcat sur ce serveur.', 'noext.askConnect': 'Se connecter à ce serveur', 'noext.explore': 'Trouver d’autres serveurs', 'elsewhere.title': 'tabcat est connecté à votre serveur.', 'elsewhere.text': 'Votre tabcat est maintenant sur {server}. Pour l’utiliser ici, déconnectez-vous du serveur dans le menu du bouton tabcat de la barre d’outils.', 'elsewhere.open': 'Ouvrir {host}', 'settings.account': 'Compte', 'account.manage': 'Votre compte', 'account.admin': 'Administration', 'account.signOut': 'Se déconnecter', 'account.roleAdmin': 'Administrateur', 'account.roleUser': 'Utilisateur', 'account.switch': 'Changer de compte', 'account.signOutOf': 'Déconnecter {name}', 'account.add': 'Ajouter un autre compte', 'account.full': 'Jusqu’à {n} comptes. Déconnectez-en un pour en ajouter un autre.', 'account.switchFailed': 'Impossible de changer de compte.', 'account.expiredSwitched': 'La connexion du compte utilisé a pris fin : vous êtes maintenant {name}.',
  'noext.copied': 'Adresse copiée. Collez-la dans la barre d’adresse d’un nouvel onglet.',
  'boot.loading': 'Chargement…',
  'browser.title': 'Ce navigateur n’est pas pris en charge.',
  'browser.need': 'tabcat est une extension Chrome.\nElle fonctionne dans les navigateurs Chromium pour ordinateur qui peuvent installer des extensions Chrome, comme Chrome, Edge, Brave, Whale, Opera et Vivaldi.\nElle ne peut pas être utilisée dans les navigateurs de téléphones ou de tablettes, Samsung Internet, Firefox, Safari, etc.',
  'browser.open': 'Utilisez tabcat dans un navigateur pris en charge.',
  'noext.old': 'L’extension tabcat ({version}) est plus ancienne que ce qu’exige ce tableau de bord ({min}) : rechargez-la ou mettez-la à jour.',
  'side.workspaces': 'Espaces de travail', 'side.info': 'À propos', 'side.help': 'Aide', 'side.settings': 'Paramètres',
  'side.install': 'Installer l’app', 'install.hide': 'Masquer (réaffichable depuis les paramètres)', 'settings.installSide': 'Afficher dans la barre latérale', 'settings.app': 'App', 'toast.installed': 'tabcat installé comme app',
  'help.sample': 'Ajouter des exemples', 'help.tour': 'Faire la visite', 'tour.skip': 'Passer', 'tour.prev': 'Retour', 'tour.next': 'Suivant', 'tour.done': 'Terminé', 'tour.count': '{i} sur {n}',
  'tour.offer.title': 'Faire une visite rapide de tabcat ?', 'tour.offer.text': 'Une minute, pas à pas, pour l’essentiel. Vous pourrez aussi la lancer plus tard depuis l’aide.', 'tour.offer.ok': 'Faire la visite', 'tour.offer.later': 'Plus tard',
  'tour.welcome.title': 'Bonjour {logo}', 'tour.welcome.text': 'Enregistrez des onglets comme liens dans des groupes et rouvrez-les quand vous en avez besoin.',
  'tour.workspaces.title': 'Espaces de travail', 'tour.workspaces.text': 'Les plus grands ensembles. Séparez vos activités, comme le travail et les études. Faites glisser pour réordonner.',
  'tour.tabs.title': 'Onglets ouverts', 'tour.tabs.text': 'Vos fenêtres et onglets ouverts. Vous pouvez aussi {icon:save} enregistrer une fenêtre, {icon:suspend} mettre des onglets en veille ou {icon:dedupe} ranger les doublons.',
  'tour.categories.title': 'Catégories', 'tour.categories.text': 'Des thèmes dans un espace de travail. Chaque catégorie a ses propres groupes.',
  'tour.groups.title': 'Groupes', 'tour.groups.text': 'Des cartes contenant liens et dossiers. Personnalisez-les et placez-les où vous voulez.',
  'tour.search.title': 'Recherche', 'tour.search.text': 'Cherchez liens, dossiers, groupes et plus, depuis n’importe où. Aussi avec Ctrl+F.',
  'tour.install.title': 'Installer l’app', 'tour.install.text': 'Essayez tabcat comme application.',
  'tour.more.title': 'Paramètres et aide', 'tour.more.text': 'Langue, thème et couleurs dans les {icon:settings} paramètres ; tous les raccourcis dans l’{icon:help} aide.',
  'tour.tour.title': 'Visite', 'tour.tour.text': 'Vous pouvez relancer cette visite depuis l’{icon:help} aide à tout moment.',
  'tour.shortcut.title': 'Toujours à portée', 'tour.shortcut.text': 'Ctrl+Maj+X affiche le tableau de bord à tout moment. Appuyez encore pour revenir à votre onglet.',
  'tour.bye.title': 'Faisons équipe. 😸', 'tour.bye.text': 'Gardez autant d’onglets ouverts que vous voulez. tabcat vous aide à les garder en ordre.',
  'panel.expandWs': 'Déplier les espaces de travail', 'panel.collapseWs': 'Replier les espaces de travail',
  'panel.expandTabs': 'Déplier les onglets ouverts', 'panel.collapseTabs': 'Replier les onglets ouverts',
  'tabs.title': 'Onglets ouverts',
  'tabs.suspendShort': 'Suspendre', 'tabs.dedupeShort': 'Doublons', 'tabs.dedupeTip': 'Fermer les onglets en double',
  'time.justNow': 'à l’instant', 'menu.setDefault': 'Définir comme groupe par défaut', 'menu.unsetDefault': 'Ne plus l’utiliser par défaut', 'settings.fontSize': 'Taille du texte', 'settings.fontSample': 'Le texte s’affichera à cette taille.', 'settings.fs0': 'Très petite', 'settings.fs1': 'Petite', 'settings.fs2': 'Normale', 'settings.fs3': 'Grande', 'settings.fs4': 'Très grande', 'settings.saving': 'Enregistrement', 'settings.tabsGroup': 'Onglets', 'settings.defaultGroup': 'Groupe par défaut', 'settings.defaultGroupNone': 'Le dernier utilisé', 'toast.defaultGroup': '« {name} » est désormais le groupe par défaut : la barre d’outils et le menu contextuel y enregistrent', 'toast.defaultGroupOff': 'Plus de groupe par défaut : enregistrement dans le dernier utilisé', 'remote.title': 'Sur vos autres appareils', 'remote.device': 'Autre appareil', 'remote.rename': 'Renommer', 'remote.hide': 'Masquer', 'remote.signOut': 'Se déconnecter', 'remote.signOutTitle': 'Se déconnecter', 'remote.signOutText': 'La session sera fermée sur {name}.', 'remote.signOutFailed': 'Impossible de fermer la session. Réessayez.', 'remote.signedOut': 'Session fermée sur {name}', 'remote.forget': 'Retirer de la liste', 'remote.forgetTitle': 'Retirer « {name} » de la liste ?', 'remote.forgetText': 'Son nom et sa place ici sont oubliés. S’il se manifeste à nouveau, il revient comme un nouvel appareil.', 'remote.forgetOk': 'Retirer', 'remote.forgetFailed': 'Impossible de le retirer. Réessayez.', 'remote.forgotten': '« {name} » retiré de la liste', 'remote.lastSeen': 'vu pour la dernière fois {when}', 'remote.list': 'Liste', 'remote.listNote': 'Faites glisser la poignée pour les ordonner ; décochez-en un pour le masquer.', 'remote.reorder': 'Faire glisser pour réordonner', 'toast.renamedDevice': 'Appareil renommé en « {name} »', 'undo.renameDevice': 'Renommage de l’appareil annulé', 'redo.renameDevice': 'Renommage de l’appareil rétabli', 'remote.window': 'Fenêtre {n}',
  'win.this': 'Cette fenêtre', 'win.other': 'L’autre fenêtre', 'win.nth': 'Autre fenêtre {n}',
  'win.saveThis': 'Enregistrer cette fenêtre', 'win.save': 'Enregistrer la fenêtre', 'win.suspend': 'Suspendre les onglets inactifs', 'win.close': 'Fermer la fenêtre',
  'win.closeThis': 'Fermer cette fenêtre ?', 'win.closeOther': 'Fermer l’autre fenêtre ?', 'win.closeNth': 'Fermer l’autre fenêtre {n} ?',
  'win.alsoTabs': { one: 'Son onglet sera aussi fermé.', other: 'Ses {n} onglets seront aussi fermés.' },
  'win.alsoDash': 'Ce tableau de bord sera aussi fermé.',
  'win.alsoBoth': { one: 'Son onglet et ce tableau de bord seront aussi fermés.', other: 'Ses {n} onglets et ce tableau de bord seront aussi fermés.' },
  'tab.suspended': 'Suspendu', 'tab.active': 'Onglet actif', 'tab.save': 'Enregistrer l’onglet', 'tab.close': 'Fermer l’onglet',
  'count.tabs': { one: '{n} onglet', other: '{n} onglets' },
  'count.windows': { one: '{n} fenêtre', other: '{n} fenêtres' },
  'count.suspended': { one: '{n} suspendu', other: '{n} suspendus' },
  'count.duplicates': { one: '{n} doublon', other: '{n} doublons' },
  'tabs.saveGroup': { one: 'Enregistrer l’onglet dans un nouveau groupe', other: 'Enregistrer {n} onglets dans un nouveau groupe' },
  'tabs.suspend': { one: 'Suspendre l’onglet', other: 'Suspendre {n} onglets' }, 'tabs.wake': { one: 'Reprendre l’onglet', other: 'Reprendre {n} onglets' }, 'tab.wake': 'Reprendre', 'toast.woken': { one: '{n} onglet repris', other: '{n} onglets repris' },
  'tabs.close': { one: 'Fermer l’onglet', other: 'Fermer {n} onglets' },
  'tabs.moveWindow': 'Déplacer vers une nouvelle fenêtre',
  'head.none': 'Aucun espace de travail',
  'cols.title': 'Colonnes', 'cols.fewer': 'Moins de colonnes', 'cols.more': 'Plus de colonnes', 'cols.scroll': 'Faites défiler pour changer le nombre de colonnes',
  'board.noWs': 'Aucun espace de travail pour l’instant.', 'board.createWs': 'Créer un espace de travail',
  'board.noCats': 'Cet espace de travail n’a aucune catégorie.', 'board.createCat': 'Créer une catégorie',
  'note.placeholder': 'Note en Markdown…  (Ctrl+Entrée pour enregistrer)', 'note.clickTip': 'Cliquez pour modifier la note',
  'act.expand': 'Déplier', 'act.collapse': 'Replier', 'act.addLink': 'Ajouter un lien', 'act.addFolder': 'Ajouter un dossier',
  'act.addSubfolder': 'Ajouter un sous-dossier', 'act.editNote': 'Modifier la note', 'act.openAll': 'Tout ouvrir', 'act.more': 'Plus',
  'act.edit': 'Modifier', 'act.editFolder': 'Modifier le dossier',
  'menu.openAll': 'Tout ouvrir ({n})', 'menu.openAllWindow': 'Tout ouvrir dans une nouvelle fenêtre', 'menu.delete': 'Supprimer', 'menu.edit': 'Modifier…',
  'menu.export': 'Exporter…', 'menu.addWindowTabs': 'Ajouter tous les onglets de cette fenêtre', 'menu.sortName': 'Trier par nom',
  'menu.dedupe': 'Supprimer les liens en double', 'menu.open': 'Ouvrir', 'menu.openWindow': 'Ouvrir dans une nouvelle fenêtre', 'menu.copyUrl': 'Copier l’URL',
  'menu.copyUrls': 'Copier les URL', 'menu.clearSel': 'Désélectionner',
  'menu.openLinks': { one: 'Ouvrir {n} lien', other: 'Ouvrir {n} liens' },
  'menu.deleteItems': { one: 'Supprimer {n} élément', other: 'Supprimer {n} éléments' },
  'menu.deleteGroups': { one: 'Supprimer {n} groupe', other: 'Supprimer {n} groupes' },
  'search.aria': 'Rechercher (Ctrl+F)', 'search.placeholder': 'Rechercher liens, groupes, dossiers, notes…',
  'search.links': 'Liens · {n}', 'search.containers': 'Espaces de travail, groupes et dossiers · {n}', 'search.none': 'Aucun résultat.',
  'search.foot': '↑↓ se déplacer · Entrée ouvrir · Ctrl+Entrée onglet en arrière-plan · Échap fermer',
  'common.cancel': 'Annuler', 'common.save': 'Enregistrer', 'common.close': 'Fermer', 'common.ok': 'OK', 'common.undo': 'Annuler',
  'new.workspace': 'Nouvel espace de travail', 'new.category': 'Nouvelle catégorie', 'new.group': 'Nouveau groupe', 'new.folder': 'Nouveau dossier', 'new.link': 'Nouveau lien',
  'edit.workspace': 'Modifier l’espace de travail', 'edit.category': 'Modifier la catégorie', 'edit.group': 'Modifier le groupe', 'edit.folder': 'Modifier le dossier', 'edit.link': 'Modifier le lien',
  'field.name': 'Nom', 'field.symbol': 'Symbole', 'field.description': 'Description', 'field.note': 'Note (Markdown)', 'field.color': 'Couleur', 'color.none': 'Par défaut',
  'field.url': 'URL', 'field.icon': 'Icône', 'field.symbolHint': '{label} (emoji, lettre, chiffre ou image, facultatif)',
  'field.ctrlEnter': 'Ctrl+Entrée pour enregistrer',
  'icon.placeholder': 'URL d’une image, ou importez un fichier. Vide : favicon du site', 'icon.bad': 'Impossible de lire cette image.',
  'icon.upload': 'Importer (ou déposez une image ici)', 'icon.again': 'Déjà utilisée', 'icon.image': 'L’image à cette adresse', 'icon.site': 'L’icône de {site}', 'icon.clear': 'Effacer',
  'err.urlRequired': 'L’URL est obligatoire.', 'err.urlInvalid': 'L’URL n’est pas valide.', 'err.nameRequired': 'Le nom est obligatoire.', 'err.groupClash': 'Un groupe avec ce nom et ce symbole existe déjà.',
  'err.symbol': 'Le symbole doit être un emoji, une lettre ou un chiffre.',
  'emoji.search': 'Rechercher un emoji (en anglais), ou taper une lettre / un chiffre', 'emoji.searchOrAddress': 'Rechercher un emoji (en anglais), taper une lettre / un chiffre, ou coller l’adresse d’une image ou d’un site', 'emoji.remove': 'Retirer le symbole', 'emoji.letter': 'Lettre {c}',
  'emoji.tab.suggested': 'Suggestions', 'emoji.tab.pictures': 'Images utilisées', 'emoji.tab.letters': 'Lettres et chiffres', 'emoji.tab.smileys': 'Smileys', 'emoji.tab.people': 'Personnes', 'emoji.tab.nature': 'Animaux et nature', 'emoji.tab.food': 'Nourriture', 'emoji.tab.travel': 'Voyages et lieux', 'emoji.tab.activities': 'Activités', 'emoji.tab.objects': 'Objets', 'emoji.tab.symbols': 'Symboles', 'emoji.tab.flags': 'Drapeaux',
  'emoji.none': 'Aucun emoji trouvé.', 'emoji.offline': 'Impossible de charger la liste des emojis (hors ligne ?). Vous pouvez quand même coller un emoji dans la case.',
  'del.workspace': 'Supprimer l’espace de travail « {name} » ?', 'del.category': 'Supprimer la catégorie « {name} » ?', 'del.group': 'Supprimer le groupe « {name} » ?',
  'del.folder': 'Supprimer le dossier « {name} » ?', 'del.link': 'Supprimer le lien « {name} » ?',
  'del.links': { one: 'Son lien sera aussi supprimé.', other: 'Ses {n} liens seront aussi supprimés.' },
  'del.groups': { one: 'Supprimer {n} groupe ?', other: 'Supprimer {n} groupes ?' },
  'del.groupsLinks': { one: 'Leur lien sera aussi supprimé.', other: 'Leurs {n} liens seront aussi supprimés.' },
  'open.many': 'Ouvrir {n} onglets ?', 'open.all': 'Tout ouvrir',
  'merge.title': 'Fusionner « {from} » dans « {into} » ?',
  'merge.text': { one: 'Son lien, ses dossiers et sa note passent dans « {into} », puis « {from} » est supprimé.', other: 'Ses {n} liens, ses dossiers et sa note passent dans « {into} », puis « {from} » est supprimé.' },
  'merge.ok': 'Fusionner',
  'picker.all': 'Tout sélectionner', 'picker.none': 'Aucun', 'picker.count': '{n} sur {total} sélectionnés', 'picker.toggle': 'Déplier / replier',
  'export.title': 'Exporter les données', 'export.ok': 'Exporter', 'import.title': 'Importer depuis {file}', 'import.ok': 'Importer',
  'toast.deleted': '« {name} » supprimé',
  'toast.deletedGroups': { one: '{n} groupe supprimé', other: '{n} groupes supprimés' },
  'toast.deletedItems': { one: '{n} élément supprimé', other: '{n} éléments supprimés' },
  'toast.suspended': { one: '{n} onglet suspendu', other: '{n} onglets suspendus' },
  'toast.closedDupes': { one: '{n} onglet en double fermé', other: '{n} onglets en double fermés' },
  'toast.extReloaded': 'L’extension tabcat a redémarré. La page se rechargera une fois la modification terminée.',
  'toast.removedDupes': { one: '{n} lien en double supprimé', other: '{n} liens en double supprimés' },
  'toast.copiedUrls': { one: '{n} URL copiée', other: '{n} URL copiées' },
  'toast.imported': { one: '{n} espace de travail importé', other: '{n} espaces de travail importés' },
  'toast.needCategory': 'Créez d’abord une catégorie.', 'toast.urlCopied': 'URL copiée',
  'toast.windowSaved': 'Fenêtre enregistrée dans un nouveau groupe', 'toast.nothingToSave': 'Rien à enregistrer',
  'toast.merged': 'Fusionné dans « {name} »', 'toast.dropFailed': 'Échec du dépôt : {error}',
  'toast.importFailed': 'Échec de l’import : {error}', 'toast.settingsImported': 'Paramètres importés',
  'err.notJson': 'ce n’est pas un fichier JSON', 'err.noWorkspaces': 'aucun espace de travail trouvé',
  'err.notSettings': 'ce n’est pas un fichier de paramètres tabcat', 'err.noSettings': 'aucun paramètre valide trouvé',
  'settings.title': 'Paramètres', 'settings.general': 'Général', 'settings.closeOnSave': 'Fermer les onglets après leur enregistrement', 'settings.groupTabs': 'Grouper les onglets en ouvrant tout', 'settings.pinnedDashboard': 'Garder le tableau de bord en onglet épinglé', 'settings.checkUpdates': 'Rechercher les mises à jour automatiquement',
  'settings.autoSuspend': 'Suspendre automatiquement les onglets inactifs après (minutes)', 'settings.off': 'Désactivé', 'settings.columns': 'Colonnes du tableau (1–8)',
  'settings.language': 'Langue', 'settings.langAuto': 'Langue du navigateur',
  'settings.appearance': 'Apparence', 'settings.theme': 'Thème', 'settings.color': 'Couleur',
  'theme.auto': 'Système', 'theme.light': 'Clair', 'theme.dark': 'Sombre',
  'accent.red': 'Rouge', 'accent.orange': 'Orange', 'accent.yellow': 'Jaune', 'accent.lime': 'Citron vert', 'accent.green': 'Vert',
  'accent.teal': 'Sarcelle', 'accent.sky': 'Bleu ciel', 'accent.blue': 'Bleu', 'accent.purple': 'Violet', 'accent.pink': 'Rose', 'accent.mono': 'Monochrome',
  'settings.data': 'Données', 'data.export': 'Exporter les données', 'data.import': 'Importer des données',
  'data.exportSettings': 'Exporter les paramètres', 'data.importSettings': 'Importer des paramètres', 'data.resetSettings': 'Réinitialiser les réglages', 'data.forgetPage': 'Ne plus autoriser cette page', 'forget.title': 'Ne plus autoriser cette page ?', 'forget.text': '{origin} ne pourra plus utiliser tabcat. La question n’est reposée que si vous cliquez sur Redemander sur la page.', 'forget.ok': 'Ne plus autoriser', 'reset.title': 'Réinitialiser tous les réglages ?', 'reset.text': 'La langue, le thème, la couleur, les colonnes et les autres options reviennent à leurs valeurs par défaut. Les espaces de travail, groupes et liens ne sont pas réinitialisés.', 'reset.ok': 'Réinitialiser', 'toast.settingsReset': 'Réglages réinitialisés', 'toast.undone': 'Annulé', 'toast.redone': 'Rétabli',
  'noun.group': 'groupe', 'noun.groupN': '{n} groupes', 'noun.link': 'lien', 'noun.linkN': '{n} liens', 'noun.folder': 'dossier', 'noun.folderN': '{n} dossiers', 'noun.item': 'élément', 'noun.itemN': '{n} éléments', 'noun.workspace': 'espace de travail', 'noun.workspaceN': '{n} espaces de travail', 'noun.category': 'catégorie', 'noun.categoryN': '{n} catégories',
  'undo.add': 'Ajout annulé : {what}', 'redo.add': 'Ajout rétabli : {what}', 'undo.edit': 'Modification annulée : {what}', 'redo.edit': 'Modification rétablie : {what}', 'undo.delete': 'Suppression annulée : {what}', 'redo.delete': 'Suppression rétablie : {what}', 'undo.move': 'Déplacement annulé : {what}', 'redo.move': 'Déplacement rétabli : {what}', 'undo.merge': 'Fusion des groupes annulée', 'redo.merge': 'Fusion des groupes rétablie',
  'undo.sample': 'Ajout des exemples annulé', 'redo.sample': 'Exemples ajoutés de nouveau', 'toast.sampleAdded': 'Espaces d’exemple ajoutés', 'toast.windowClosed': 'Fenêtre fermée ({n} onglets)', 'toast.tabsClosed': '{n} onglets fermés', 'undo.import': 'Import de {n} espaces annulé', 'redo.import': '{n} espaces importés de nouveau', 'undo.closeDupes': 'Fermeture des onglets en double annulée', 'redo.closeDupes': 'Fermeture des onglets en double rétablie', 'undo.closeTabs': { one: '{n} onglet fermé rouvert', other: '{n} onglets fermés rouverts' }, 'redo.closeTabs': { one: '{n} onglet refermé', other: '{n} onglets refermés' }, 'undo.closeWindow': 'Fenêtre fermée rouverte', 'redo.closeWindow': 'Fenêtre refermée', 'shortcut.missing': 'Le raccourci du tableau de bord (Ctrl+Maj+X) n’est pas défini : une autre extension l’utilise peut-être.', 'shortcut.set': 'Définir le raccourci', 'side.trash': 'Supprimés récemment', 'trash.title': 'Supprimés récemment', 'trash.note': 'Les éléments supprimés restent ici 30 jours.', 'trash.none': 'Rien n’a été supprimé ces 30 derniers jours.', 'trash.clear': 'Vider', 'trash.restore': 'Restaurer', 'trash.forget': 'Supprimer définitivement', 'trash.clearTitle': 'Vider Supprimés récemment ?', 'trash.clearText': { one: '{n} élément sera supprimé définitivement. Cette action est irréversible.', other: '{n} éléments seront supprimés définitivement. Cette action est irréversible.' }, 'trash.links': { one: '{n} lien', other: '{n} liens' }, 'toast.restored': '{name} restauré', 'undo.restore': 'Restauration de {what} annulée', 'redo.restore': '{what} restauré à nouveau', 'undo.dedupe': 'Suppression des liens en double annulée', 'redo.dedupe': 'Suppression des liens en double rétablie',
  'undo.save': { one: 'Enregistrement de {n} onglet annulé', other: 'Enregistrement de {n} onglets annulé' }, 'redo.save': { one: 'Enregistrement de {n} onglet rétabli', other: 'Enregistrement de {n} onglets rétabli' },
  'data.note': 'L’import ajoute les éléments choisis comme nouveaux espaces de travail ; rien n’est écrasé. Les fichiers de paramètres contiennent les options ci-dessus.',
  'settings.shortcuts': 'Raccourcis',
  'settings.keys.html': '<kbd>Ctrl+F</kbd> rechercher · <kbd>Alt+Shift+S</kbd> enregistrer l’onglet · <kbd>Alt+Shift+A</kbd> enregistrer la fenêtre · <kbd>Ctrl+Shift+X</kbd> ouvrir le tableau de bord · à modifier dans <a href="chrome://extensions/shortcuts" id="shortcuts-link"><code>chrome://extensions/shortcuts</code></a>',
  'settings.done': 'Terminé',
  'help.title': 'Aide', 'info.title': 'À propos', 'info.extension': 'Extension', 'info.minimum': 'Extension requise', 'info.dashboard': 'Tableau de bord', 'info.dashboardDate': 'Mis à jour le {date}', 'info.source': 'Code source', 'info.privacy': 'Confidentialité', 'info.issues': 'Signaler un problème', 'info.notConnected': 'non connectée',
  'info.update': '{version} est sortie', 'info.getUpdate': 'Télécharger', 'info.updateBadge': 'Mise à jour disponible', 'info.check': 'Rechercher des mises à jour', 'info.upToDate': 'Vous avez la dernière version.', 'info.checkFailed': 'Vérification impossible.',
  'help.org.html': `<h4>Organisation</h4>
<p><b>Espace de travail</b> › <b>Catégorie</b> › <b>Groupe</b> › <b>Dossier</b> (jusqu’à 4 niveaux) et <b>Lien</b>.
Choisissez un espace de travail à gauche et une catégorie dans la barre au-dessus du tableau ; les groupes sont les cartes du tableau.</p>`,
  'help.saving.html': `<h4>Enregistrer des onglets</h4>
<ul>
<li>Faites glisser un onglet depuis <b>Onglets ouverts</b> vers un groupe, un dossier ou entre des liens. <kbd>Shift</kbd>+clic ou <kbd>Shift</kbd>+glisser pour choisir plusieurs onglets (même dans plusieurs fenêtres), puis faites-en glisser un pour tous les emporter, ou faites un clic droit pour Enregistrer / Suspendre / Déplacer vers une nouvelle fenêtre / Fermer.</li>
<li>Faites glisser l’en-tête d’une fenêtre pour enregistrer tous ses onglets ; déposez-le entre deux groupes ou sous une colonne pour créer un nouveau groupe.</li>
<li>Bouton de la barre d’outils : renommez l’onglet et choisissez un groupe ou un dossier dans <b>Enregistrer dans</b>.</li>
<li>Les onglets enregistrés se ferment si <i>Fermer les onglets après leur enregistrement</i> est activé (Paramètres).</li>
</ul>`,
  'help.board.html': `<h4>Le tableau</h4>
<ul>
<li>Les groupes s’empilent en colonnes ; le nombre de colonnes se règle dans la barre des catégories et dans les Paramètres.</li>
<li>Faites glisser un groupe par son en-tête : déposez-le sur le bord haut ou bas d’une carte, dans un espace ou sous une colonne pour le placer ; déposez-le au milieu d’un autre groupe pour les fusionner.</li>
<li>Survolez l’espace entre deux groupes et cliquez sur la ligne, ou survolez le bas d’une colonne, pour y ajouter un groupe.</li>
<li>Cliquez sur une zone vide de l’en-tête d’un groupe pour le replier ou le déplier ; double-cliquez sur son nom pour le modifier.</li>
</ul>`,
  'help.select.html': `<h4>Sélectionner des groupes</h4>
<ul>
<li>Tracez un cadre sur une zone vide du tableau, ou <kbd>Ctrl</kbd>/<kbd>⌘</kbd>+clic sur un en-tête. <kbd>Shift</kbd> inverse, <kbd>Ctrl</kbd>/<kbd>⌘</kbd> ajoute.</li>
<li>Tant que des groupes sont sélectionnés, un clic sélectionne au lieu d’ouvrir les liens. Faites-en glisser un pour tous les déplacer ; <kbd>Suppr</kbd> les supprime ; <kbd>Échap</kbd> désélectionne.</li>
<li>Liens et dossiers : <kbd>Shift</kbd>+clic pour sélectionner ; la sélection reste dans le groupe du premier élément. Un clic droit sur un élément sélectionné propose des actions pour tous.</li>
<li><kbd>Shift</kbd>+glisser un cadre n’importe où : sur deux groupes ou plus, un en-tête ou la majeure partie d’un groupe, il sélectionne des groupes ; à l’intérieur d’un groupe, il sélectionne ses liens et dossiers.</li>
</ul>`,
  'help.notes.html': `<h4>Notes et symboles</h4>
<ul>
<li>Les notes de groupe sont en Markdown, avec cases à cocher (<code>[ ]</code>, <code>[x]</code>) et formules : <code>$…$</code> ou <code>\\(…\\)</code> dans le texte, <code>$$…$$</code> ou <code>\\[…\\]</code> sur une ligne à part, et des environnements LaTeX comme <code>\\begin{align}…\\end{align}</code> ou <code>\\begin{pmatrix}…\\end{pmatrix}</code>.</li>
<li>Un symbole est un emoji, une lettre, un chiffre ou le logo tabcat ; dans l’éditeur, cherchez les emojis par leur nom (en anglais).</li>
</ul>`,
  'help.memory.html': `<h4>Mémoire</h4>
<ul>
<li><b>Suspendre</b> décharge les onglets inactifs (ils se rechargent à l’ouverture) ; <b>Doublons</b> ferme les onglets en double.</li>
<li>La suspension automatique après N minutes d’inactivité se règle dans les Paramètres.</li>
</ul>`,
  'help.keys.html': `<h4>Raccourcis</h4>
<table class="keys">
<tr><td><kbd>Ctrl</kbd>+<kbd>F</kbd></td><td>Rechercher</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd></td><td>Annuler / rétablir (suppression, déplacement, enregistrement, fermeture des doublons…)</td></tr>
<tr><td><kbd>?</kbd></td><td>Ce guide</td></tr>
<tr><td><kbd>Suppr</kbd> · <kbd>Échap</kbd></td><td>Supprimer / désélectionner les groupes sélectionnés</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Entrée</kbd></td><td>Enregistrer une note ou l’éditeur</td></tr>
<tr><td>Lettre dans un menu</td><td>Exécute cette entrée du menu clic droit / ⋯ (p. ex. <kbd>D</kbd> supprimer, <kbd>E</kbd> modifier)</td></tr>
<tr><td><kbd>Alt</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd> / <kbd>A</kbd></td><td>Enregistrer cet onglet / cette fenêtre (partout)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>X</kbd></td><td>Faire venir le tableau de bord ; encore pour revenir (partout)</td></tr>
</table>`,
  'help.data.html': `<h4>Vos données</h4>
<p>Tout est stocké dans ce navigateur par l’extension, jamais sur un serveur. Exportez-les / importez-les (ou seulement vos paramètres) dans les Paramètres.</p>`,
  'side.mail': 'Boîte aux lettres', 'mail.title': 'Boîte aux lettres', 'mail.selectAll': 'Tout sélectionner', 'mail.select': 'Sélectionner', 'mail.deleteN': 'Supprimer ({n})', 'mail.delete': 'Supprimer', 'mail.answerFirst': 'Supprimable une fois la réponse donnée', 'mail.none': 'Aucun message.', 'mail.invite': '{name} a partagé l’espace de travail {ws}', 'mail.accepted': '{name} a accepté votre invitation à {ws}', 'mail.declined': '{name} a refusé votre invitation à {ws}', 'mail.accept': 'Accepter', 'mail.decline': 'Refuser', 'mail.didAccept': 'Acceptée', 'mail.didDecline': 'Refusée', 'mail.badge': { one: '{n} invitation en attente', other: '{n} invitations en attente' }, 'mail.gone': 'Cet espace de travail partagé n’existe plus.', 'mail.answered': 'Vous avez déjà répondu à cette invitation.', 'mail.failed': 'Impossible de joindre le serveur. Veuillez réessayer.', 'toast.mailDeleted': { one: 'Message supprimé', other: '{n} messages supprimés' }, 'noun.mail': 'le message', 'noun.mailN': '{n} messages', 'role.owner': 'Propriétaire', 'role.editor': 'Éditeur', 'role.manager': 'Gestionnaire', 'share.demoteTitle': 'En tant que {role}, vous ne pourrez plus modifier les rôles des membres.', 'share.demoteOk': 'Changer', 'share.chipInvited': 'Invité', 'role.viewer': 'Lecteur', 'share.canEdit': 'Peut modifier', 'share.chipManager': 'Gestionnaire', 'nf.title': 'Il n’y a rien ici.', 'nf.text': 'L’adresse est peut-être mal saisie, ou la page a été déplacée.', 'nf.home': 'Aller au tableau de bord', 'share.viewing': 'Lecture seule', 'share.readOnly': 'Les lecteurs ne peuvent pas modifier l’espace de travail.', 'share.menu': 'Partager', 'share.tip': 'Partager', 'share.removeAll': 'Retirer tout le monde', 'share.removeAllTitle': 'Retirer tout le monde de cet espace de travail ?', 'share.removeAllText': 'Vous seul resterez. Les personnes retirées seront prévenues par courrier.', 'mail.removed': 'Vous avez été retiré de {name}/{ws}.', 'mail.left': '{name} a quitté {ws}.', 'mail.clear': 'Tout supprimer', 'mail.clearTitle': 'Supprimer tout le courrier ?', 'mail.prev': 'Précédent', 'mail.next': 'Suivant', 'side.shared': 'Partagés avec vous', 'side.sharedLabel': 'Partagés', 'share.share': 'Partager', 'share.manage': 'Gérer le partage', 'share.title': 'Partager {ws}', 'share.me': '(vous)', 'share.invited': 'Invité · {role}', 'share.cancelInvite': 'Annuler l’invitation', 'share.username': 'Nom d’utilisateur', 'share.invite': 'Inviter', 'share.roleOf': 'Rôle de {name}', 'share.role': 'Rôle', 'share.makeOwner': 'Rendre propriétaire…', 'share.ownerTitle': 'Rendre {name} propriétaire ?', 'share.ownerText': 'En cédant la propriété, vous devenez gestionnaire.', 'share.ownerOk': 'Transférer', 'share.remove': 'Retirer', 'share.removeTitle': 'Retirer {name} ?', 'share.removeText': 'Cette personne ne verra plus cet espace de travail.', 'share.deleteAll': 'Supprimer pour tous', 'share.deleteTitle': 'Supprimer « {ws} » pour tous ?', 'share.deleteText': 'Il disparaît aussi pour tous ceux avec qui vous l’avez partagé, prévenus par courrier. Votre espace de travail va dans Supprimés récemment.', 'share.leave': 'Quitter l’espace de travail', 'share.leaveTitle': 'Quitter « {ws} » ?', 'share.leaveText': 'Vous ne pourrez plus ouvrir cet espace de travail avant d’être invité à nouveau.', 'share.leaveOk': 'Quitter', 'share.note': 'Invitez quelqu’un par son nom d’utilisateur pour utiliser cet espace de travail ensemble.', 'share.errNoUser': 'Ce compte n’existe pas ou a été supprimé.', 'share.errSelf': 'C’est vous.', 'share.errMember': 'Cette personne en fait déjà partie.', 'share.errAsked': 'Cette personne est déjà invitée.', 'share.errFailed': 'Impossible d’envoyer l’invitation. Veuillez réessayer.', 'share.failed': 'Impossible de modifier. Veuillez réessayer.', 'toast.shareDeleted': '« {name} » supprimé pour tous', 'toast.shareLeft': 'Vous avez quitté « {name} »',

  names: {
    order: 'noun-adj',
    adjectives: ['tranquille', a('doré', 'dorée'), a('curieux', 'curieuse'), 'rapide', a('serein', 'sereine'), a('argenté', 'argentée'),
      'agile', a('joyeux', 'joyeuse'), a('doux', 'douce'), a('brillant', 'brillante'), 'calme', a('vaillant', 'vaillante'),
      a('brumeux', 'brumeuse'), a('ambré', 'ambrée'), a('ensoleillé', 'ensoleillée'), a('discret', 'discrète')],
    nouns: [['Loutre', 'f'], ['Érable', 'm'], ['Comète', 'f'], ['Galet', 'm'], ['Port', 'm'], ['Prairie', 'f'], ['Lanterne', 'f'], ['Faucon', 'm'],
      ['Saule', 'm'], ['Braise', 'f'], ['Canyon', 'm'], ['Fougère', 'f'], ['Orbite', 'f'], ['Matou', 'm'], ['Biscuit', 'm'], ['Brise', 'f']],
  },
};
