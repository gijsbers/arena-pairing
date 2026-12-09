# Arena Pairing — User Guide

*Flexible ad hoc pairing for chess tournaments*

**More chess, less waiting.**

English edition — v1.0.0

Illustrations show example tournaments and may display an earlier version of the interface. All FIDE search examples use fictional data.

## Contents

1. [Welcome to Arena Pairing](#1-welcome-to-arena-pairing)
2. [Installation and first start](#2-installation-and-first-start)
3. [Your first tournament](#3-your-first-tournament)
4. [Tournament files](#4-tournament-files)
5. [Players and availability](#5-players-and-availability)
6. [Rating systems](#6-rating-systems)
7. [The main window](#7-the-main-window)
8. [Understanding pairing suggestions](#8-understanding-pairing-suggestions)
9. [Starting games](#9-starting-games)
10. [Recording results and managing games](#10-recording-results-and-managing-games)
11. [Player overviews and game history](#11-player-overviews-and-game-history)
12. [Standings](#12-standings)
13. [Reusing player lists](#13-reusing-player-lists)
14. [Finding players in a FIDE rating list](#14-finding-players-in-a-fide-rating-list)
15. [Printing and saving PDFs](#15-printing-and-saving-pdfs)
16. [Personal preferences](#16-personal-preferences)
17. [Saving, backups and recovery](#17-saving-backups-and-recovery)
18. [Finishing a tournament](#18-finishing-a-tournament)
19. [Practical examples](#19-practical-examples)
20. [Frequently asked questions](#20-frequently-asked-questions)
21. [Quick reference](#21-quick-reference)

## 1. Welcome to Arena Pairing

Arena Pairing is a free, open-source desktop application for organisers of chess club competitions, informal tournaments and other chess gatherings. It is designed for events where players can start another game as soon as a suitable opponent becomes available.

In a conventional round-based tournament, a player who finishes early may have to wait for the other games to end. Arena Pairing removes that requirement. New games can begin while others are still being played. Players may arrive late, take a break or leave early without disrupting a fixed round schedule.

The aim is to encourage enjoyable games, reasonably balanced opposition, variety and appropriate challenges for players of different strengths. The application suggests opponents and helps the organiser keep track of the event. **The organiser decides which games actually take place.** Nothing is paired merely because a suggestion appears on the screen.

Arena Pairing does not prescribe a playing time, control chess clocks, enforce the rules of chess or decide prizes. The application is not a Swiss-system pairing engine or an online arena scoring system.

All tournament work takes place locally on your computer. There is no account, online tournament service or internet connection required during play. The organiser can use a single computer and announce the pairings verbally, or distribute printed pairings, or show them on a secondary screen.

## 2. Installation and first start

### Windows

Use the Windows x64 installer supplied for your version of Arena Pairing. The current installer targets 64-bit Windows 10 and 11. You do not need to install Python separately.

1. Open the installer and select your preferred installation language.
2. Review the installation location. A fresh installation normally uses `%LOCALAPPDATA%\Programs\Arena Pairing`.
3. Follow the setup wizard and launch Arena Pairing when installation has finished.

Arena Pairing requires the Microsoft Visual C++ Redistributable (x64). If a suitable version is already present, setup proceeds normally. Otherwise, setup explains the requirement, shows the detected and required versions and asks for permission to download the runtime directly from Microsoft. Read the information before consenting. Windows may ask for administrator permission for the Microsoft installer. If a restart is required, restart Windows and run Arena Pairing setup again. If you decline or the prerequisite cannot be installed, setup stops.

The Microsoft runtime is a shared system component and is not removed when you uninstall Arena Pairing. Keep your tournament files independently of the program installation.

![Windows installation location](screenshots/S01_Windows_install.png)

### Linux

Download the x86-64 AppImage from the [release page](https://github.com/gijsbers/arena-pairing/releases/tag/v1.0.0). Save it in a directory of your choice and make it executable. For example:

```sh
chmod +x ArenaPairing-v1.0.0-Linux-x86_64.AppImage
./ArenaPairing-v1.0.0-Linux-x86_64.AppImage
```

The AppImage targets 64-bit Linux with glibc 2.35 or newer and compatible desktop libraries. If FUSE is unavailable, use `APPIMAGE_EXTRACT_AND_RUN=1` before the command. Native printing requires the system CUPS library; PDF export works without it.

The application can also be run from its Python source. With Python 3.13 and the required system libraries, open a terminal in the extracted source directory:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

The dependency installation normally needs internet access; normal tournament operation does not. Linux system package requirements may differ by distribution. For distribution-specific build and system requirements, see [LINUX-BUILD.md](https://github.com/gijsbers/arena-pairing/blob/v1.0.0/LINUX-BUILD.md).

### Choosing a language

On first start, use the language selector at the upper right of the menu bar. The available languages are Dutch, English, French, German and Spanish. You can subsequently change your language through **View → Settings**. This guide uses the English interface.

The program initially has no tournament open. This is normal: create a tournament or open an existing one to activate the relevant controls.

## 3. Your first tournament

Try a small practice event before using Arena Pairing at a club meeting. The following example uses four fictional players and the Elo rating system.

1. Choose **File → New tournament**. Enter a tournament name, select **Elo rating**, and save the new `.arena` file in a convenient folder.
2. Use **＋ Player** (the add-player button) to register Anna (1500), Ben (1540), Clara (1600) and David (1640). Each new player becomes Ready.
3. Look at the Ready table. Suggested opponents appear under **Option 1** through **Option 4**, depending on availability.
4. Click a suggested opponent and review the pairing confirmation. Confirm the colours and, if desired, a board number. Alternatively, use **Pair option 1** to start all the games shown in that column.
5. The paired players move to **Games in progress**. Imagine that one game finishes. Click its **Plays** cell and choose the correct result. The players return to Ready unless another availability has been requested.
6. Continue pairing and recording results. Open **Standings** or **Game history** to inspect what has happened.
7. Exit the application. Start it again and choose **File → Open / resume** to reopen your practice file. There is no separate Save tournament command: confirmed changes have already been stored.

![New tournament](screenshots/S02_New_tournament.png)

![Initial pairing suggestions](screenshots/S03_Pairing_suggestions.png)

## 4. Tournament files

Each tournament is stored in its own `.arena` file. It contains the tournament name, rating system, players, games, results and recorded changes. The file is the record of the event; it is not simply a player list.

When creating a tournament, you choose its displayed name and its filename separately. The displayed name appears in reports. Select the rating system carefully: it applies to the whole tournament and cannot be changed through the normal interface after creation. The chosen system is remembered as the default for the next new tournament. Use **File → Rename tournament…** to change the displayed name without changing the filename or creating a new tournament.

**File → Open / resume** opens the actual event, including its players, results and any unfinished games. Opening a previous tournament is different from importing its players into a new tournament (see section 13).

After reopening an unfinished event, check the Ready list and Games in progress. Enter any results that were completed while the application was closed. Use one organiser and one active copy of a tournament file; do not attempt to combine independently edited copies.

## 5. Players and availability

### Adding and editing players

Use the add-player button or **Manage players → Add player**. Enter a name and a starting rating. Names are free text; for an informal club event, first names may suffice. If two people have the same name, add an initial or another distinguishing detail. Duplicate names are not accepted, even when they differ only in capitalisation.

**Manage players** provides a list of all participants. Select a player, edit the name, rating or availability, and choose **Save**. The dialogue remains open so you can edit several players in succession. If you change selection or close the dialogue with unsaved edits, the application asks what to do with them. A rating correction does not erase the player's games or points, but it resets the internal performance estimate to the new base rating at the time of the correction.

### Player states

| State | Meaning |
|---|---|
| Ready | Available for a new game. |
| Playing | Already involved in a game; cannot be paired again. |
| Paused | Temporarily unavailable, for example during a coffee break. |
| Stopped | No longer taking part for now. Previous results remain in the tournament. |

Only Ready players appear in pairing suggestions. Paused and Stopped players appear in the separate availability list. To return such a player to play, click the status cell in that list and select **Ready**. You can also change availability through Manage players. Stopped does not delete a player or prevent a later return.

If a player is Playing, use Manage players to set the desired availability **after** the current game. This does not prematurely finish or interrupt the game. The full result dialogue also lets you choose each player's subsequent availability.

![Manage players](screenshots/S04_Manage_players.png)

## 6. Rating systems

Choose either the club scale or Elo when creating a tournament. Do not mix the two within the same tournament.

### Club scale (1–10)

This is a simple local estimate of playing strength: 1 represents the weakest end of the scale, 10 the strongest. Ratings can include one decimal place, such as 5.3. The arrow controls move to the next or previous whole number; direct decimal entry remains possible. The club determines how to assign meaningful values consistently. There is no official conversion table between this scale and Elo.

### Elo rating

Enter a player's known or estimated Elo as a whole number. The application accepts values from 1 to 4000 as input limits, not as a statement about actual world ratings. The Elo system is particularly useful when the players already have comparable ratings or when importing a local FIDE rating list.

### Base rating and internal playing strength

The number in parentheses next to a player's name is the **base rating** entered by the organiser. It does not automatically change after each result.

Internally, Arena Pairing adjusts its estimate of playing strength as games finish, taking into account the opponents' estimated strength and the result. It also considers recent form and, to a limited extent, standings. These internal calculations help select future opponents. They are intentionally not shown as additional ratings or pairing scores.

For example, a player who repeatedly wins against similarly rated opposition may receive more challenging suggestions. A player on a losing streak may receive more approachable suggestions. None of these adjustments creates an official Elo rating or changes any player's tournament points.

## 7. The main window

The default **Combined** layout brings together the following areas:

- **Ready:** players waiting for an opponent, with the longest waiting first. Their names, base ratings, last results and suggested opponents are displayed.
- **Pair option buttons:** start the pairs in a chosen column. The number in parentheses is the number of games in that column.
- **Games in progress:** White, Black, optional board number, start time and result control for ongoing games.
- **Action buttons:** enter results, swap colours, add and manage players, pair manually, view standings, game history and the event log.
- **Paused / stopped:** participants who are not currently available, shown when applicable.

The counters distinguish Ready, Playing, Paused and Stopped players. A Playing count of six means six players, not six games.

### The Last 2 column

The symbols show a player's two most recent completed results, from oldest on the left to newest on the right:

| Symbol | Result |
|---|---|
| `+` | Win |
| `=` | Draw |
| `−` | Loss |

For instance, `− +` means a loss followed by a win. With only one completed game, only one symbol is shown. With no completed games, the cell is empty. Cancelled and unfinished games are not included.

### Making room on the screen

In the Combined layout, drag the horizontal splitter to allocate more space to either the Ready or ongoing-games section. **View → Automatic layout** restores automatic space distribution. The other screen layouts are described in section 16. Scroll where necessary if the available screen space is insufficient.

![Main window during a tournament](screenshots/S05_Pairing_options.png)

## 8. Understanding pairing suggestions

### Four alternative sets of pairings

The columns Option 1 to Option 4 represent alternatives for the current Ready group, not four future rounds. Within each column, a player appears in at most one pair. If Anna is paired with Ben in Option 1, Ben's row shows Anna in the same column: these two cells represent **one game**, not two.

A column aims to pair as many eligible players as possible, then to avoid immediate rematches and favour suitable opponents. A particular pair appears in at most one option column. There may be fewer than four options, and some cells may remain empty. With an odd number of available players, at least one person must wait. A blank cell can also mean that no suitable remaining pairing is available for that column.

Choosing one game or one whole column changes the group of available players. Suggestions are recalculated as the event progresses, including periodically (normally every 30 seconds when the interface is idle). There is no reservation of the remaining option columns for later play.

### What makes an opponent suitable?

The pairing model balances several considerations:

- Comparable internal playing strength, with protection against extreme mismatches.
- Variety of opponents and a preference against immediate rematches.
- Recent results, to offer appropriate encouragement or challenge.
- Waiting time, gradually relaxing some preferences rather than making players wait unnecessarily.

It may show less suitable alternatives when there are few good choices. A tooltip can indicate a recent encounter, a less suitable opponent or the only option. When exactly two players are Ready, a repeat or a less suitable pairing may still be proposed, within the model's absolute strength limit. The organiser can use Manual pairing if a deliberate pairing is needed outside the suggestions.

These are preferences rather than universal tournament rules. No mathematical ranking of the suggestions replaces the organiser's judgement.

### Negative numbers beside an opponent

A notation such as `Elfie (1450) -4, -5` means that the player named at the **left of that row** met Elfie four and five completed personal games ago. It does not describe Elfie's last four or five games, and it does not refer to tournament-wide game numbers or rating losses.

Consider this fictional example, from Bobby's perspective:

| Bobby's personal game | Opponent | Ago |
|---:|---|---:|
| 5 | Monroe | -1 |
| 4 | Jackson | -2 |
| 3 | Mordor | -3 |
| 2 | Elfie | -4 |
| 1 | Elfie | -5 |

The most recent completed game is `-1`, the previous completed game `-2`, and so on. In Bobby's row, Elfie's suggestion therefore shows `-4, -5`. The reciprocal suggestion in Elfie's row may have different numbers, since Elfie may have played a different number of games in the meantime.

Move the pointer over a suggestion to read its tooltip. Right-click a suggestion and choose either player's **Player overview** to inspect their completed games without starting a pairing. In Bobby's overview, the **Ago** column explains the numbers in Bobby's row. See section 11.

![Pairing suggestion and context menu](screenshots/S06_Pairing_suggestion.png)

## 9. Starting games

### One suggested game

Left-click a proposed opponent in an option column. In **Confirm pairing**, check the two names, the number of earlier encounters and the proposed White/Black assignment. You may reverse the colours or select a board number before confirming. Cancelling the dialogue leaves the proposal uncommitted.

After confirmation, the two participants become Playing. They disappear from the Ready list and from all other pairing suggestions. The game appears under Games in progress with its recorded start time.

### A whole option column

Use **Pair option 1**, **Pair option 2**, and so on to commit the whole displayed set of pairs at once. There is no individual confirmation dialogue for each game in that set, so check the column first. The number beside the button counts the actual games. Empty columns are disabled.

The application checks the entire set before committing it. A conflict or stale selection must not result in only part of the column being paired. Review the updated display if a proposal is no longer available.

### Manual pairing

Choose **Manual pairing**, select two different Ready players, review previous meetings and personal-game references, and choose colours and a board in the same dialogue. Select **OK** to commit the game. This lets you intentionally pair players who are not suggested, for example for a particular challenge or an agreed deciding game. A player who is already Playing, Paused or Stopped must first become available before being paired.

![Manual pairing: players, previous meetings, colours and board](screenshots/S18_Manual_pairing.png)

### Colours and board numbers

Arena Pairing proposes colours to balance each participant's completed White and Black games. It also prefers alternating colours when opponents meet again and avoids repeated colours where the higher-priority balance permits. The organiser can override the proposal.

A board number is optional. If supplied, it must not already be occupied by another ongoing game. A completed or cancelled game releases its board number for reuse, but retains the historical number in Game history.

For automatic numbering, enable **View → Settings → Assign board numbers automatically**. New games receive the lowest available positive board numbers. You can override an individual proposed number with another free number. When automatic numbering is enabled, leaving the board unassigned in the confirmation dialogue still causes a number to be assigned. Disable the preference if you want new games without automatic board assignments. Existing games are not renumbered when the preference changes.

![Confirm pairing](screenshots/S07_Confirm_pairing.png)

## 10. Recording results and managing games

### Quick result entry

In **Games in progress**, click the **Plays** cell of the appropriate game. Choose:

| Result | Meaning |
|---|---|
| 1–0 | White wins |
| ½–½ | Draw |
| 0–1 | Black wins |
| Cancel | Cancel the pairing without a result (confirmation required) |

Selecting a score records it immediately. Check the names and colours before choosing. Merely scrolling or dismissing the menu does not record a result.

The players normally become Ready again. A previously requested pause or stop is respected. New suggestions are generated for the available group; no further games are started automatically.

### Result entry with subsequent availability

Select an ongoing game and use **Result**, or double-click its White, Black or Start cell. The full **Enter result** dialogue allows you to choose the score and what each player will do afterwards: Ready, Paused or Stopped. This is convenient when a participant wants a break or is leaving after the game.

### Changing colours or boards

Select the ongoing game and use **Swap colours**. Review the confirmation before accepting. To change its board number, click the Board cell and enter a free number or leave it unassigned. The up/down controls skip occupied boards.

### Cancelling a game

Use Cancel in the Plays menu when a pairing was registered but the game should not count. Confirm the cancellation. No points or completed encounter are recorded; the cancelled entry is retained in the general Game history. This is not the same as a draw.

### Correcting an earlier result

Open **Game history**, select a completed game and choose **Correct result**. Enter the correct score. The application recalculates the affected scores and internal strength history. Existing ongoing games are not re-paired. The event log keeps a record of the correction.

![Result menu](screenshots/S08_Plays_menu.png)

## 11. Player overviews and game history

### Player overview

Use any of these routes:

- Click **Last 2** for a Ready player to open the overview immediately, even when the player has not completed a game.
- Single-click a Ready, Paused or Stopped player's name. If the player has completed games, the overview opens after a short delay; otherwise Manage players opens.
- Right-click a populated pairing option and select either player's overview.

Double-clicking a name in the Ready or Paused / stopped list opens Manage players directly, rather than the overview.

The overview shows the base rating, current status, rank (if ranked), score and number of completed games, wins/draws/losses, and completed personal games in reverse order. The **No.** column is the player's own sequential completed-game number. **Ago** counts backwards from their most recent completed game; it is not the same as No. and is not a global game number. Hover over the Ago column heading for an explanation. Opponent, colour and points are from that player's perspective.

The **Print…** button opens a printable version of the personal overview. The printed report includes personal game numbers but does not include the separate Ago column displayed on screen. **Manage players** in the overview opens the player editor where changes are permitted.

![Player overview and personal game history](screenshots/S09_Player_overview.png)

### Game history

The general **Game history** contains every registered game, including completed, ongoing and cancelled games. Unlike the personal overview, it uses tournament-wide game identifiers. These identifiers need not be consecutive.

The history records White, Black, result or game status, start time, duration and optional board. Duration is shown as hours:minutes:seconds, for example `1:33:34`. Hours may exceed 24. This is elapsed time between the recorded pairing and completion/cancellation (or the current snapshot time if still ongoing), not chess-clock thinking time. Closing the application does not stop that elapsed time. If you record a result several days later, the duration may therefore be very large.

Names and base ratings shown in historical views use the current player details. Corrected scores are shown in the history. Use the event log if you need to inspect recorded changes.

![Game history](screenshots/S10_Game_history.png)

### Event log

The **Log** button opens the chronological event log. It includes timestamps, event types and stored details, useful for tracing player edits, pairings, cancellations and corrections. It is a technical inspection view, not a separate editable results list.

## 12. Standings

Open **Standings** to see participants ordered by their total points. A win is worth 1 point, a draw ½ and a loss 0. No streak multiplier, speed bonus or rating bonus is added to the score.

The **Score / Games** field shows total points followed by the number of completed games. For example, `3.5 / 5` means 3½ points from five games. **W / D / L** gives wins, draws and losses.

Players with equal points share a rank; the next rank skips the tied positions (for example 1, 2, 2, 4). Participants who have not yet completed a game have no rank and appear below the ranked players in the default order, even below ranked players with zero points. Paused and Stopped players retain their scores and ranks.

Click column headers to sort the displayed table for inspection. This does not change the tournament's scoring or rank; the printed standings use the official points order for this event.

Because players can play different numbers of games, total points also reflect participation. Agree in advance how the club will treat this if prizes or a final winner are important. Arena Pairing does not automatically break ties or determine prizes.

![Standings](screenshots/S11_Standings.png)

## 13. Reusing player lists

A player list is useful for regular club evenings. It contains names and base ratings, not game results or internal performance estimates.

### Loading an existing list

Create or open the intended tournament and select **Actions → Load players…**. Choose a CSV file or a previous `.arena` tournament file. A selection dialogue opens. Search by name, tick the players you want to add, fill in missing ratings in the current rating system and choose their initial availability. Players already present are marked and cannot be imported a second time. Existing player data is not overwritten.

**Select all** and **Deselect all** in this import dialogue affect the currently visible eligible rows, so check the selected count when using the name filter. Previously selected hidden rows can still be imported. Confirm with **Add players**. The original source file is not changed.

### Preparing a CSV file

Save plain UTF-8 CSV with a header. Arena Pairing recognises semicolon, comma or tab separators; a name column called `Name` or `Naam` is required. Optional rating columns include `Club` (or `Clubsterkte`) and `Elo` (or `Elo rating`). Each name must be unique. For example:

```csv
Name;Club;Elo
Anna;5.5;1500
Ben;6;1540
Clara;6.5;1600
David;;1640
```

Only the column for the current tournament's rating system is used. Missing ratings must be supplied before importing selected players. A name-only list is also valid as a starting point. Do not assume that a missing club rating will be calculated from an Elo rating, or vice versa.

### Saving a list for next time

Choose **Actions → Save player list…** and choose a CSV filename. The export includes all registered participants, including Paused and Stopped players, and their current base ratings. The exported header is `Naam;Clubsterkte;Elo`; the unused rating system is left blank. This file is suitable for subsequent import or editing in a spreadsheet application. It is not a tournament backup.

![Load players](screenshots/S12_Load_players.png)

## 14. Finding players in a FIDE rating list

For an Elo tournament that is not Closed, **Actions → Find FIDE player…** helps you retrieve a name and rating from a local rating list.

1. Obtain and extract a compatible FIDE fixed-width Standard rating list text file in advance. Arena Pairing does not download the list itself.
2. In Find FIDE player, choose **Choose FIDE list…** and select the extracted text file.
3. Enter a name (or several parts of a name in any order) or an exact FIDE ID. You may also specify a three-letter federation code, such as BEL. Name searches ignore case and accents.
4. Select **Search**. Check the rating-list month and the identity of the desired player. At most 200 matching records are displayed; refine the search when necessary.
5. Select the correct record and choose **Add player**. The normal Add player dialogue opens with the name and rating already filled in. Verify or edit these before confirming.

For practice, download the [fictional FIDE-format demonstration list](examples/FIDE-demo-DEC26.txt) and search for `Demo`. These records are invented and are not official FIDE data.

The search results also show federation, FIDE ID, title, birth year and flag to help distinguish players. Only the name and base Elo are transferred into the tournament. No FIDE ID or birth year is imported as a separate tournament field. There are no automatic rating updates or transmissions to FIDE.

Use a recent list from a reliable source and remember that an unrated player may not appear in the results. The chosen file is remembered during the application session. If the format is not recognised, check that you have extracted a compatible text list rather than selecting the compressed download.

![Fictional FIDE search example](screenshots/S13_Fide_search.png)

## 15. Printing and saving PDFs

Choose **File → Print** to open one of the reports listed below. Options that are not applicable may be disabled. Standings, Game history and Player overview also offer their own Print button.

| Report | Contents | English filename label |
|---|---|---|
| New pairings | Last successfully registered individual pairing or whole option column during this session; current colours and boards; blank result field | Pairings |
| Games in progress | Games currently being played, with board and start time | Games |
| Standings | Points, completed games and W/D/L in points order | Standings |
| Player list | Alphabetical roster with base ratings and current status | List |
| Game history | All registered games and their current results or statuses | History |
| Player overview | One player's completed games and summary | Player |
| Player overviews… | Selected personal reports in one document | Players |

New pairings is not a report of all games or of an entire fixed round. The report excludes cancelled games and uses the actual committed game identifiers. Reopening a tournament does not reconstruct the most recent batch for this report; use Games in progress or Game history instead.

### Preview and output

Review the print preview, use the previous/next page buttons and zoom controls as required. Reports are formatted for a white paper background and do not inherit dark screen themes. The preview represents a snapshot of the event when you opened it, including the report creation time. To obtain updated results, close it and generate a new report.

Choose **Print…** to select a printer, or **Save PDF…** to write a PDF directly. For example, a Games in progress report might receive the suggested filename:

```text
Friday Chess-Games-2026-12-05 1930.pdf
```

The short report label follows your language setting. An individual player report also includes the player's name. You can change the proposed filename and location. Two snapshots created in the same minute may have the same proposed name, so choose a different name if you wish to keep both.

### Printing several player overviews

Choose **File → Print → Player overviews…**. Tick the desired names, using the search field if needed. Players without completed games can also be selected. Check the count, then choose **Print preview**. Each selected player's report begins on a new sheet, in alphabetical order.

In this print-selection dialogue, Select all and Deselect all affect the entire roster, including names hidden by the search filter. This differs from the player import dialogue. Check the count before proceeding.

![Select player overviews for printing](screenshots/S14_Print_player.png)

![Game history print preview](screenshots/S15_Print_gamehistory.png)

## 16. Personal preferences

Choose **View → Settings** to change the interface language, font size, colour scheme and automatic board numbering. Select **Apply** to confirm. These are personal application settings, independent of the tournament file.

The font range is 8–24 points, with 11 points as the default. Use **View** to increase, decrease or reset the font size without opening Settings. The available colour schemes are System default, Sage green, Slate blue, Warm ivory and Dark graphite. A change of appearance does not change the players, games or suggestions.

**View → Screen layout** provides three alternatives:

| Layout | Use |
|---|---|
| Combined | Ready and ongoing games together in one window, with a movable splitter. |
| Tabs | Switch between the Ready and Games in progress panels in a tabbed view. |
| Separate windows | Show the Ready panel and ongoing games in separate windows, useful with additional screen space. |

Preferences are remembered for later sessions. **Defaults** in Settings proposes Dutch, 11 pt, System default and automatic board numbering off. Apply the proposed settings to use them; the screen layout is selected separately in View.

Arena Pairing uses visual rather than audible notifications for its own information, warning and confirmation dialogues. Operating-system messages outside the application may still produce sounds.

![Settings](screenshots/S16_Settings_English.png)

## 17. Saving, backups and recovery

### Automatic saving

Every confirmed tournament change is saved immediately to the `.arena` file. No periodic manual save is needed. The application uses transactional storage, so an incomplete write should not leave a partially registered set of pairings. Changes still waiting for confirmation in a dialogue are not part of the saved state.

### Automatic and manual backups

The application attempts to create or update an automatic backup beside the tournament file after confirmed changes. For `Friday.arena`, this is normally `Friday.arena.backup`. It is a current reserve copy, not a collection of all previous versions.

Use **File → Create backup** to create an additional copy at a location of your choice. Keep occasional independent copies, ideally on another storage device. The automatic copy on the same disk does not protect against disk failure, loss of the computer or accidental deletion of both files.

If the application reports that the tournament was saved but the automatic backup failed, take the warning seriously: the main file and its backup are separate. Check available disk space and write permissions, preserve the current tournament file and create a manual backup at a suitable location.

### Recovering a tournament

If the main file is inaccessible or you need to return to a backup, choose **File → Restore backup**. Select the backup source and choose a **new** destination filename. The restored copy is then opened as the active tournament; the source backup is not overwritten.

Check the restored players, games and results. Any changes made after that backup was created may need to be recorded again. Keep the original file and backup until you have verified the restored event.

After an interruption or restart, first try opening the main tournament normally. If it opens successfully, reconcile the recorded ongoing games with the actual board situation before continuing.

## 18. Finishing a tournament

Choose **Actions → Tournament phase** to control whether automatic pairing suggestions are available and whether the event is open for changes.

| Phase | Meaning |
|---|---|
| Active | Normal operation with automatic suggestions, individual or column pairings and manual pairings. |
| Finishing | Automatic suggestions stop. Existing games can be completed; deliberate manual pairings are still possible. |
| Closed | No further player or game changes. Existing records remain available for viewing, export and printing. |

A practical approach near the end of the evening is to change to Finishing, complete remaining games, correct any mistakes, then select Closed. You cannot close a tournament while games remain in progress. If a closed tournament genuinely needs further play or correction, use Tournament phase to explicitly reopen it before making changes.

Print the final standings and any desired player overviews, create an independent backup and retain the `.arena` file for future reference. Closing the application itself is not equivalent to changing the tournament phase to Closed.

![Tournament phase](screenshots/S17_Tournament_phase.png)

## 19. Practical examples

### A regular club evening

Create a fresh event and load the club roster saved last time. Select the people who are present and check their ratings. Start a suitable column of pairings, and add later arrivals individually. When players finish, record their results and propose new opponents without waiting for a round to end.

### A player wants a break

If the player is Ready, set Paused in Manage players. If already Playing, set their availability after the game to Paused or choose Paused in the full result dialogue. When the player returns, click their status in Paused / stopped and choose Ready. Their previous points and games remain intact.

### Only two players are waiting

The application may suggest a repeat pairing rather than leaving them waiting unnecessarily. Inspect their previous encounters and playing strengths. Decide whether to start that game, wait for a third or fourth player to become available, or choose another manual arrangement when available. Do not interpret an empty option as a software failure.

### An evening spread over several days

Exit the application after recording the games completed so far. Reopen the same tournament file at the next session. Check any games left in progress; their elapsed durations continue to include the interruption. If your club intends separate scores and histories for each meeting, create separate tournament files instead and reuse the player list.

## 20. Frequently asked questions

**Why are some pairing cells empty?**  
There may be an odd number of Ready players, too few suitable opponents or no unused eligible pairs for that column. The program does not invent opponents to fill all four columns.

**Why did the suggestions change while I was looking at them?**  
Availability, results and waiting time can alter the suggested sets. Verify the currently displayed opponents before confirming a pairing. Options are not scheduled rounds.

**Why does the same pairing appear twice in a column?**  
It is shown from the perspective of both players. The column button commits that pair only once.

**Why is my player's rating unchanged after a win?**  
The displayed rating is the organiser's base rating. Internal performance estimates change to improve future suggestions; they are not published as new Elo ratings.

**Why does a player with fewer games have a higher rank?**  
Ranking uses total points, not winning percentage or average rating. The number of completed games is shown separately.

**Can I pair opponents who are far apart in strength?**  
Yes, using Manual pairing, provided both are Ready and the tournament is not Closed. Use this discretion thoughtfully.

**Can a player participate without a FIDE rating?**  
Yes. Choose the club scale or enter a suitable estimated Elo for an Elo tournament. A FIDE ID is not required.

**Can I print an overview for someone who has not played?**  
Yes. Select the player in Player overviews…; the report contains the available summary and no completed games.

**Why is a game duration longer than a day?**  
It measures elapsed wall-clock time since the pairing was registered, including interruptions or delayed result entry. It does not read the chess clocks.

**Do I need internet access at the tournament?**  
No. Prepare any installation prerequisites and optional FIDE text list beforehand. External website links are optional and open outside the application.

## 21. Quick reference

| Task | Control |
|---|---|
| Create tournament | File → New tournament (`Ctrl+N`) |
| Reopen tournament | File → Open / resume (`Ctrl+O`) |
| Exit | File → Quit (`Ctrl+Q`) |
| Start one proposed pairing | Left-click an opponent in Option 1–4 |
| Start a set of pairings | Pair option 1–4 |
| Inspect either player's history | Right-click a pairing option |
| Open a Ready player's overview immediately | Click Last 2 |
| Edit a Ready or away player | Double-click their name |
| Change away-player availability | Click their status |
| Enter a quick score or cancel | Click Plays |
| Enter score and subsequent availability | Select ongoing game → Result, or double-click White, Black or Start |
| Change board number | Click Board |
| Correct a recorded score | Game history → Correct result |
| Create PDF | File → Print → report → Save PDF… |
| Increase / decrease font size | `Ctrl++` or `Ctrl+=` / `Ctrl+-` |
| Reset font size | `Ctrl+0` |
| End new suggestions | Actions → Tournament phase → Finishing |

Arena Pairing is licensed under the GNU General Public License, version 3. The project website, source code and issue tracker are available through the [Arena Pairing repository](https://github.com/gijsbers/arena-pairing). The About dialogue identifies the installed application version and provides project links.
