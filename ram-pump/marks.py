"""marks.py q[,q..] [shot,shot] : frame numbers at these fractions of every caption line (for test stills)"""
import json,sys
T=json.load(open('build/timing.json')); q=[float(x) for x in sys.argv[1].split(',')]; ids=sys.argv[2].split(',') if len(sys.argv)>2 else None
print(','.join(str(int((a+(b-a)*k)*24)) for s in T['shots'] if not ids or s['id'] in ids for a,b,_ in s['caps'] for k in q))
