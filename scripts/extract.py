import json, os, sys
# kullanim: python extract.py <static_data.json ve translations.json klasoru> <cikti.json>
base = sys.argv[1].rstrip('/') + '/'
OUT = sys.argv[2]
d = json.load(open(base + 'static_data.json'))
t = json.load(open(base + 'translations.json'))


def tr(tid, en):
    v = t.get(tid)
    return (v.get('TR') or en) if isinstance(v, dict) else en


B = {b['name']: b for b in d['buildings'] if b.get('village') == 'home'}
BI = {b['_id']: b for b in d['buildings']}


def bth(name):
    return [l['required_townhall'] for l in B[name]['levels']]


RES = {'Gold': 'g', 'Elixir': 'e', 'Dark Elixir': 'd'}
out = {'th': 0, 'items': [], 'bld': [], 'pets': [], 'eq': [], 'thw': {}, 'allow': {}, 'help': {}}

# building ids for gates
GATE = {'Laboratory': 'lab', 'Hero Hall': 'hh', 'Pet House': 'ph', 'Blacksmith': 'bs', 'Barracks': 'bar',
        'Dark Barracks': 'dbar', 'Workshop': 'ws', 'Spell Factory': 'sf', 'Dark Spell Factory': 'dsf'}
if 'Squad Barracks' in B:
    GATE['Squad Barracks'] = 'sqb'
out['gate'] = {v: B[k]['_id'] for k, v in GATE.items()}
PB = {'Barracks': 'bar', 'Dark Barracks': 'dbar', 'Workshop': 'ws', 'Spell Factory': 'sf',
      'Dark Spell Factory': 'dsf', 'Hero Hall': 'hh', 'Pet House': 'ph'}
if 'Squad Barracks' in B:
    PB['Squad Barracks'] = 'sqb'

# --- buildings (levels: cost/time to REACH level N at index N-1)
CAT = {'Army': 'off', 'Defense': 'def', 'Resource': 'res', 'Worker': 'util', 'Town Hall': 'th'}
for b in d['buildings']:
    if b.get('village') != 'home' or not b['levels']:
        continue
    if b['type'] == 'Wall':
        out['wall'] = {'id': b['_id'], 'n': tr(b['TID']['name'], b['name']), 'cost': [l['build_cost'] for l in b['levels']],
                       'rth': [l['required_townhall'] for l in b['levels']]}
        continue
    if b['type'] not in CAT:
        continue
    L = b['levels']
    out['bld'].append({'id': b['_id'], 'n': tr(b['TID']['name'], b['name']), 'en': b['name'], 'c': CAT[b['type']],
                       'r': RES.get(b['upgrade_resource'], 'g'),
                       'cost': [l['build_cost'] for l in L], 'time': [l['build_time'] for l in L],
                       'rth': [l['required_townhall'] for l in L]})
    if b['name'] == 'Town Hall':
        for l in L:
            w = l.get('weapon')
            if w:
                out['thw'][l['level']] = {'n': tr(w['TID']['name'], w['name']), 'r': RES[w['upgrade_resource']],
                                          'cost': [x['build_cost'] for x in w['levels']],
                                          'time': [x['build_time'] for x in w['levels']]}
# allowed counts per TH (cumulative unlocks)
th = B['Town Hall']
out['th'] = max(l['level'] for l in th['levels'])
cum = {}
for l in th['levels']:
    for u in l.get('unlocks') or []:
        cum[u['_id']] = cum.get(u['_id'], 0) + u['quantity']
    out['allow'][l['level']] = dict(cum)

# KB sarti verilmeyen binalar (orn. birlestirmeyle yapilanlar): ilk izin verildigi KB'yi kullan
first = {}
for lv in sorted(out['allow']):
    for bid in out['allow'][lv]:
        first.setdefault(bid, lv)
for b in list(out['bld']):
    if None in b['rth']:
        if b['id'] not in first:
            out['bld'].remove(b)
            print('Atlandi (KB sarti yok):', b['en'])
            continue
        f = first[b['id']]
        b['rth'] = [r if r is not None else f for r in b['rth']]
        print('KB sarti eklendi:', b['en'], '->', f)

# birlestirme kurallari: birlestirilmis bina -> {kaynak bina: adet}; KB seviyesine bagli olanlar ayri
out['merge'], out['thm'] = {}, {}
for b in d['buildings']:
    if b.get('village') != 'home':
        continue
    for l in b['levels']:
        mr = l.get('merge_requirement')
        if not mr:
            continue
        cnt = {}
        for m in mr:
            cnt[str(m['_id'])] = cnt.get(str(m['_id']), 0) + 1
        if b['name'] == 'Town Hall':
            out['thm'][l['level']] = cnt
        else:
            out['merge'][str(b['_id'])] = cnt
            break

# --- lab items + heroes (index L-1: cost/time from L to L+1; rq/rth index L-1 for level L)
pbl = {k: bth(n) for n, k in PB.items()}


def add(x, cat, reqkey, pbk):
    L = x['levels']
    out['items'].append({'id': x['_id'], 'n': tr(x['TID']['name'], x['name']), 'en': x['name'], 'c': cat,
                         'r': RES[x['upgrade_resource']], 'pb': pbk, 'ub': x['production_building_level'],
                         'uth': pbl[pbk][x['production_building_level'] - 1],
                         'cost': [l['upgrade_cost'] for l in L], 'time': [l['upgrade_time'] for l in L],
                         'rq': [l[reqkey] for l in L], 'rth': [l['required_townhall'] for l in L]})


for h in d['heroes']:
    if h['village'] == 'home':
        add(h, 'hero', 'required_hero_tavern_level', 'hh')
for x in d['troops']:
    if x['village'] != 'home' or x.get('super_troop') or x.get('is_seasonal') or x['production_building_level'] < 1:
        continue
    add(x, {'Barracks': 'et', 'Dark Barracks': 'dt', 'Workshop': 'siege', 'Squad Barracks': 'sq'}[x['production_building']], 'required_lab_level',
        PB[x['production_building']])
for x in d['spells']:
    if x.get('is_seasonal'):
        continue
    add(x, 'es' if x['production_building'] == 'Spell Factory' else 'ds', 'required_lab_level', PB[x['production_building']])
for it in out['items']:
    if it['en'] == 'Barbarian' and it['time'][0] == 0:
        it['time'][0] = 1800  # wiki: level 2 research 30m

# --- pets
for p in d['pets']:
    L = p['levels']
    out['pets'].append({'id': p['_id'], 'n': tr(p['TID']['name'], p['name']), 'en': p['name'], 'r': 'd',
                        'cost': [l['upgrade_cost'] for l in L], 'time': [l['upgrade_time'] for l in L],
                        'rq': [l['required_pet_house_level'] for l in L], 'rth': [l['required_townhall'] for l in L]})

# --- equipment
HN = {h['name']: tr(h['TID']['name'], h['name']) for h in d['heroes']}
for e in d['equipment']:
    L = e['levels']
    out['eq'].append({'id': e['_id'], 'n': tr(e['TID']['name'], e['name']), 'en': e['name'], 'h': HN.get(e['hero'], e['hero']),
                      'ep': str(e.get('rarity', '')).lower() == 'epic',
                      'o': [[l['upgrade_cost'].get('shiny_ore', 0), l['upgrade_cost'].get('glowy_ore', 0), l['upgrade_cost'].get('starry_ore', 0)] for l in L],
                      'rq': [l['required_blacksmith_level'] for l in L], 'rth': [l['required_townhall'] for l in L]})

# --- helpers
for h in d['helpers']:
    out['help'][h['_id']] = {'n': tr(h['TID']['name'], h['name']), 'en': h['name'],
                             'm': [l.get('boost_multiplier', 0) for l in h['levels']]}
out['bhut'] = B["Builder's Hut"]['_id']
out['bob'] = B["B.O.B's Hut"]['_id']
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('KB', out['th'], '| bina', len(out['bld']), '| birlik/buyu/kahraman', len(out['items']), '| evcil', len(out['pets']), '| ekipman', len(out['eq']))
