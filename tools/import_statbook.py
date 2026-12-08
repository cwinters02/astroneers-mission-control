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
    # full-season totals from the NHL 26 in-game club screen (Dec 7 photos). These replace the stat book's
    # partial counts where the screen has the stat. Takeaways, shots and goalie saves/wins aren't on that
    # screen yet, so those stay as the stat book's logged numbers (kept under 'logged').
    INGAME = {  # name: (gamertag, skater GP, goalie GP, G, A, +/-, DNF%, PIM, PPG, SHG, hits, pass%, blocks, giveaways)
        'Moose McBroom':        ('WINTRXS',         538, 89, 952, 867, 257, 14, 340, 6, 0, 2774, 66.9, 387, 4693),
        'Gumbo Slice':          ('Toastedlemur669', 356, 251, 557, 489, 48, 9, 160, 0, 0, 1576, 71.8, 264, 2972),
        'Gordy Mapletoes':      ('TheHoax_WP',      529, 0, 839, 919, 146, 9, 333, 6, 4, 3083, 73.5, 230, 2685),
        'Beef Flap':            ('TheCicc_WP',      523, 0, 692, 809, 181, 15, 289, 2, 2, 1439, 79.2, 328, 2120),
        'Barry McCahhkner III': ('TheBeast_WP',     120, 4, 66, 164, -17, 9, 132, 1, 0, 749, 75.7, 97, 476),
        "McBroom's Mom Loo...": ('Tonycloses',      54, 0, 70, 44, -37, 16, 50, 1, 1, 172, 67.2, 23, 375),
        'Freddy Finklestein':   ('TheSauceWithin',  19, 0, 20, 18, -40, 21, 76, 0, 0, 105, 65.5, 9, 134),
        'Li Duck':              ('TheLuck_WP',      9, 0, 1, 7, -9, 0, 14, 0, 0, 30, 66.7, 6, 39),
        'Mike Greco':           ('jeezyy8877',      1, 0, 1, 5, 5, 0, 0, 0, 0, 1, 88.9, 1, 4),
    }
    EMO = {'Barry McCahhkner III': '🧔', "McBroom's Mom Loo...": '👵', 'Freddy Finklestein': '🎙️', 'Li Duck': '🦆', 'Mike Greco': '🏒'}
    for name, t in INGAME.items():
        p = players.setdefault(name, {'name': name, 'emoji': EMO.get(name, '🏒'), 'games': []})
        logged = {k: p[k] for k in ('gp', 'g', 'a', 'hits', 'tk', 'shots', 'bs', 'gv', 'passes', 'ggp', 'gw', 'gotl', 'sv', 'ga', 'sh') if k in p}
        if logged: p['logged'] = logged
        (p['tag'], p['gp'], p['ggp'], p['g'], p['a'], p['pm'], p['dnf'], p['pim'], p['ppg'], p['shg'], p['hits'], p['passpct'], p['bs'], p['gv']) = t
        p['full'] = True
        for k in ('tk', 'shots', 'sv', 'ga', 'sh', 'gw', 'gotl'):  # not on the in-game screen yet: logged games only
            if k in p: p[k + '_logged'] = p.pop(k)
    out = {'_howto': 'Built by tools/import_statbook.py from the NHL 26 stat book. Re-run it after adding games. Edit names, emoji, pos, awards, note or the hart field by hand if you like.',
           'eras': [{'title': 'NHL 26', 'loaded': True, 'partial': True,
                     'club': {'w': 352, 'l': 283, 'otl': 38, 'gp': 673, 'bestDiv': 1, 'note': 'Played for the Division 1 title',
                              'altRecord': '271-232-31'},  # EASHL 3v3 Club Stats screen; the Clubs screen shows 271-232-31 (534 games)
                     # every stat on the NHL 26 EASHL 3v3 Club Stats screen (Dec 7 photos)
                     'clubStats': [['Games played', '673'], ['Record', '352-283-38'], ['Division titles', '16'], ['Club finals played', '6'],
                                   ['Goals for', '3,094'], ['Goals against', '2,942'], ['Goal difference', '+152'], ['Avg goals for', '4.60'], ['Avg goals against', '4.37'],
                                   ['Avg win margin', '3.35'], ['Avg loss margin', '3.63'], ['Shutouts', '46'], ['Wins by DNF', '148'], ['DNF %', '18'],
                                   ['Shots a game', '16.7'], ['Shots against a game', '15.0'], ['Shooting %', '27.5'], ['Hits', '8,818'], ['Hits a game', '13.1'],
                                   ['Blocked shots', '1,289'], ['Passing %', '73.5'], ['Faceoff %', '51.4'], ['Faceoffs won', '6,600'], ['Faceoffs lost', '6,238'],
                                   ['Breakaway goals', '392'], ['Breakaway %', '41.8'], ['One-timer goals', '217'], ['One-timer %', '18.3'],
                                   ['Penalty shot goals', '183'], ['Avg time on attack', '8:35'], ['Longest current streak', '-5']],
                     'notes': 'Full-season totals from the in-game club screen; takeaways, shots and goalie saves still from the stat book.',
                     'hart': None,
                     # EA cup seasons from the NHL 26 Club Rank screen (Dec 7 photos). Seasons 1 and 5 not sent yet.
                     'seasons': [
                         {'n': 2, 'cup': 'Pro Cup', 'finish': '3v3 Contender', 'gp': 40, 'w': 20, 'l': 18, 'otl': 2, 'gf': 197, 'ga': 188, 'rank': 18562},
                         {'n': 3, 'cup': 'Pro Cup', 'finish': '3v3 Contender', 'gp': 47, 'w': 33, 'l': 12, 'otl': 2, 'gf': 212, 'ga': 159, 'rank': 19988},
                         {'n': 4, 'cup': 'Elite Cup', 'finish': '3v3 Participant', 'gp': 40, 'w': 16, 'l': 20, 'otl': 4, 'gf': 165, 'ga': 215, 'rank': 19500},
                         {'n': 6, 'cup': 'Elite Cup', 'finish': '3v3 Participant', 'gp': 3, 'w': 0, 'l': 3, 'otl': 0, 'gf': 3, 'ga': 16, 'rank': 19085},
                     ],
                     'players': list(players.values())}]}
    json.dump(out, open('legacy.json', 'w'), ensure_ascii=False, indent=1)
    for p in players.values():
        print(p['name'], 'skater', p.get('gp'), 'G', p.get('g'), 'A', p.get('a'), '| net', p.get('ggp'), 'W', p.get('gw'), 'SV', p.get('sv'), 'GA', p.get('ga'))

if __name__ == '__main__':
    main(sys.argv[1])
