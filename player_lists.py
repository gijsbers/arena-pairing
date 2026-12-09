"""Portable player lists; never import results or virtual strength."""
import csv
import os
import tempfile
from pathlib import Path
from dataclasses import dataclass
from tournament import Tournament, ArenaError

@dataclass(frozen=True)
class PlayerRecord:
    name: str
    club: str = ''
    elo: str = ''
    def rating(self, system):
        return self.elo if system == 'elo' else self.club


def records_from_state(state):
    return [PlayerRecord(p.name, format(p.base,'g') if state.rating_system=='club' else '',
                         format(p.base,'g') if state.rating_system=='elo' else '')
            for p in sorted(state.players.values(),key=lambda p:p.name.casefold())]


def load_players(path):
    path=Path(path)
    if path.suffix.lower()=='.arena':
        with Tournament(path,read_only=True) as t:return records_from_state(t.state())
    # UTF-8 (including Excel BOM); delimiter inferred from the header only.
    with path.open(encoding='utf-8-sig',newline='') as f:
        header=f.readline(); f.seek(0)
        if not header:raise ArenaError('Leeg spelersbestand')
        delimiter=max((';',',','\t'),key=header.count)
        reader=csv.reader(f,delimiter=delimiter,strict=True)
        keys=[v.strip().casefold() for v in next(reader)]
        aliases={'name':('naam','name'),'club':('clubsterkte','club','club rating','clubschaal'), 'elo':('elo','elo-rating','elo rating')}
        cols={}
        for field, options in aliases.items():
            matches=[i for i,k in enumerate(keys) if k in options]
            if len(matches)>1:raise ArenaError('Ongeldige CSV-kolommen')
            if matches:cols[field]=matches[0]
        if 'name' not in cols:raise ArenaError('CSV vereist een kolom Naam of Name')
        result=[]; names=set()
        for row in reader:
            if not any(v.strip() for v in row):continue
            if len(row)!=len(keys):raise ArenaError(f'Ongeldig CSV-record op regel {reader.line_num}')
            def val(field):return row[cols[field]].strip() if field in cols else ''
            name=val('name')
            if not name:raise ArenaError(f'Naam ontbreekt op CSV-regel {reader.line_num}')
            if name.casefold() in names:raise ArenaError(f'Dubbele naam in spelersbestand: {name}')
            names.add(name.casefold()); result.append(PlayerRecord(name,val('club'),val('elo')))
        return result


def save_players(path, records):
    """Atomic UTF-8 CSV export; no tournament data besides names/base ratings."""
    path=Path(path)
    if path.suffix.lower()!='.csv':raise ArenaError('Kies een CSV-bestand')
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8-sig',newline='',dir=path.parent,delete=False) as f:
            temp=Path(f.name); writer=csv.writer(f,delimiter=';')
            writer.writerow(('Naam','Clubsterkte','Elo'))
            for p in records:writer.writerow((p.name,p.club.replace('.',','),p.elo))
        os.replace(temp,path)
    finally:
        if temp is not None:temp.unlink(missing_ok=True)
