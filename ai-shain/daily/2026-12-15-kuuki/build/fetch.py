import json,time,urllib.request,urllib.parse
UA='ClaudeCode-explainer-video/0.1 (https://claude.com/claude-code; low-volume educational use)'
def get(host,params):
    url=f'https://{host}/w/api.php?'+urllib.parse.urlencode(dict(params,format='json'))
    for i in range(6):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=60).read())
        except Exception as e: print('retry',e,flush=True); time.sleep(60*(i+1))
out={}
T='Evangelista Torricelli|Barometer|Blaise Pascal|Puy de Dôme|Florin Périer|Atmospheric pressure'
out['text']=get('en.wikipedia.org',dict(action='query',prop='extracts',explaintext=1,titles='Evangelista Torricelli|Barometer|Florin Périer',redirects=1))
time.sleep(30)
out['img']=get('en.wikipedia.org',dict(action='query',generator='images',titles=T,redirects=1,gimlimit=300,prop='imageinfo',iiprop='url|size|extmetadata',iiextmetadatafilter='LicenseShortName|Artist|DateTimeOriginal'))
time.sleep(30)
out['imgja']=get('ja.wikipedia.org',dict(action='query',generator='images',titles='エヴァンジェリスタ・トリチェリ|気圧計|ブレーズ・パスカル|ピュイ・ド・ドーム',redirects=1,gimlimit=300,prop='imageinfo',iiprop='url|size|extmetadata',iiextmetadatafilter='LicenseShortName|Artist|DateTimeOriginal'))
json.dump(out,open('q.json','w'));print('done')
