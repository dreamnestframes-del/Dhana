import json,sys
i=json.load(open('shots.json'));F=25;import math
b=[math.ceil(x*F-1e-6) for x in i['shots']]+[int(i['dur']*F)]
want=[int(x) for x in sys.argv[1].split(',')] if len(sys.argv)>1 else range(len(b)-1)
for k in sorted(want,key=lambda k:b[k]-b[k+1]): print(k,b[k],b[k+1])
