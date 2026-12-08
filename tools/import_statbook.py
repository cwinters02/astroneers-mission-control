"""Turn Connor's NHL 26 stat book (xlsx) into legacy.json for the Hall of Fame and record book.
Usage: python3 tools/import_statbook.py path/to/Astroneers_Stat_Book.xlsx
Reads each player's own box-score sheet, one row per game. Keeps a per-game list so
single-game records work, and totals so career leaders work. Anything not in the book is left out."""
import json, sys, openpyxl

SKATERS_UNUSED = {  # per-player sheets (kept for reference; the master sheet is used)
    'Moose Skater Box Score': ('Moose', '🫎'),
    'Beef Skater Box Score': ('Beef', '🥩'),
    'Mapletoes Skater Box Score': ('Mappletoes', '🍁'),
    'Gumbo Skater Box Score': ('Gumbo', '🍲'),
    'Girthquake Skater Box Score': ('Girthquake', '🌋'),
}
GOALIES = {'Moose Goalie Box Score': 'Moose McBroom', 'Gumbo Goalie Box Score': 'Gumbo Slice'}

def num(v):
    if v is None or v == '': return 0
    if isinstance(v, str):
        v = v.strip().rstrip('%')
        try: return float(v)
        except ValueError: return 0
    return float(v)

def header_row(ws):
    for i, row in enumerate(ws.iter_rows(min_row=1, max_row=4, values_only=True), start=1):
        if row and row[0] == 'Games': return i, [str(c or '').strip().lower() for c in row]
    raise SystemExit(f'no header in {ws.title}')

def col(h, *names):
    for n in names:
        for i, c in enumerate(h):
            if c.replace("'", '') == n: return i
    return None

def main(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    players = {}
    # skaters come from All_Skater_Box_Scores, the sheet the book's Summary totals use
    NAMES = {'Moose': ('Moose McBroom', '🫎'), 'Beef': ('Beef Flap', '🥩'), 'Mappletoes': ('Gordy Mapletoes', '🍁'), 'Gumbo': ('Gumbo Slice', '🍲'), 'Girthquake': ('Gary Girthquake', '🌋')}  # NHL 26 names (this year's are different)
    ws = wb['All_Skater_Box_Scores']; h = [str(c or '').strip().lower() for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
    ix = {k: col(h, *v) for k, v in {'g': ['goals'], 'a': ['assists'], 'hits': ['hits'], 'shots': ['shots'], 'bs': ['blocked shots'],
          'gv': ['giveaways'], 'tk': ['takeaways'], 'passes': ['passes completed', 'passes']}.items()}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row[0]: continue
        name, emo = NAMES.get(str(row[0]).strip(), (str(row[0]).strip(), '🏒'))
        p = players.setdefault(name, {'name': name, 'emoji': emo, 'games': []})
        p['games'].append({k: int(num(row[i])) for k, i in ix.items() if i is not None})
    for p in players.values():
        p['gp'] = len(p['games'])
        for k in ix: p[k] = sum(x.get(k, 0) for x in p['games'])
    for sheet, name in GOALIES.items():
        ws = wb[sheet]; hr, h = header_row(ws)
        ci = {k: col(h, *v) for k, v in {'sv': ['saves'], 'ga': ['ga'], 'bsh': ['breakaway shots'], 'bsv': ['breakaway saves'], 'w': ['wins']}.items()}
        gg = []
        for row in ws.iter_rows(min_row=hr + 1, values_only=True):
            if row[0] is None: continue
            note = str(row[8] or '').strip()
            gg.append({'sv': int(num(row[ci['sv']])), 'ga': int(num(row[ci['ga']])), 'w': str(row[ci['w']]).strip().lower() == 'yes',
                       'otl': note.upper() == 'OTL', 'brk': int(num(row[ci['bsh']])), 'brksv': int(num(row[ci['bsv']])), 'note': note if note.upper() != 'OTL' else ''})
        p = players.setdefault(name, {'name': name})
        p['ggames'] = gg; p['ggp'] = len(gg); p['gw'] = sum(x['w'] for x in gg); p['gotl'] = sum(x['otl'] for x in gg)
        p['sv'] = sum(x['sv'] for x in gg); p['ga'] = sum(x['ga'] for x in gg); p['sh'] = p['sv'] + p['ga']
        p['brk'] = sum(x['brk'] for x in gg); p['brksv'] = sum(x['brksv'] for x in gg)
    out = {'_howto': 'Built by tools/import_statbook.py from the NHL 26 stat book. Re-run it after adding games. Edit names, emoji, pos, awards, note or the hart field by hand if you like.',
           'eras': [{'title': 'NHL 26', 'loaded': True, 'partial': True,
                     'club': {'w': 271, 'l': 232, 'otl': 31, 'bestDiv': 1, 'note': 'Played for the Division 1 title'},  # overall record from the NHL 26 in-game club screen
                     'notes': "From Connor's stat book. It doesn't have every game yet.",
                     'hart': None,
                     'players': list(players.values())}]}
    json.dump(out, open('legacy.json', 'w'), ensure_ascii=False, indent=1)
    for p in players.values():
        print(p['name'], 'skater', p.get('gp'), 'G', p.get('g'), 'A', p.get('a'), '| net', p.get('ggp'), 'W', p.get('gw'), 'SV', p.get('sv'), 'GA', p.get('ga'))

if __name__ == '__main__':
    main(sys.argv[1])
