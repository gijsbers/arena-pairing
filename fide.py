"""Read a local FIDE fixed-width rating list. No network or player database."""
from dataclasses import dataclass
from pathlib import Path
import re
import unicodedata
from tournament import ArenaError

@dataclass(frozen=True)
class FidePlayer:
    fide_id: str
    name: str
    federation: str
    title: str
    rating: int
    birth_year: str
    flag: str


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c))


def decode(raw):
    try:return raw.decode('utf-8-sig')
    except UnicodeDecodeError:return raw.decode('cp1252',errors='replace')


def parse_player(line):
    ident=line[:15].strip(); name=line[15:76].strip()
    fed=line[76:80].strip(); rating=line[113:119].strip()
    if not ident.isascii() or not ident.isdecimal() or not name or not re.fullmatch(r'[A-Z]{3}',fed) or not re.fullmatch(r'[0-9]{1,4}',rating):return None
    if not 1<=int(rating)<=4000:return None
    return FidePlayer(ident,name,fed,line[84:89].strip(),int(rating),line[126:132].strip(),line[132:].strip())


def search_fide(path,query,federation='',limit=200):
    """Return (month label, matches, truncated). Stop after limit+1 matches.

    Search by ID or all name tokens, in any order. Keep memory bounded; each
    explicit search streams the local file. Missing/unrated rows are skipped.
    """
    tokens=normalized(query).replace(',',' ').split(); fed=federation.strip().upper()
    if not tokens and not fed:raise ArenaError('Geef een naam, FIDE-nummer of federatie op.')
    if limit<1:raise ValueError('limit must be positive')
    hits=[]
    with Path(path).open('rb') as f:
        header=decode(f.readline()).rstrip('\r\n')
        month=header[113:119].strip()
        if not (header.startswith('ID Number') and header[15:76].strip()=='Name' and header[76:80].strip()=='Fed' and re.fullmatch(r'[A-Z]{3}[0-9]{2}',month)):
            raise ArenaError('Onbekend FIDE-bestandsformaat')
        for raw in f:
            raw=raw.rstrip(b'\r\n'); line=decode(raw)
            player=parse_player(line)
            if player is None and len(raw)!=len(line):
                # Some files pad byte widths rather than Unicode character widths.
                ident=decode(raw[:15]); name=decode(raw[15:76]); tail=decode(raw[76:]).rstrip('\r\n')
                player=parse_player(ident.ljust(15)+name.ljust(61)+tail)
            if player is None or fed and player.federation!=fed:continue
            if len(tokens)==1 and tokens[0].isascii() and tokens[0].isdecimal():
                matches=player.fide_id==tokens[0]
            else:
                name=normalized(player.name); matches=all(token in name for token in tokens)
            if matches:
                if len(hits)==limit:return month,tuple(hits),True
                hits.append(player)
    return month,tuple(hits),False
