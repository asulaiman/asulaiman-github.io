# Download the Sketchfab cars as .glb: python3 fetch_sketchfab.py outdir
# Needs a Sketchfab API token (sketchfab.com > Settings > Password & API) in SKETCHFAB_TOKEN. In a Claude cloud session the token is
# a network secret the proxy adds to requests to api.sketchfab.com, so any placeholder value works there.
import json, os, sys, urllib.request

CARS = {  # game kind: (file, Sketchfab uid), all by Daniel Zhabotinsky, CC BY 4.0
    'sedan': ('kiri10', '7fd6e15785fa4aa9bfd6e31eb7c97ba6'),
    'suv': ('urban10', '2866efdfa943484391ef8313768e074d'),
    'ev': ('sigil07', '22abe5284d4c4b55920b8462eb24a8c1'),
    'compact': ('ace11', '055ff8a21b8d4d279debca089e2fafcd'),
    'police': ('urban10cop', '745830362bb342128ef6509345606ffe'),
    'taxi': ('illinois90taxi', '72d91f4bce814818b3cd1f2de60f8ef2'),
}
out = sys.argv[1]; os.makedirs(out, exist_ok=True); tok = os.environ.get('SKETCHFAB_TOKEN', 'proxy-injected')
for kind, (name, uid) in CARS.items():
    req = urllib.request.Request(f'https://api.sketchfab.com/v3/models/{uid}/download', headers={'Authorization': 'Token ' + tok})
    url = json.load(urllib.request.urlopen(req))['glb']['url']                        # a short-lived signed link to the archive
    urllib.request.urlretrieve(url, os.path.join(out, name + '.glb')); print(kind, name)
print(' '.join(f'{k}={n}.glb' for k, (n, _) in CARS.items()))                           # the argument list for sketchfab.py
