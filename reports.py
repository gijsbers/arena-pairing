"""Read-only printable snapshots. No Qt, virtual ratings or database writes."""
from dataclasses import dataclass
from datetime import datetime
import re, unicodedata
from i18n import tr
from presentation import STATUS, RESULT, label, number, standings_rows, player_overview, duration, rank_text

REPORTS = (
    ('new', 'Nieuwe paringen'), ('live', 'Lopende partijen'),
    ('standings', 'Klassement'), ('players', 'Deelnemerslijst'),
    ('history', 'Partijhistoriek'), ('player', 'Spelersoverzicht'),
)

FILENAME_LABELS = dict(zip(('new','live','standings','players','history','player'),
                           ('Paringen','Partijen','Klassement','Lijst','Historiek','Speler')))

@dataclass(frozen=True)
class Report:
    tournament: str
    title: str
    timestamp: str
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    widths: tuple[int, ...]
    summary: tuple[str, ...] = ()
    page_label: str = 'Pagina {page} van {total}'
    empty_label: str = 'Geen gegevens.'
    player_name: str = ''
    filename_label: str = ''
    flex_columns: tuple[int, ...] = ()
    centred_columns: tuple[int, ...] = ()
    centre_headers: bool = False


def new_games(state, ids):
    """Use actual committed IDs; never infer a batch from timestamps."""
    return tuple(state.games[i] for i in ids if i in state.games and state.games[i].status != 'Cancelled')


def build_report(state, kind, now, *, latest=(), player=None):
    title=tr(dict(REPORTS)[kind]); summary=()
    if kind=='new':
        headers=('Bord','Wit','Zwart','Uitslag'); widths=(11,36,36,17)
        rows=[(g.board or '',label(state.member(g.white)),label(state.member(g.black)),'') for g in new_games(state,latest)]
    elif kind=='live':
        headers=('Bord','Wit','Zwart','Start'); widths=(11,36,36,17)
        games=sorted((g for g in state.games.values() if g.status=='Playing'),key=lambda g:(g.board is None,g.board or 0,g.id))
        rows=[(g.board or '',label(state.member(g.white)),label(state.member(g.black)),datetime.fromtimestamp(g.start).strftime('%H:%M')) for g in games]
    elif kind=='standings':
        headers=('Plaats','Naam','Punten','Partijen','W / R / V'); widths=(10,43,13,14,20)
        rows=[]
        for r in state.standings():
            rows.append((rank_text(r['rank']),label(state.member(r['id'])),number(r['points']),r['games'],f"{r['wins']} / {r['draws']} / {r['losses']}"))
    elif kind=='players':
        headers=('Naam','Status'); widths=(70,30)
        rows=[(label(p),tr(STATUS[p.status])) for p in sorted(state.players.values(),key=lambda p:(p.name.casefold(),p.id))]
    elif kind=='history':
        headers=('Nr','Wit','Zwart','Uitslag','Start','Duur','Bord'); widths=(5,22,22,15,8,15,13)
        rows=[(g.id,label(state.member(g.white)),label(state.member(g.black)),RESULT[g.result] if g.status=='Finished' else tr('Geannuleerd' if g.status=='Cancelled' else 'Lopend'),datetime.fromtimestamp(g.start).strftime('%H:%M'),duration((g.end if g.end is not None else now)-g.start),g.board or '') for g in state.games.values()]
    elif kind=='player':
        o=player_overview(state,player)
        headers=('Nr','Tegenstander','Kleur','Punten'); widths=(10,58,18,14)
        summary=(label(state.member(player)), f"{tr('Status')}: {o.status} · {tr('Plaats')}: {rank_text(o.rank)}",f"{tr('Gespeeld')}: {o.score} · {tr('W / R / V')}: {o.results}")
        rows=o.games
    else: raise ValueError(kind)
    return Report(state.name,title,datetime.fromtimestamp(now).strftime('%d-%m-%Y %H:%M'),tuple(tr(h) for h in headers),tuple(tuple(str(x) for x in row) for row in rows),widths,summary,tr('Pagina {page} van {total}'),tr('Geen gegevens.'),state.member(player).name if kind=='player' else '',tr(FILENAME_LABELS[kind]),(1,2) if kind=='history' else (),
                  centred_columns=(0,3,4,5,6) if kind=='history' else (), centre_headers=kind=='history')


@dataclass(frozen=True)
class ReportBatch:
    title: str
    reports: tuple[Report, ...]
    page_label: str
    filename_label: str = ''


def build_player_reports(state, players, now):
    """Immutable alphabetic selection; each report starts on a new sheet."""
    ids=sorted(set(players),key=lambda ident:(state.member(ident).name.casefold(),ident))
    if not ids:raise ValueError(tr('Geen gegevens.'))
    return ReportBatch(tr('Spelersoverzichten afdrukken'),tuple(build_report(state,'player',now,player=ident) for ident in ids),tr('Pagina {page} van {total}'),tr('Spelers'))


def pdf_filename(report):
    """Use the immutable snapshot's short label and time, safe on Windows and Unix."""
    first=report.reports[0] if isinstance(report,ReportBatch) else report
    def component(value, limit):
        value=unicodedata.normalize('NFC',str(value))
        value=re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', '-', value)
        value=re.sub(r'\s+', ' ', value).strip(' .-')
        return value.encode('utf-8')[:limit].decode('utf-8','ignore').rstrip(' .-')
    tournament=component(first.tournament,72) or 'Arena Pairing'
    title=component(report.filename_label or report.title,48)
    name=component(first.player_name,40) if not isinstance(report,ReportBatch) or len(report.reports)==1 else ''
    stamp=datetime.strptime(first.timestamp,'%d-%m-%Y %H:%M').strftime('%Y-%m-%d %H%M')
    parts=[tournament,title,name,stamp]
    filename='-'.join(p for p in parts if p)+'.pdf'
    # Windows treats device names before the first dot as reserved.
    if re.match(r'^(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)',filename,re.I):
        filename='_'+filename
    return filename
