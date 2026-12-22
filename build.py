# Scarica da OPTCG API le carte nuove e aggiorna l'archivio privato su Supabase.
import base64, io, json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from supabase import create_client

API = 'https://optcgapi.com/api'
W, H = 16, 22                   # devono coincidere con index.html
ART = (0.08, 0.10, 0.92, 0.65)  # zona dell'illustrazione
TW, TH, COLS, ROWS = 72, 100, 20, 15   # fogli di miniature

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'conta-carte (uso personale)'})
    for attempt in range(5):  # il servizio a volte è lento: si riprova
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError:
            raise
        except OSError as e:
            if attempt == 4:
                raise
            print('riprovo', url, e, flush=True)
            time.sleep(15 * (attempt + 1))

def process(card):
    try:
        im = Image.open(io.BytesIO(get(card['u']))).convert('RGB')
        w, h = im.size
        art = im.crop((round(w*ART[0]), round(h*ART[1]), round(w*ART[2]), round(h*ART[3])))
        card['f'] = base64.b64encode(art.resize((W, H), Image.BOX).tobytes()).decode()
        time.sleep(0.2)  # per non sovraccaricare il servizio
        return card, im.resize((TW, TH), Image.LANCZOS)
    except Exception as e:
        print('saltata', card['i'], e)
        return None

def main():
    bucket = create_client(os.environ['SUPABASE_URL'], os.environ['SUPABASE_SECRET_KEY']).storage.from_('carte')
    def put(name, data, kind):
        bucket.upload(name, data, {'content-type': kind, 'upsert': 'true', 'cache-control': '0'})

    existing = {f['name'] for f in bucket.list()}
    cards = json.loads(bucket.download('cards.json')) if 'cards.json' in existing else []
    known = {c['i'] for c in cards}
    new = {}
    rarity = {}
    for endpoint in ('allSetCards', 'allSTCards', 'allPromos'):
        for c in json.loads(get(f'{API}/{endpoint}/')):
            code, url = c.get('card_set_id'), c.get('card_image')
            key = c.get('card_image_id') or url
            if c.get('rarity'):
                rarity.setdefault(key, c['rarity'])
            if code and url and key not in known:
                new.setdefault(key, {'c': code, 'n': c.get('card_name', ''), 'i': key, 'u': url, 'r': c.get('rarity')})
    changed = 0
    for card in cards:  # completa la rarità delle carte già in archivio
        if rarity.get(card['i']) and card.get('r') != rarity[card['i']]:
            card['r'] = rarity[card['i']]
            changed += 1
    print('rarità aggiornate:', changed)
    print('carte nuove:', len(new))

    sheets = {}
    with ThreadPoolExecutor(3) as pool:
        for result in pool.map(process, new.values()):
            if not result:
                continue
            card, thumb = result
            card['t'] = len(cards)
            n, k = divmod(card['t'], COLS * ROWS)
            if n not in sheets:
                name = f's{n}.jpg'
                sheets[n] = (Image.open(io.BytesIO(bucket.download(name))).convert('RGB')
                             if k and name in existing else Image.new('RGB', (TW*COLS, TH*ROWS)))
            sheets[n].paste(thumb, ((k % COLS) * TW, (k // COLS) * TH))
            del card['u']
            cards.append(card)
    if not cards:
        sys.exit('nessuna carta scaricata')
    if not sheets and not changed:
        print('archivio già aggiornato')
        return
    for n, sheet in sheets.items():
        out = io.BytesIO()
        sheet.save(out, 'JPEG', quality=72)
        put(f's{n}.jpg', out.getvalue(), 'image/jpeg')
    put('cards.json', json.dumps(cards, separators=(',', ':')).encode(), 'application/json')
    put('version.json', json.dumps({'v': int(time.time()), 'n': len(cards)}).encode(), 'application/json')
    print(len(cards), 'carte in archivio')

if __name__ == '__main__':
    main()
