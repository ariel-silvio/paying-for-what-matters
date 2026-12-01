import json,sys,base64
r=json.load(open(sys.argv[1]))
for s in r.get('steps',[]):
  for c in (s.get('content') or []):
    if c.get('type')=='video': open(sys.argv[2],'wb').write(base64.b64decode(c['data'])); print('ok',sys.argv[2]); sys.exit()
print('no video', str(r)[:600])
