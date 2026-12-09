"""Pure presentation layer: no Qt dependency, no internal ratings in view objects."""
from dataclasses import dataclass
from datetime import datetime
from math import floor, ceil
from tournament import State
from plans import plan_columns
from i18n import tr, language

STATUS = {'Ready':'Ready', 'Playing':'Playing', 'Paused':'Pauze', 'Stopped':'Gestopt'}
PHASE = {'Active':'Actief', 'Finishing':'Afronden', 'Closed':'Afgesloten'}
RESULT = {2:'1–0', 1:'½–½', 0:'0–1'}
RESULT_KEY = {2:'1-0', 1:'1/2-1/2', 0:'0-1'}

def step_club_strength(value, steps):
    """Step to the next/previous whole number, keeping direct decimal input valid."""
    if not steps:
        return value
    target = (floor(value) if steps > 0 else ceil(value)) + steps
    return min(10, max(1, target))


def number(n):
    value=f'{n:.1f}'.removesuffix('.0')
    return value.replace('.', ',') if language()!='en' else value

@dataclass(frozen=True)
class NameCell:
    name: str
    strength: str
    history: str = ''
    note: str = ''

    def __str__(self):
        return f'{self.name} ({self.strength})' + (f' · {self.history}' if self.history else '')

def player_label(name, base):
    return f'{name} ({number(base)})'

def name_cell(p, history='', note=''):
    return NameCell(p.name, number(p.base), history, note)

def aligned_name(cell, widths):
    """Plain native cell text, using a fixed-width font in the UI."""
    nw,sw,_=widths
    name=cell.name.ljust(nw)
    strength=f'({cell.strength})'.ljust(sw)
    return f'{name}  {strength}  {cell.history}'.rstrip()

def column_widths(minimums, available, stretch):
    """Never shrink below content width; distribute any spare pixels."""
    widths=list(minimums)
    if stretch:
        share,rest=divmod(max(0,available-sum(widths)),len(stretch))
        for i,col in enumerate(stretch):widths[col]+=share+(i<rest)
    return widths

def panel_sizes(available, top_min, bottom_min, top_want, bottom_want):
    """Use actual row heights, giving spare room to the busier lower panel.
    When both panels need scrolling, share the available height proportionally.
    """
    available=max(available,top_min+bottom_min)
    extra=available-top_min-bottom_min
    a=max(0,top_want-top_min); b=max(0,bottom_want-bottom_min)
    if a+b<=extra:
        top=top_min+a
    else:
        top=top_min+round(extra*a/(a+b))
    return [top,available-top]

def empty_panel_sizes(available, top_min, bottom_min, top_want, bottom_want, *, top_empty, bottom_empty):
    """Combined view with an empty list: balance surplus, prioritize actual content.

    Keep room for the empty panel's header/controls. When both demands fit,
    move toward a half-and-half split without hiding any required rows.
    An away list counts as content in the lower panel.
    """
    available=max(available,top_min+bottom_min)
    top_want=max(top_min,top_want); bottom_want=max(bottom_min,bottom_want)
    if top_want+bottom_want<=available:
        top=max(top_want,min(available-bottom_want,available//2))
    elif bottom_empty and not top_empty:
        top=max(top_min,available-bottom_want)
    elif top_empty and not bottom_empty:
        top=min(top_want,available-bottom_min)
    else:
        return panel_sizes(available,top_min,bottom_min,top_want,bottom_want)
    return [top,available-top]


def combined_panel_sizes(available, top_min, bottom_min, top_want, bottom_want,
                         bottom_controls, *, has_ready, has_live, has_away=False):
    """Reserve the same usable control height with or without live games.

    If the window is too small to fit all controls, respect the actual
    widget minima and allow the scroll area to do its job.
    """
    available=max(available,top_min+bottom_min)
    bottom_min=max(bottom_min,min(bottom_controls,available-top_min))
    bottom_want=max(bottom_want,bottom_min)
    if not has_ready or not has_live:
        return empty_panel_sizes(available,top_min,bottom_min,top_want,bottom_want,
                                 top_empty=not has_ready,
                                 bottom_empty=not has_live and not has_away)
    return panel_sizes(available,top_min,bottom_min,top_want,bottom_want)


def action_columns(available_height, one_column_height):
    """Use one vertical action column when all ten buttons fit."""
    return 1 if available_height>=one_column_height else 2

def fit_live_widths(minimums, available):
    """Keep Bord/Start/Resultaat intact. Name cells may elide on narrow screens."""
    widths=list(minimums)
    spare=available-sum(widths)
    if spare>=0:return column_widths(widths,available,(0,1))
    # Only the name columns may give up width; their full text is in tooltips.
    for _ in range(-spare):
        c=max((0,1),key=lambda j:widths[j])
        if widths[c]<=75:break
        widths[c]-=1
    return widths

def fit_away_widths(minimums, available, name_minimum=75):
    """Keep the status control intact; use all other space for the name."""
    return [max(name_minimum, available-minimums[1]), minimums[1]]

def round_history(p, opponent):
    # -1 is the last completed personal game; newest meeting first.
    return ', '.join(f'-{i}' for i, g in enumerate(reversed(p.games), 1) if g[1] == opponent)

def label(p):
    return player_label(p.name,p.base)

def rank_text(rank):
    return '' if rank is None else str(rank)

def standings_rows(s):
    return [(r['id'],r['rank'] if r['rank'] is not None else '',NameCell(r['name'],number(r['base'])),f"{number(r['points'])} / {r['games']}",f"{r['wins']} / {r['draws']} / {r['losses']}") for r in s.standings()]

def sort_standings_rows(rows, column, descending=False):
    """Sort complete display rows in Python, without Qt item comparisons.

    Numeric columns contain a rank or slash-separated numbers; names sort
    independently of their aligned display padding and baseline strength.
    Equal keys retain the original standings order.
    """
    def key(row):
        value=row[column][0]
        if column==1:
            return (0, (value.name if isinstance(value, NameCell) else str(value)).casefold())
        try:
            return (0, tuple(float(part.strip().replace(',', '.')) for part in str(value).split('/')))
        except ValueError:
            return (1, str(value).casefold())
    if column==0:
        ranked=[row for row in rows if row[0][0] not in (None, '')]
        unranked=[row for row in rows if row[0][0] in (None, '')]
        return sorted(ranked,key=key,reverse=descending)+unranked
    return sorted(rows, key=key, reverse=descending)


@dataclass(frozen=True)
class PlayerOverview:
    name: str
    base: str
    status: str
    rank: int | None
    score: str
    results: str
    games: tuple


def player_overview(s, ident):
    """Public information only, newest completed personal game first."""
    p=s.member(ident)
    r=next(r for r in s.standings() if r['id']==ident)
    games=tuple((n, name_cell(s.member(opponent)), tr('Wit' if colour=='W' else 'Zwart'),
                 number(points/2))
                for n, (_,opponent,colour,points) in reversed(list(enumerate(p.games,1))))
    return PlayerOverview(p.name,number(p.base),tr(STATUS[p.status]),r['rank'],
                          f"{number(r['points'])} / {r['games']}",
                          f"{r['wins']} / {r['draws']} / {r['losses']}",games)


def duration(seconds):
    seconds=max(0,int(seconds)); h,rest=divmod(seconds,3600); m,s=divmod(rest,60)
    return f'{h}:{m:02d}:{s:02d}'

def recent(p):
    return ' '.join({0:'−',1:'=',2:'+'}[g[3]] for g in p.games[-2:])

@dataclass(frozen=True)
class Option:
    id: int
    text: str
    column: int = 0
    cell: NameCell | None = None

@dataclass(frozen=True)
class ReadyRow:
    id: int
    name: str
    base: str
    recent: str
    options: tuple[Option,...]

@dataclass(frozen=True)
class LiveRow:
    id: int
    white: str
    black: str
    board: str
    start: str
    white_cell: NameCell
    black_cell: NameCell

@dataclass(frozen=True)
class View:
    name: str
    phase: str
    ready: tuple[ReadyRow,...]
    live: tuple[LiveRow,...]
    away: tuple[tuple[int,NameCell,str],...]
    counts: tuple[int,...]
    columns: tuple[tuple[tuple[int,int],...],...]

def live_rows(s:State):
    return tuple(LiveRow(g.id,label(s.member(g.white)),label(s.member(g.black)),str(g.board or ''),datetime.fromtimestamp(g.start).strftime('%H:%M'),name_cell(s.member(g.white)),name_cell(s.member(g.black))) for g in s.games.values() if g.status=='Playing')

def build_view(s:State, now:float)->View:
    suggestions=s.suggestions(now,limit=None)
    last_opponents={p.id:p.games[-1][1] for p in s.players.values() if p.games}
    columns=plan_columns(suggestions,last_opponents=last_opponents)
    by_player={p:{q.id:q for q in cs} for p,cs in suggestions.items()}
    slots={p:[] for p in suggestions}
    for col,pairs in enumerate(columns):
        for a,b in pairs:
            slots[a].append((col,by_player[a][b])); slots[b].append((col,by_player[b][a]))
    ready=[]
    for p in sorted((p for p in s.players.values() if p.status=='Ready'),key=lambda p:(p.ready_since,p.id)):
        opts=[]
        for col,q in slots.get(p.id,[]):
            h=round_history(p,q.id)
            note='; '.join(x for x in (tr('Voltooide partijen terug vanaf de speler links in deze rij (−1 = laatste; annuleringen tellen niet mee): ')+h if h else '', tr('Recent ontmoet') if q.recent else '', tr('Enige optie' if len(suggestions)==2 else 'Minder passend') if q.fallback else '') if x)
            cell=name_cell(s.member(q.id),h,note)
            opts.append(Option(q.id,str(cell),col,cell))
        opts=tuple(opts)
        ready.append(ReadyRow(p.id,p.name,number(p.base),recent(p),opts))
    live=live_rows(s)
    away=tuple((p.id,name_cell(p),tr(STATUS[p.status])) for p in s.players.values() if p.status in ('Paused','Stopped'))
    counts=tuple(sum(p.status==st for p in s.players.values()) for st in STATUS)
    return View(s.name,tr(PHASE[s.phase]),tuple(ready),live,away,counts,columns)


MAX_BOARD = 999999

def step_board(value, steps, occupied, maximum=MAX_BOARD):
    """Zero means no assigned board. Walk only over free positive numbers."""
    direction=1 if steps>0 else -1
    for _ in range(abs(steps)):
        candidate=value+direction
        while 0<candidate<=maximum and candidate in occupied:
            candidate+=direction
        if not 0<=candidate<=maximum:break
        value=candidate
    return value
