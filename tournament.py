"""Durable Arena tournament service, Python 3.10+, standard library only.
One SQLite file per tournament. Events are the source of truth; derived state is replayed.
"""
from __future__ import annotations
import json, math, os, sqlite3, tempfile, time
from dataclasses import dataclass, field
from contextlib import closing
from pathlib import Path
from typing import Callable
from pairing import Player, Encounter, suggest, update_strengths, rating_bounds, RATING_SYSTEMS, clamp

STATES = ('Ready', 'Paused', 'Stopped')
RESULTS = {'1-0': 2, '1/2-1/2': 1, '0-1': 0}
SCHEMA = 1  # legacy club files remain readable by older versions
ELO_SCHEMA = 2

class ArenaError(ValueError):
    pass

@dataclass
class Member:
    id: int
    name: str
    base: float
    performance: float
    status: str
    ready_since: float | None
    games: list[tuple[int, int, str, int]] = field(default_factory=list) # game, opponent, colour, half points
    after_game: str = 'Ready'

@dataclass
class Game:
    id: int
    white: int
    black: int
    start: float
    prior: dict[int, float]
    initial_strengths: dict[int, float]
    board: int | None = None
    status: str = 'Playing'
    result: int | None = None
    end: float | None = None

@dataclass
class State:
    name: str = ''
    phase: str = 'Active'
    players: dict[int, Member] = field(default_factory=dict)
    games: dict[int, Game] = field(default_factory=dict)
    rating_system: str = 'club'

    def member(self, ident):
        if ident not in self.players: raise ArenaError('Onbekende speler')
        return self.players[ident]

    def game(self, ident):
        if ident not in self.games: raise ArenaError('Onbekende partij')
        return self.games[ident]

    def occupied_boards(self, except_game=None):
        return {g.board for g in self.games.values()
                if g.status=='Playing' and g.id!=except_game and g.board is not None}

    def require_free_board(self, board, except_game=None):
        if board is not None and board in self.occupied_boards(except_game):
            raise ArenaError(f'Bord {board} is al in gebruik')

    def ready_pair(self, a, b):
        if a == b: raise ArenaError('Een speler kan niet tegen zichzelf spelen')
        if any(self.member(i).status != 'Ready' for i in (a,b)):
            raise ArenaError('Beide spelers moeten Ready zijn')

    def colours(self, a, b):
        self.ready_pair(a,b)
        pa,pb=self.member(a),self.member(b)
        def balance(p): return sum(1 if g[2]=='W' else -1 for g in p.games)
        last = next((g[2] for g in reversed(pa.games) if g[1]==b),None)
        def cost(white,black):
            x,y=self.member(white),self.member(black)
            repeat = int(last is not None and (last=='W')==(white==a))
            streak = int(bool(x.games) and x.games[-1][2]=='W')+int(bool(y.games) and y.games[-1][2]=='B')
            return (abs(balance(x)+1)+abs(balance(y)-1),repeat,streak,white)
        return min(((a,b),(b,a)),key=lambda p:cost(*p))

    def suggestions(self, now, *, limit=4):
        if self.phase != 'Active': return {}
        ps=[Player(p.id,p.name,p.base,p.performance,max(0,int(now-p.ready_since)) if p.ready_since is not None else 0,p.status,tuple(g[3]/2 for g in p.games),self.rating_system) for p in self.players.values()]
        encounters={}
        for p in self.players.values():
            for i,g in enumerate(p.games):
                opp=g[1]
                if p.id>=opp: continue
                q=self.member(opp)
                idx=next(j for j,k in enumerate(q.games) if k[0]==g[0])
                key=(p.id,opp)
                encounters[key]=Encounter(encounters.get(key,Encounter()).count+1,len(p.games)-i-1,len(q.games)-idx-1)
        return suggest(ps,encounters,limit=limit)

    def standings(self):
        rows=[{'id':p.id,'name':p.name,'base':p.base,'games':len(p.games),'points':sum(g[3] for g in p.games)/2,'wins':sum(g[3]==2 for g in p.games),'draws':sum(g[3]==1 for g in p.games),'losses':sum(g[3]==0 for g in p.games)} for p in self.players.values()]
        # Only completed games qualify a player for a rank. Unranked players
        # remain visible, after every ranked player (including zero scorers).
        rows.sort(key=lambda r:(not r['games'],-r['points'],r['id']))
        for i,r in enumerate(rows):
            r['rank']=(i+1 if i==0 or rows[i-1]['points']!=r['points'] else rows[i-1]['rank']) if r['games'] else None
        return rows


def _status(p, status, now):
    p.status=status; p.ready_since=now if status=='Ready' else None; p.after_game='Ready'


def replay(events):
    """Correction overrides apply at the original completion, never change lifecycle.
    Playing strength snapshots are recomputed from corrected history in event order.
    """
    overrides={d['game']:d['new'] for _,_,kind,d in events if kind=='correct'}
    s=State()
    for seq,t,kind,d in events:
        if kind=='create':
            s.name=d['name']; s.rating_system=d.get('rating_system','club')
            if s.rating_system not in RATING_SYSTEMS: raise ArenaError('Ongeldig speelsterktesysteem')
        elif kind=='rename': s.name=_name(d['new'])
        elif kind=='add': s.players[seq]=Member(seq,d['name'],d['base'],d['base'],'Ready',t)
        elif kind=='edit':
            p=s.member(d['id']); p.name=d['name']
            if d['reset']: p.base=d['base']; p.performance=d['base']
        elif kind=='status': _status(s.member(d['id']),d['status'],t)
        elif kind=='after_game': s.member(d['id']).after_game=d['status']
        elif kind=='pair':
            a,b=d['white'],d['black']; s.ready_pair(a,b)
            x,y=s.member(a),s.member(b)
            s.games[seq]=Game(seq,a,b,t,{a:x.ready_since,b:y.ready_since},{a:x.performance,b:y.performance},d['board'])
            _status(x,'Playing',t); _status(y,'Playing',t)
        elif kind=='swap':
            g=s.game(d['game']); g.white,g.black=g.black,g.white
        elif kind=='board': s.game(d['game']).board=d['board']
        elif kind=='cancel':
            g=s.game(d['game']); g.status='Cancelled'; g.end=t
            for i in (g.white,g.black):
                p=s.member(i); _status(p,p.after_game,g.prior[i])
        elif kind=='finish':
            g=s.game(d['game']); g.status='Finished'; g.end=t; g.result=overrides.get(g.id,d['result'])
            a,b=g.white,g.black; x,y=s.member(a),s.member(b)
            nx,ny=update_strengths(g.initial_strengths[a],g.initial_strengths[b],g.result/2,rating_system=s.rating_system)
            # Apply game delta to current performance, preserving a manual edit during play.
            bounds=rating_bounds(s.rating_system)
            x.performance=clamp(x.performance+nx-g.initial_strengths[a],*bounds); y.performance=clamp(y.performance+ny-g.initial_strengths[b],*bounds)
            x.games.append((g.id,b,'W',g.result)); y.games.append((g.id,a,'B',2-g.result))
            _status(x,d['white_status'],t); _status(y,d['black_status'],t)
        elif kind=='phase': s.phase=d['new']
        elif kind=='correct': pass
        else: raise ArenaError(f'Onbekend gebeurtenistype: {kind}')
    return s


def _name(value):
    if not isinstance(value,str) or not value.strip(): raise ArenaError('Naam is verplicht')
    return value.strip()


def _strength(value,system='club'):
    try: x=float(str(value).replace(',','.'))
    except (ValueError,TypeError): raise ArenaError('Ongeldige speelsterkte') from None
    if system=='elo':
        lower,upper=rating_bounds(system)
        if not math.isfinite(x) or not lower<=x<=upper or not x.is_integer(): raise ArenaError('Elo-rating 1–4000, geheel getal')
        return int(x)
    if not math.isfinite(x) or not 1<=x<=10 or abs(x*10-round(x*10))>1e-8: raise ArenaError('Speelsterkte 1–10, maximaal één decimaal')
    return round(x,1)


def next_free_board(occupied):
    """Smallest positive integer not assigned to a live game."""
    board=1
    while board in occupied: board+=1
    return board


def _board(value):
    if value is not None and (type(value) is not int or value<1): raise ArenaError('Ongeldig bordnummer')
    return value


def _result(value):
    if value not in RESULTS: raise ArenaError('Ongeldige uitslag')
    return RESULTS[value]

class Tournament:
    def __init__(self,path, *, clock: Callable[[],float]=time.time, backup_path=None, auto_backup=True, read_only=False):
        self.path=Path(path).resolve(); self.clock=clock
        self.backup_path=Path(backup_path).resolve() if backup_path else self.path.with_name(self.path.name+'.backup')
        if self.backup_path==self.path: raise ArenaError('Back-up mag niet het actieve bestand zijn')
        self.auto_backup=auto_backup and not read_only; self.backup_warning=None
        if not self.path.is_file(): raise ArenaError('Toernooibestand bestaat niet')
        self.conn=sqlite3.connect(self.path.as_uri()+"?mode=ro" if read_only else self.path, uri=read_only, isolation_level=None,timeout=10)
        try:
            self.conn.execute('PRAGMA foreign_keys=ON'); self.conn.execute('PRAGMA synchronous=FULL')
            schema=self.conn.execute('PRAGMA user_version').fetchone()[0]
            if schema not in (SCHEMA,ELO_SCHEMA): raise ArenaError('Onbekend bestandsformaat')
            if self.conn.execute('PRAGMA quick_check').fetchall()!=[('ok',)]: raise ArenaError('Databank beschadigd')
            if not self._events() or self._events()[0][2]!='create': raise ArenaError('Ongeldig toernooibestand')
            state=self.state()
            if schema!=(ELO_SCHEMA if state.rating_system=='elo' else SCHEMA): raise ArenaError('Ongeldig toernooibestand')
        except BaseException:
            self.conn.close(); raise

    @classmethod
    def create(cls,path,name,*,rating_system='club',**kwargs):
        if rating_system not in RATING_SYSTEMS: raise ArenaError('Ongeldig speelsterktesysteem')
        schema=ELO_SCHEMA if rating_system=='elo' else SCHEMA
        data={'name':name,'rating_system':rating_system} if rating_system=='elo' else {'name':name}
        name=_name(name); data['name']=name; path=Path(path).resolve()
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        try:
            with closing(sqlite3.connect(path)) as c, c:
                c.execute('PRAGMA journal_mode=DELETE'); c.execute('PRAGMA synchronous=FULL')
                c.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY, ts REAL NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL)')
                c.execute(f'PRAGMA user_version={schema}')
                c.execute('INSERT INTO events(ts,kind,payload) VALUES(?,?,?)',(kwargs.get('clock',time.time)(),'create',json.dumps(data,ensure_ascii=False)))
            obj=cls(path,**kwargs)
        except BaseException:
            path.unlink(missing_ok=True); raise
        obj._auto_backup(); return obj

    def close(self): self.conn.close()
    def __enter__(self): return self
    def __exit__(self,*args): self.close()
    def _events(self): return [(i,t,k,json.loads(d)) for i,t,k,d in self.conn.execute('SELECT seq,ts,kind,payload FROM events ORDER BY seq')]
    def events(self): return self._events()
    def state(self): return replay(self._events())
    def suggestions(self): return self.state().suggestions(self.clock())

    def _write(self,kind,prepare):
        self.conn.execute('BEGIN IMMEDIATE')
        try:
            s=self.state(); t=self.clock(); data=prepare(s)
            cur=self.conn.execute('INSERT INTO events(ts,kind,payload) VALUES(?,?,?)',(t,kind,json.dumps(data,ensure_ascii=False,allow_nan=False)))
            ident=cur.lastrowid
            self.state() # verify projection before commit
            self.conn.execute('COMMIT')
        except BaseException:
            if self.conn.in_transaction: self.conn.execute('ROLLBACK')
            raise
        self._auto_backup(); return ident

    @staticmethod
    def _open(s):
        if s.phase=='Closed': raise ArenaError('Toernooi is afgesloten')

    @staticmethod
    def _unique(s,name,except_id=None):
        if any(p.id!=except_id and p.name.casefold()==name.casefold() for p in s.players.values()): raise ArenaError('Naam bestaat al; voeg bijvoorbeeld een initiaal toe')

    def add(self,name,base):
        name=_name(name)
        def prep(s): self._open(s); self._unique(s,name); return {'name':name,'base':_strength(base,s.rating_system)}
        return self._write('add',prep)

    def add_many(self, players):
        """Import (name, base[, status]) atomically using existing add/status events."""
        players=tuple(players)
        if not players:return ()
        self.conn.execute('BEGIN IMMEDIATE')
        try:
            s=self.state(); self._open(s); t=self.clock()
            names={p.name.casefold() for p in s.players.values()}; data=[]
            for row in players:
                if len(row)==2:name,base=row; status='Ready'
                elif len(row)==3:name,base,status=row
                else:raise ArenaError('Ongeldige status')
                if status not in STATES:raise ArenaError('Ongeldige status')
                name=_name(name)
                if name.casefold() in names:raise ArenaError('Naam bestaat al; voeg bijvoorbeeld een initiaal toe')
                names.add(name.casefold()); data.append(({'name':name,'base':_strength(base,s.rating_system)},status))
            ids=[]
            for payload,status in data:
                cur=self.conn.execute('INSERT INTO events(ts,kind,payload) VALUES(?,?,?)',(t,'add',json.dumps(payload,ensure_ascii=False,allow_nan=False)))
                ident=cur.lastrowid; ids.append(ident)
                if status!='Ready':
                    self.conn.execute('INSERT INTO events(ts,kind,payload) VALUES(?,?,?)',(t,'status',json.dumps({'id':ident,'status':status,'old':'Ready'})))
            self.state(); self.conn.execute('COMMIT')
        except BaseException:
            if self.conn.in_transaction:self.conn.execute('ROLLBACK')
            raise
        self._auto_backup(); return tuple(ids)

    def edit(self,ident,*,name=None,base=None):
        def prep(s):
            self._open(s); p=s.member(ident); n=p.name if name is None else _name(name); b=p.base if base is None else _strength(base,s.rating_system); self._unique(s,n,ident)
            return {'id':ident,'name':n,'base':b,'reset':b!=p.base,'old_name':p.name,'old_base':p.base}
        return self._write('edit',prep)

    def update_player(self,ident,*,name,base,status):
        """Save all player fields atomically using the existing event types.

        For a playing member, status means availability after the game.
        An unchanged form creates no event or backup.
        """
        n=_name(name)
        if status not in STATES: raise ArenaError('Ongeldige status')
        self.conn.execute('BEGIN IMMEDIATE')
        try:
            s=self.state(); self._open(s); p=s.member(ident); self._unique(s,n,ident)
            b=_strength(base,s.rating_system)
            events=[]
            if (n,b)!=(p.name,p.base):
                events.append(('edit',{'id':ident,'name':n,'base':b,'reset':b!=p.base,'old_name':p.name,'old_base':p.base}))
            old=p.after_game if p.status=='Playing' else p.status
            if status!=old:
                events.append(('after_game' if p.status=='Playing' else 'status',{'id':ident,'status':status,'old':old}))
            now=self.clock()
            for kind,data in events:
                self.conn.execute('INSERT INTO events(ts,kind,payload) VALUES(?,?,?)',(now,kind,json.dumps(data,ensure_ascii=False,allow_nan=False)))
            self.state()
            self.conn.execute('COMMIT')
        except BaseException:
            if self.conn.in_transaction:self.conn.execute('ROLLBACK')
            raise
        if events:self._auto_backup()
        return bool(events)

    def set_status(self,ident,status):
        if status not in STATES: raise ArenaError('Ongeldige status')
        def prep(s):
            self._open(s); p=s.member(ident)
            if p.status=='Playing': raise ArenaError('Registreer eerst uitslag of annuleer partij')
            if p.status==status: raise ArenaError('Status is al ingesteld')
            return {'id':ident,'status':status,'old':p.status}
        return self._write('status',prep)

    def after_game(self,ident,status):
        if status not in STATES: raise ArenaError('Ongeldige status na partij')
        def prep(s):
            self._open(s); p=s.member(ident)
            if p.status!='Playing': raise ArenaError('Speler heeft geen lopende partij')
            return {'id':ident,'status':status,'old':p.after_game}
        return self._write('after_game',prep)

    def pair(self,a,b,*,manual=False,white=None,board=None,auto_board=False):
        board=_board(board)
        def prep(s):
            self._open(s); s.ready_pair(a,b)
            assigned=next_free_board(s.occupied_boards()) if auto_board and board is None else board
            s.require_free_board(assigned)
            if not manual and b not in [c.id for c in s.suggestions(self.clock(),limit=None).get(a,[])]: raise ArenaError('Voorstel niet meer beschikbaar; kies eventueel handmatig')
            if white is not None and white not in (a,b): raise ArenaError('Ongeldige witspeler')
            w,k=s.colours(a,b) if white is None else (white,b if white==a else a)
            return {'white':w,'black':k,'board':assigned,'manual':bool(manual)}
        return self._write('pair',prep)

    def pair_column(self, pairs, *, auto_board=False):
        """Commit the exact displayed, disjoint pairs as one transaction.
        Existing pair events and file format stay unchanged.
        """
        pairs = tuple(tuple(p) for p in pairs)
        if not pairs or any(len(p)!=2 for p in pairs):
            raise ArenaError('Geen geldige paringen in deze kolom')
        ids = [i for pair in pairs for i in pair]
        if len(set(ids)) != len(ids):
            raise ArenaError('Een speler komt meermaals voor in de kolom')
        self.conn.execute('BEGIN IMMEDIATE')
        try:
            s=self.state(); t=self.clock(); self._open(s)
            if s.phase!='Active': raise ArenaError('Geen automatische paringen in deze fase')
            eligible=s.suggestions(t,limit=None)
            data=[]; occupied=s.occupied_boards()
            for a,b in pairs:
                s.ready_pair(a,b)
                if b not in [c.id for c in eligible.get(a,[])]:
                    raise ArenaError('Kolom is gewijzigd; kies opnieuw')
                w,k=s.colours(a,b)
                board=next_free_board(occupied) if auto_board else None
                if board is not None:occupied.add(board)
                data.append({'white':w,'black':k,'board':board,'manual':False,'column':True})
            result=[]
            for payload in data:
                cur=self.conn.execute('INSERT INTO events(ts,kind,payload) VALUES(?,?,?)',(t,'pair',json.dumps(payload,ensure_ascii=False,allow_nan=False)))
                result.append(cur.lastrowid)
            self.state()
            self.conn.execute('COMMIT')
        except BaseException:
            if self.conn.in_transaction: self.conn.execute('ROLLBACK')
            raise
        self._auto_backup()
        return tuple(result)

    def _live(self,s,game):
        self._open(s); g=s.game(game)
        if g.status!='Playing': raise ArenaError('Partij is niet lopend')
        return g

    def swap(self,game):
        def prep(s):
            g=self._live(s,game); return {'game':game,'old_white':g.white,'old_black':g.black}
        return self._write('swap',prep)

    def set_board(self,game,board):
        board=_board(board)
        def prep(s):
            g=self._live(s,game); s.require_free_board(board,game)
            return {'game':game,'board':board,'old':g.board}
        return self._write('board',prep)

    def cancel(self,game):
        def prep(s): self._live(s,game); return {'game':game}
        return self._write('cancel',prep)

    def finish(self,game,result,*,white_status=None,black_status=None):
        result=_result(result)
        if any(x is not None and x not in STATES for x in (white_status,black_status)): raise ArenaError('Ongeldige status na partij')
        def prep(s):
            g=self._live(s,game)
            return {'game':game,'result':result,'white_status':white_status or s.member(g.white).after_game,'black_status':black_status or s.member(g.black).after_game}
        return self._write('finish',prep)

    def correct(self,game,result):
        result=_result(result)
        def prep(s):
            self._open(s); g=s.game(game)
            if g.status!='Finished': raise ArenaError('Alleen gespeelde partijen corrigeren')
            if g.result==result: raise ArenaError('Uitslag is ongewijzigd')
            return {'game':game,'old':g.result,'new':result}
        return self._write('correct',prep)

    def rename(self,name):
        """Change only the display name, including for a closed tournament."""
        name=_name(name)
        def prep(s):
            if name==s.name: raise ArenaError('Toernooinaam is ongewijzigd')
            return {'old':s.name,'new':name}
        return self._write('rename',prep)

    def phase(self,new):
        if new not in ('Active','Finishing','Closed'): raise ArenaError('Ongeldige toernooifase')
        def prep(s):
            if new==s.phase: raise ArenaError('Fase is ongewijzigd')
            if new=='Closed' and any(g.status=='Playing' for g in s.games.values()): raise ArenaError('Werk lopende partijen eerst af')
            return {'old':s.phase,'new':new}
        return self._write('phase',prep)

    def _auto_backup(self):
        if not self.auto_backup: return
        try: self.backup(self.backup_path); self.backup_warning=None
        except Exception as e: self.backup_warning=f'Het toernooibestand is opgeslagen, maar de automatische back-up is mislukt. Er is mogelijk geen actuele reservekopie. Controleer de opslaglocatie en maak een back-up via Bestand → Back-up maken.\n\nTechnische details: {e}'

    def backup(self,destination):
        destination=Path(destination).resolve()
        if destination==self.path: raise ArenaError('Back-up mag niet het actieve bestand zijn')
        if destination.exists() and os.path.samefile(destination,self.path): raise ArenaError('Back-up verwijst naar actief bestand')
        _copy_database(self.conn,destination,replace=True)
        return destination

    @classmethod
    def restore(cls,source,destination,**kwargs):
        source,destination=Path(source).resolve(),Path(destination).resolve()
        if destination.exists(): raise ArenaError('Herstel naar een nieuw bestand; overschrijven is niet toegestaan')
        with cls(source,auto_backup=False) as src: _copy_database(src.conn,destination,replace=False)
        return cls(destination,**kwargs)


def _copy_database(conn,destination,*,replace):
    fd,temp=tempfile.mkstemp(prefix='.arena-',suffix='.tmp',dir=destination.parent); os.close(fd)
    try:
        dst=sqlite3.connect(temp)
        try:
            dst.execute('PRAGMA synchronous=FULL'); conn.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise ArenaError('Ongeldige back-up')
        finally: dst.close()
        # Windows FlushFileBuffers (via _commit) requires write access.
        # Do not truncate the completed SQLite snapshot.
        with open(temp,'r+b') as f: os.fsync(f.fileno())
        if replace: os.replace(temp,destination)
        else: os.link(temp,destination); os.unlink(temp)
        if os.name=='posix':
            dfd=os.open(destination.parent,os.O_RDONLY)
            try: os.fsync(dfd)
            finally: os.close(dfd)
    finally: Path(temp).unlink(missing_ok=True)
