import json,urllib.request,sys,base64
body=json.loads(open(sys.argv[1]).read()); out=sys.argv[2]
req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions",data=json.dumps(body).encode(),headers={"Content-Type":"application/json","x-goog-api-key":"dummy"})
try: r=json.load(urllib.request.urlopen(req,timeout=900))
except urllib.error.HTTPError as e: print("HTTP",e.code,e.read()[:900].decode(errors='ignore')); sys.exit(1)
json.dump(r,open(out+'.json','w'))
def walk(o,path=''):
    if isinstance(o,dict):
        for k,v in o.items(): walk(v,path+'.'+k)
    elif isinstance(o,list):
        for i,v in enumerate(o): walk(v,f'{path}[{i}]')
    else:
        s=str(o); print(path, (s[:90]+'…') if len(s)>90 else s, f'(len {len(s)})' if len(s)>90 else '')
walk({k:v for k,v in r.items()})
