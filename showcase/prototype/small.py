import math, sys
import marks as m
def small(n,r,cx,cy,lon,lat,spikes,disc,k,w):
    step=2*r/n; out=[f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{disc}"/>'] if disc else []
    for j in range(n):
        for i in range(n):
            x,y=(i+.5)*step-r, r-(j+.5)*step
            if math.hypot(x,y)<=r-step*.25 and m.is_land(*m.unproject(x/r,y/r,lon,lat)): out.append(m.dot(cx+x,cy-y,step*k,m.INK))
    for deg,h in spikes: out.append(m.spike(cx,cy,r,deg,h,w,w*1.05,1.5))
    return m.tile("".join(out))
C=[small(7,38,46,56,12,18,((45,18),),None,.47,7),
 small(9,37,44,57,12,18,((45,21),),"#3a3a3a",.5,7),
 small(9,37,44,57,12,18,((68,14),(40,21)),"#3a3a3a",.5,6),
 small(11,37,44,57,16,12,((68,14),(40,21)),"#3a3a3a",.52,6),
 small(8,37,44,57,16,10,((68,14),(40,21)),"#444444",.55,6)]
h='<body style="margin:0">'
for bg in("#fff","#1c1f24"):
    h+=f'<div style="background:{bg};padding:12px;display:flex;gap:24px">'
    for i,t in enumerate(C):
        s=m.svg(100,100,t.replace('"t"',f'"t{i}{bg[1]}"').replace('#t)',f'#t{i}{bg[1]})'))
        h+='<div>'+"".join(s.replace('width="100" height="100"',f'width="{z}" height="{z}"',1)+' ' for z in(110,32,16))+'</div>'
    h+='</div>'
open(sys.argv[1],'w').write(h)
