import sys, json, urllib.request, urllib.parse, re
UA = {'User-Agent': 'explainer-video-tool/0.1 (educational video research)'}
titles = '|'.join('File:' + t for t in sys.argv[1:])
u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(dict(action='query', titles=titles, prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=1400, format='json', redirects=1))
r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
out = {}
for p in r['query']['pages'].values():
    if 'imageinfo' not in p: print('なし:', p['title']); continue
    ii = p['imageinfo'][0]; m = ii['extmetadata']; g = lambda k: re.sub('<[^>]+>', '', m.get(k, {}).get('value', ''))[:90].replace('\n', ' ')
    print(f"{p['title']} | {ii['width']}x{ii['height']} | {g('LicenseShortName')} | {g('DateTimeOriginal')} | {g('Artist')}")
    out[p['title']] = dict(url=ii['url'], thumb=ii.get('thumburl'), lic=g('LicenseShortName'), date=g('DateTimeOriginal'), artist=g('Artist'), page=ii['descriptionurl'])
json.dump(out, open('found.json', 'a'), ensure_ascii=False); open('found.json', 'a').write('\n')
