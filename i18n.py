"""UI strings only; tournament names, IDs and stored events are never translated."""
import re
from translations import FR, DE, ES
LANGUAGE_OPTIONS = (('NL','nl'),('EN','en'),('FR','fr'),('DE','de'),('ES','es'))
LANGUAGES = tuple(code for _, code in LANGUAGE_OPTIONS)
LANGUAGE_NAMES = (('Nederlands','nl'),('English','en'),('Français','fr'),('Deutsch','de'),('Español','es'))
LOCALES = {'nl':'nl_BE','en':'en_GB','fr':'fr_FR','de':'de_DE','es':'es_ES'}
_language = 'nl'
EN = {
    'Klik om de status te wijzigen.': 'Click to change status.',
'Acties':'Actions',
'Spelers laden…':'Load players…','Spelerslijst opslaan…':'Save player list…','Spelersbestanden (*.csv *.arena);;CSV (*.csv);;Arena Pairing (*.arena)':'Player files (*.csv *.arena);;CSV (*.csv);;Arena Pairing (*.arena)',
'Selecteer aanwezige spelers. Vul ontbrekende sterktes aan. Bestaande spelers worden niet gewijzigd.':'Select attending players. Fill in missing ratings. Existing players are not changed.',
'Zoek op naam…':'Search by name…','Alles selecteren':'Select all','Niets selecteren':'Deselect all','Selectie':'Select','Reeds aanwezig':'Already present','Spelers toevoegen':'Add players','{n} spelers geselecteerd':'{n} players selected',
'Leeg spelersbestand':'Empty player file','Ongeldige CSV-kolommen':'Invalid CSV columns','CSV vereist een kolom Naam of Name':'CSV requires a Naam or Name column','Kies een CSV-bestand':'Choose a CSV file',

'Klik voor onmiddellijk spelersoverzicht.':'Click to open player overview immediately.',
'Spelersoverzicht':'Player overview','Tegenstander':'Opponent','Kleur':'Colour','Punten':'Points',
'Klik voor spelersoverzicht; dubbelklik voor Spelersbeheer.':'Click for player overview; double-click to manage player.', 
'Speelsterktesysteem':'Rating system','Clubschaal 1–10':'Club scale 1–10','Elo-rating':'Elo rating','Elo-rating (1–4000)':'Elo rating (1–4000)','Elo-rating 1–4000, geheel getal':'Elo rating 1–4000, whole number','Ongeldig speelsterktesysteem':'Invalid rating system',
'Annuleer':'Cancel', 'Vrije keuze':'Unassigned', 'Geen toernooi geopend':'No tournament open',
'Toernooifase':'Tournament phase', 'Ready — langst wachtende eerst. Klik op een kandidaat om te paren.':'Ready — longest waiting first. Click an opponent to pair.',
'Lopende partijen — klik op Plays voor de uitslag':'Games in progress — click Plays to enter a result',
'Sleep om de ruimte tussen Ready en Lopende partijen te verdelen. Beeld → Automatische ruimteverdeling herstelt de automatische verdeling.':'Drag to divide space between Ready and Games in progress. View → Automatic layout restores the automatic layout.',
'Bestand':'File','Beeld':'View','Automatische ruimteverdeling':'Automatic layout','Nieuw toernooi':'New tournament','Naam:':'Name:',
'Nieuw toernooibestand':'New tournament file','Toernooi openen':'Open tournament','Arena Pairing (*.arena);;Alle bestanden (*)':'Arena Pairing (*.arena);;All files (*)',
'Speler toevoegen':'Add player','Handmatig paren':'Manual pairing','Uitslag registreren':'Enter result','Bordnummer':'Board number',
'Klassement':'Standings','Partijhistoriek':'Game history','Gebeurtenissenlogboek':'Event log','Back-up maken':'Create backup',
'Back-up kiezen':'Choose backup','Alle bestanden (*)':'All files (*)','Herstel naar nieuw bestand':'Restore to new file',
'Nieuw':'New','Openen / hervatten':'Open / resume','Naam':'Name','Laatste 2':'Last 2','Optie 1':'Option 1','Optie 2':'Option 2','Optie 3':'Option 3','Optie 4':'Option 4',
'Wit':'White','Zwart':'Black','Bord':'Board','Resultaat':'Result','Uitslag':'Result','Kleuren wisselen':'Swap colours','＋ Speler':'＋ Player','Spelersbeheer':'Manage players','Manueel paren':'Manual pairing','Logboek':'Log',
'Pauze / gestopt':'Paused / stopped','Speler':'Player','Opnieuw Ready':'Ready again','Openen':'Open','Herstellen uit back-up':'Restore backup','Afsluiten':'Quit',
'Open of maak eerst een toernooi.':'Open or create a tournament first.','Selecteer eerst een rij.':'Select a row first.','Minstens twee Ready-spelers nodig.':'At least two Ready players are required.',
'Paring vastleggen':'Confirm pairing','Speler wijzigen':'Edit player','Beschikbaarheid':'Availability','Sluiten':'Close','Plaats':'Rank','Gespeeld':'Score / Games','W / R / V':'W / D / L','Nr':'No.','Duur':'Duration','Uitslag corrigeren':'Correct result','Tijd':'Time','Gebeurtenis':'Event','Gegevens':'Data',
'Toernooi hervat':'Tournament resumed','Controleer de Ready-lijst en de lopende partijen. Registreer eventueel tijdens de onderbreking afgewerkte partijen.':'Check the Ready list and games in progress. Enter any results completed during the interruption.',
'Klik om een uitslag te kiezen of te annuleren.':'Click to select a result or cancel the pairing.','Speelsterkte (1–10)':'Strength (1–10)','Speler 1':'Player 1','Speler 2':'Player 2','Kies uitslag':'Choose result','Kies eerst een uitslag.':'Choose a result first.',
'Paring annuleren':'Cancel pairing','Paring annuleren zonder uitslag?':'Cancel pairing without a result?','Naam / speelsterkte':'Name / strength','Beschikbaarheid / na partij':'Availability / after game','Geannuleerd':'Cancelled','Lopend':'In progress','Kies een afgewerkte partij.':'Select a completed game.',
'Wit – zwart':'White – black','Bord (optioneel)':'Board (optional)','Handeling':'Action','Speelsterkte':'Strength','Fase':'Phase','Na partij':'After game','Nieuwe uitslag':'New result',
'Pauze':'Paused','Gestopt':'Stopped','Actief':'Active','Afronden':'Finishing','Afgesloten':'Closed','Recent ontmoet':'Recently played','Enige optie':'Only option','Minder passend':'Less suitable',
'Voltooide partijen terug vanaf de speler links in deze rij (−1 = laatste; annuleringen tellen niet mee): ':'Completed games ago for the player at the left of this row (−1 = last; cancelled games excluded): ',
'Optie {n} paren':'Pair option {n}','Optie {n} paren ({count})':'Pair option {n} ({count})','Schaaktoernooi {date}':'Chess tournament {date}',
'Ready: {r}    Playing: {p}    Pauze: {a}    Gestopt: {s}':'Ready: {r}    Playing: {p}    Paused: {a}    Stopped: {s}',
'Eerdere ontmoetingen: {n}':'Previous meetings: {n}','{name} daarna':'{name} afterwards','Verversen mislukt: {error}':'Refresh failed: {error}',
'Instellingen':'Settings','Taal':'Language','Lettergrootte':'Font size','Kleurstelling':'Colour theme','Systeemstandaard':'System default','Saliegroen':'Sage green','Leisteenblauw':'Slate blue','Warm ivoor':'Warm ivory','Donker grafiet':'Dark graphite','Standaardwaarden':'Defaults','Lettergrootte vergroten':'Increase font size','Lettergrootte verkleinen':'Decrease font size','Standaardlettergrootte':'Reset font size','Voorbeeld':'Preview','Toepassen':'Apply','Ja':'Yes','Nee':'No',
'Onbekende speler':'Unknown player','Onbekende partij':'Unknown game','Een speler kan niet tegen zichzelf spelen':'A player cannot play against themselves','Beide spelers moeten Ready zijn':'Both players must be Ready','Naam is verplicht':'Name is required','Ongeldige speelsterkte':'Invalid strength','Speelsterkte 1–10, maximaal één decimaal':'Strength 1–10, at most one decimal place','Ongeldig bordnummer':'Invalid board number','Ongeldige uitslag':'Invalid result','Back-up mag niet het actieve bestand zijn':'Backup must not be the active file','Toernooibestand bestaat niet':'Tournament file does not exist','Onbekend bestandsformaat':'Unknown file format','Databank beschadigd':'Database corrupted','Ongeldig toernooibestand':'Invalid tournament file','Toernooi is afgesloten':'Tournament is closed','Naam bestaat al; voeg bijvoorbeeld een initiaal toe':'Name already exists; add an initial, for example','Ongeldige status':'Invalid status','Registreer eerst uitslag of annuleer partij':'Enter a result or cancel the game first','Status is al ingesteld':'Status is already set','Ongeldige status na partij':'Invalid after-game status','Speler heeft geen lopende partij':'Player has no game in progress','Voorstel niet meer beschikbaar; kies eventueel handmatig':'Suggestion no longer available; try manual pairing','Ongeldige witspeler':'Invalid white player','Geen geldige paringen in deze kolom':'No valid pairings in this column','Een speler komt meermaals voor in de kolom':'A player appears more than once in the column','Geen automatische paringen in deze fase':'No automatic pairings in this phase','Kolom is gewijzigd; kies opnieuw':'Column has changed; choose again','Partij is niet lopend':'Game is not in progress','Alleen gespeelde partijen corrigeren':'Only completed games can be corrected','Uitslag is ongewijzigd':'Result is unchanged','Ongeldige toernooifase':'Invalid tournament phase','Fase is ongewijzigd':'Phase is unchanged','Werk lopende partijen eerst af':'Finish games in progress first','Back-up verwijst naar actief bestand':'Backup points to the active file','Herstel naar een nieuw bestand; overschrijven is niet toegestaan':'Restore to a new file; overwriting is not allowed','Ongeldige back-up':'Invalid backup',
'Kleuren wisselen?\n\nWit: {white} → {black}\nZwart: {black} → {white}':'Swap colours?\n\nWhite: {white} → {black}\nBlack: {black} → {white}',
'Huidige status':'Current status','Playing':'Playing','Opslaan':'Save','Niet opslaan':"Don't save",'Niet-opgeslagen wijzigingen':'Unsaved changes','Wijzigingen aan {name} opslaan?':'Save changes to {name}?',
'Nog geen spelers. Kies Speler toevoegen om te beginnen.':'No players yet. Choose Add player to begin.',
'Selecteer een speler, wijzig de gegevens en kies Opslaan. Het venster blijft open.':'Select a player, edit the details and choose Save. The window stays open.',

}

EN.update({'Start':'Start','Status':'Status','Ready':'Ready'})
FR.update({'Start':'Début','Status':'Statut','Ready':'Ready'})
DE.update({'Start':'Start','Status':'Status','Ready':'Ready'})
ES.update({'Start':'Inicio','Status':'Estado','Ready':'Ready'})

# Screen layouts use the same labels in menus, tabs and window titles.
EN.update({'Schermindeling':'Screen layout','Gecombineerd':'Combined','Tabbladen':'Tabs','Afzonderlijke vensters':'Separate windows','Lopende partijen':'Games in progress'})
FR.update({'Schermindeling':'Disposition','Gecombineerd':'Combinée','Tabbladen':'Onglets','Afzonderlijke vensters':'Fenêtres séparées','Lopende partijen':'Parties en cours'})
DE.update({'Schermindeling':'Ansichtslayout','Gecombineerd':'Kombiniert','Tabbladen':'Registerkarten','Afzonderlijke vensters':'Separate Fenster','Lopende partijen':'Laufende Partien'})
ES.update({'Schermindeling':'Distribución de pantalla','Gecombineerd':'Combinada','Tabbladen':'Pestañas','Afzonderlijke vensters':'Ventanas separadas','Lopende partijen':'Partidas en curso'})


# v0.22 print reports
EN.update({'Afdrukken': 'Print', 'Afdrukken…': 'Print…', 'Afdrukvoorbeeld': 'Print preview', 'Nieuwe paringen': 'New pairings', 'Deelnemerslijst': 'Player list', 'Partijen': 'Games', 'Pagina {page} van {total}': 'Page {page} of {total}', 'Geen gegevens.': 'No data.', 'Vorige pagina': 'Previous page', 'Volgende pagina': 'Next page', 'Hele pagina': 'Full page', 'PDF opslaan…': 'Save PDF…', 'PDF-bestand (*.pdf)': 'PDF file (*.pdf)', 'Bestaand PDF-bestand overschrijven?': 'Overwrite existing PDF file?', 'Afdrukken mislukt.': 'Printing failed.', 'PDF opslaan mislukt.': 'Saving PDF failed.', 'Papierformaat te klein voor dit overzicht.': 'Paper size is too small for this report.'})
FR.update({'Afdrukken': 'Imprimer', 'Afdrukken…': 'Imprimer…', 'Afdrukvoorbeeld': 'Aperçu avant impression', 'Nieuwe paringen': 'Nouveaux appariements', 'Deelnemerslijst': 'Liste des participants', 'Partijen': 'Parties', 'Pagina {page} van {total}': 'Page {page} sur {total}', 'Geen gegevens.': 'Aucune donnée.', 'Vorige pagina': 'Page précédente', 'Volgende pagina': 'Page suivante', 'Hele pagina': 'Page entière', 'PDF opslaan…': 'Enregistrer le PDF…', 'PDF-bestand (*.pdf)': 'Fichier PDF (*.pdf)', 'Bestaand PDF-bestand overschrijven?': 'Écraser le PDF existant ?', 'Afdrukken mislukt.': 'Échec de l’impression.', 'PDF opslaan mislukt.': 'Échec de l’enregistrement du PDF.', 'Papierformaat te klein voor dit overzicht.': 'Format de papier trop petit pour ce rapport.'})
DE.update({'Afdrukken': 'Drucken', 'Afdrukken…': 'Drucken…', 'Afdrukvoorbeeld': 'Druckvorschau', 'Nieuwe paringen': 'Neue Paarungen', 'Deelnemerslijst': 'Teilnehmerliste', 'Partijen': 'Partien', 'Pagina {page} van {total}': 'Seite {page} von {total}', 'Geen gegevens.': 'Keine Daten.', 'Vorige pagina': 'Vorherige Seite', 'Volgende pagina': 'Nächste Seite', 'Hele pagina': 'Ganze Seite', 'PDF opslaan…': 'PDF speichern…', 'PDF-bestand (*.pdf)': 'PDF-Datei (*.pdf)', 'Bestaand PDF-bestand overschrijven?': 'Vorhandene PDF-Datei überschreiben?', 'Afdrukken mislukt.': 'Drucken fehlgeschlagen.', 'PDF opslaan mislukt.': 'PDF konnte nicht gespeichert werden.', 'Papierformaat te klein voor dit overzicht.': 'Papierformat für diesen Bericht zu klein.'})
ES.update({'Afdrukken': 'Imprimir', 'Afdrukken…': 'Imprimir…', 'Afdrukvoorbeeld': 'Vista previa', 'Nieuwe paringen': 'Nuevos emparejamientos', 'Deelnemerslijst': 'Lista de participantes', 'Partijen': 'Partidas', 'Pagina {page} van {total}': 'Página {page} de {total}', 'Geen gegevens.': 'No hay datos.', 'Vorige pagina': 'Página anterior', 'Volgende pagina': 'Página siguiente', 'Hele pagina': 'Página completa', 'PDF opslaan…': 'Guardar PDF…', 'PDF-bestand (*.pdf)': 'Archivo PDF (*.pdf)', 'Bestaand PDF-bestand overschrijven?': '¿Sobrescribir el PDF existente?', 'Afdrukken mislukt.': 'Error al imprimir.', 'PDF opslaan mislukt.': 'Error al guardar el PDF.', 'Papierformaat te klein voor dit overzicht.': 'El tamaño de papel es demasiado pequeño para este informe.'})


# v0.23 automatic boards and FIDE lookup
EN.update({'Bordnummers automatisch toekennen': 'Assign board numbers automatically', 'Gebruik het laagste vrije bordnummer bij nieuwe paringen.': 'Use the lowest free board number for new pairings.', 'FIDE-speler zoeken…': 'Find FIDE player…', 'FIDE-lijst kiezen…': 'Choose FIDE list…', 'Geen FIDE-lijst gekozen': 'No FIDE list selected', 'Naam of FIDE-nummer': 'Name or FIDE ID', 'Federatie (optioneel)': 'Federation (optional)', 'Federatie': 'Federation', 'FIDE-nummer': 'FIDE ID', 'Titel': 'Title', 'Geboortejaar': 'Year of birth', 'Flag': 'Flag', 'Zoeken': 'Search', 'Tekstbestand (*.txt);;Alle bestanden (*)': 'Text file (*.txt);;All files (*)', 'Ratinglijst {month} — {n} resultaten': 'Rating list {month} — {n} results', 'Meer resultaten; verfijn de zoekopdracht.': 'More results; refine the search.', 'Geef een naam, FIDE-nummer of federatie op.': 'Enter a name, FIDE ID or federation.', 'Onbekend FIDE-bestandsformaat': 'Unknown FIDE file format'})
FR.update({'Bordnummers automatisch toekennen': 'Attribuer les numéros d’échiquier automatiquement', 'Gebruik het laagste vrije bordnummer bij nieuwe paringen.': 'Utiliser le plus petit numéro d’échiquier libre pour les nouveaux appariements.', 'FIDE-speler zoeken…': 'Rechercher un joueur FIDE…', 'FIDE-lijst kiezen…': 'Choisir la liste FIDE…', 'Geen FIDE-lijst gekozen': 'Aucune liste FIDE choisie', 'Naam of FIDE-nummer': 'Nom ou numéro FIDE', 'Federatie (optioneel)': 'Fédération (facultatif)', 'Federatie': 'Fédération', 'FIDE-nummer': 'Numéro FIDE', 'Titel': 'Titre', 'Geboortejaar': 'Année de naissance', 'Flag': 'Indicateur', 'Zoeken': 'Rechercher', 'Tekstbestand (*.txt);;Alle bestanden (*)': 'Fichier texte (*.txt);;Tous les fichiers (*)', 'Ratinglijst {month} — {n} resultaten': 'Liste de classement {month} — {n} résultats', 'Meer resultaten; verfijn de zoekopdracht.': 'Plus de résultats ; affinez la recherche.', 'Geef een naam, FIDE-nummer of federatie op.': 'Saisissez un nom, un numéro FIDE ou une fédération.', 'Onbekend FIDE-bestandsformaat': 'Format de fichier FIDE inconnu'})
DE.update({'Bordnummers automatisch toekennen': 'Brettnummern automatisch vergeben', 'Gebruik het laagste vrije bordnummer bij nieuwe paringen.': 'Bei neuen Paarungen die kleinste freie Brettnummer verwenden.', 'FIDE-speler zoeken…': 'FIDE-Spieler suchen…', 'FIDE-lijst kiezen…': 'FIDE-Liste auswählen…', 'Geen FIDE-lijst gekozen': 'Keine FIDE-Liste ausgewählt', 'Naam of FIDE-nummer': 'Name oder FIDE-ID', 'Federatie (optioneel)': 'Verband (optional)', 'Federatie': 'Verband', 'FIDE-nummer': 'FIDE-ID', 'Titel': 'Titel', 'Geboortejaar': 'Geburtsjahr', 'Flag': 'Kennzeichen', 'Zoeken': 'Suchen', 'Tekstbestand (*.txt);;Alle bestanden (*)': 'Textdatei (*.txt);;Alle Dateien (*)', 'Ratinglijst {month} — {n} resultaten': 'Ratingliste {month} — {n} Ergebnisse', 'Meer resultaten; verfijn de zoekopdracht.': 'Weitere Ergebnisse; Suche verfeinern.', 'Geef een naam, FIDE-nummer of federatie op.': 'Name, FIDE-ID oder Verband eingeben.', 'Onbekend FIDE-bestandsformaat': 'Unbekanntes FIDE-Dateiformat'})
ES.update({'Bordnummers automatisch toekennen': 'Asignar números de tablero automáticamente', 'Gebruik het laagste vrije bordnummer bij nieuwe paringen.': 'Usar el número de tablero libre más bajo para los nuevos emparejamientos.', 'FIDE-speler zoeken…': 'Buscar jugador FIDE…', 'FIDE-lijst kiezen…': 'Elegir lista FIDE…', 'Geen FIDE-lijst gekozen': 'Ninguna lista FIDE seleccionada', 'Naam of FIDE-nummer': 'Nombre o ID FIDE', 'Federatie (optioneel)': 'Federación (opcional)', 'Federatie': 'Federación', 'FIDE-nummer': 'ID FIDE', 'Titel': 'Título', 'Geboortejaar': 'Año de nacimiento', 'Flag': 'Indicador', 'Zoeken': 'Buscar', 'Tekstbestand (*.txt);;Alle bestanden (*)': 'Archivo de texto (*.txt);;Todos los archivos (*)', 'Ratinglijst {month} — {n} resultaten': 'Lista de clasificación {month} — {n} resultados', 'Meer resultaten; verfijn de zoekopdracht.': 'Más resultados; refine la búsqueda.', 'Geef een naam, FIDE-nummer of federatie op.': 'Introduzca un nombre, ID FIDE o federación.', 'Onbekend FIDE-bestandsformaat': 'Formato de archivo FIDE desconocido'})


# v0.25 About dialog
EN.update({'Over': 'About', 'Help': 'Help', 'Over Arena Pairing': 'About Arena Pairing', 'Versie {version}': 'Version {version}', 'Opensourcesoftware': 'Open-source software', 'Dit programma wordt geleverd zonder garantie.': 'This program comes with no warranty.', 'Projectwebsite en broncode': 'Project website and source code'})
FR.update({'Over': 'À propos', 'Help': 'Aide', 'Over Arena Pairing': 'À propos d’Arena Pairing', 'Versie {version}': 'Version {version}', 'Opensourcesoftware': 'Logiciel open source', 'Dit programma wordt geleverd zonder garantie.': 'Ce logiciel est fourni sans garantie.', 'Projectwebsite en broncode': 'Site du projet et code source'})
DE.update({'Over': 'Über', 'Help': 'Hilfe', 'Over Arena Pairing': 'Über Arena Pairing', 'Versie {version}': 'Version {version}', 'Opensourcesoftware': 'Open-Source-Software', 'Dit programma wordt geleverd zonder garantie.': 'Dieses Programm wird ohne Gewährleistung bereitgestellt.', 'Projectwebsite en broncode': 'Projektwebsite und Quellcode'})
ES.update({'Over': 'Acerca de', 'Help': 'Ayuda', 'Over Arena Pairing': 'Acerca de Arena Pairing', 'Versie {version}': 'Versión {version}', 'Opensourcesoftware': 'Software de código abierto', 'Dit programma wordt geleverd zonder garantie.': 'Este programa se proporciona sin garantía.', 'Projectwebsite en broncode': 'Sitio web del proyecto y código fuente'})

EN.update({'Kies een speler voor het afdrukvoorbeeld.': 'Choose a player for the print preview.'})

FR.update({'Kies een speler voor het afdrukvoorbeeld.': 'Choisissez un joueur pour l’aperçu avant impression.'})

DE.update({'Kies een speler voor het afdrukvoorbeeld.': 'Wählen Sie einen Spieler für die Druckvorschau.'})

ES.update({'Kies een speler voor het afdrukvoorbeeld.': 'Seleccione un jugador para la vista previa de impresión.'})

EN.update({'Spelersoverzichten…': 'Player overviews…', 'Spelersoverzichten afdrukken': 'Print player overviews', 'Selecteer de spelers van wie je een overzicht wilt afdrukken.': 'Select the players for whom you want to print an overview.', '{n} van {total} spelers geselecteerd': '{n} of {total} players selected'})
FR.update({'Spelersoverzichten…': 'Fiches des joueurs…', 'Spelersoverzichten afdrukken': 'Imprimer les fiches des joueurs', 'Selecteer de spelers van wie je een overzicht wilt afdrukken.': 'Sélectionnez les joueurs dont vous souhaitez imprimer la fiche.', '{n} van {total} spelers geselecteerd': '{n} joueurs sélectionnés sur {total}'})
DE.update({'Spelersoverzichten…': 'Spielerübersichten…', 'Spelersoverzichten afdrukken': 'Spielerübersichten drucken', 'Selecteer de spelers van wie je een overzicht wilt afdrukken.': 'Wählen Sie die Spieler aus, deren Übersicht Sie drucken möchten.', '{n} van {total} spelers geselecteerd': '{n} von {total} Spielern ausgewählt'})
ES.update({'Spelersoverzichten…': 'Fichas de jugadores…', 'Spelersoverzichten afdrukken': 'Imprimir fichas de jugadores', 'Selecteer de spelers van wie je een overzicht wilt afdrukken.': 'Seleccione los jugadores cuyas fichas desea imprimir.', '{n} van {total} spelers geselecteerd': '{n} de {total} jugadores seleccionados'})

# Short PDF filename labels (independent of report and menu titles).
EN.update({'Paringen':'Pairings','Lijst':'List','Historiek':'History','Spelers':'Players'})
FR.update({'Paringen':'Appariements','Lijst':'Liste','Historiek':'Historique','Spelers':'Joueurs'})
DE.update({'Paringen':'Paarungen','Lijst':'Liste','Historiek':'Verlauf','Spelers':'Spieler'})
ES.update({'Paringen':'Emparejamientos','Lijst':'Lista','Historiek':'Historial','Spelers':'Jugadores'})

EN.update({'Terug': 'Ago', 'Terug: −1 is de laatste voltooide eigen partij. Lopende en geannuleerde partijen tellen niet mee.': 'Ago: −1 is the last completed personal game. Ongoing and cancelled games are excluded.', 'Rechtsklik voor spelersoverzichten.': 'Right-click for player overviews.'})
FR.update({'Terug': 'Recul', 'Terug: −1 is de laatste voltooide eigen partij. Lopende en geannuleerde partijen tellen niet mee.': 'Recul : −1 désigne la dernière partie personnelle terminée. Les parties en cours et annulées sont exclues.', 'Rechtsklik voor spelersoverzichten.': 'Clic droit pour les fiches des joueurs.'})
DE.update({'Terug': 'Zurück', 'Terug: −1 is de laatste voltooide eigen partij. Lopende en geannuleerde partijen tellen niet mee.': 'Zurück: −1 ist die letzte eigene abgeschlossene Partie. Laufende und annullierte Partien zählen nicht.', 'Rechtsklik voor spelersoverzichten.': 'Rechtsklick für Spielerübersichten.'})
ES.update({'Terug': 'Atrás', 'Terug: −1 is de laatste voltooide eigen partij. Lopende en geannuleerde partijen tellen niet mee.': 'Atrás: −1 es la última partida propia terminada. Las partidas en curso y anuladas no cuentan.', 'Rechtsklik voor spelersoverzichten.': 'Clic derecho para ver las fichas de los jugadores.'})

EN.update({'Toernooi hernoemen…':'Rename tournament…','Toernooinaam is ongewijzigd':'Tournament name is unchanged'})
FR.update({'Toernooi hernoemen…':'Renommer le tournoi…','Toernooinaam is ongewijzigd':'Le nom du tournoi est inchangé'})
DE.update({'Toernooi hernoemen…':'Turnier umbenennen…','Toernooinaam is ongewijzigd':'Der Turniername ist unverändert'})
ES.update({'Toernooi hernoemen…':'Cambiar el nombre del torneo…','Toernooinaam is ongewijzigd':'El nombre del torneo no ha cambiado'})

TRANSLATIONS = {'en':EN, 'fr':FR, 'de':DE, 'es':ES}

def set_language(language):
    global _language
    _language = language if language in LANGUAGES else 'nl'

def language(): return _language

def tr(source, **values):
    text = TRANSLATIONS.get(_language, {}).get(source, source)
    return text.format(**values) if values else text

ERROR_PREFIXES = (
    ('Ongeldig CSV-record op regel ', 'Invalid CSV record at line ', 'Enregistrement CSV non valide à la ligne ', 'Ungültiger CSV-Datensatz in Zeile ', 'Registro CSV no válido en la línea '),
    ('Naam ontbreekt op CSV-regel ', 'Name missing on CSV line ', 'Nom manquant à la ligne CSV ', 'Name fehlt in CSV-Zeile ', 'Falta el nombre en la línea CSV '),
    ('Dubbele naam in spelersbestand: ', 'Duplicate name in player file: ', 'Nom en double dans le fichier de joueurs : ', 'Doppelter Name in Spielerdatei: ', 'Nombre duplicado en el archivo de jugadores: '),
    ('Onbekend gebeurtenistype: ', 'Unknown event type: ', 'Type d’événement inconnu : ', 'Unbekannter Ereignistyp: ', 'Tipo de evento desconocido: '),
    ('Het toernooibestand is opgeslagen, maar de automatische back-up is mislukt. Er is mogelijk geen actuele reservekopie. Controleer de opslaglocatie en maak een back-up via Bestand → Back-up maken.\n\nTechnische details: ', 'The tournament file has been saved, but the automatic backup failed. There may be no up-to-date backup. Check the storage location and create a backup via File → Create backup.\n\nTechnical details: ', 'Le fichier du tournoi a été enregistré, mais la sauvegarde automatique a échoué. Il se peut qu’aucune copie de sauvegarde à jour ne soit disponible. Vérifiez l’emplacement de stockage et créez une sauvegarde via Fichier → Créer une sauvegarde.\n\nDétails techniques : ', 'Die Turnierdatei wurde gespeichert, aber die automatische Sicherung ist fehlgeschlagen. Möglicherweise gibt es keine aktuelle Sicherungskopie. Prüfen Sie den Speicherort und erstellen Sie eine Sicherung über Datei → Sicherung erstellen.\n\nTechnische Details: ', 'El archivo del torneo se ha guardado, pero la copia de seguridad automática ha fallado. Es posible que no haya una copia actualizada. Compruebe la ubicación de almacenamiento y cree una copia desde Archivo → Crear copia de seguridad.\n\nDetalles técnicos: '),
)

def error_text(error):
    text = str(error)
    if _language == 'nl': return text
    translations = TRANSLATIONS[_language]
    if text in translations: return translations[text]
    m = re.fullmatch(r'Bord (\d+) is al in gebruik',text)
    if m:
        return {'en':'Board {n} is already in use', 'fr':'L’échiquier {n} est déjà utilisé', 'de':'Brett {n} ist bereits belegt', 'es':'El tablero {n} ya está ocupado'}[_language].format(n=m[1])
    for row in ERROR_PREFIXES:
        if text.startswith(row[0]): return row[LANGUAGES.index(_language)]+text[len(row[0]):]
    return text
