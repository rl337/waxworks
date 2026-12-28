"""Deterministic pupil/film/shutter strata matching the accepted preview."""
import math

def optical_pattern(count):
    if count not in (16,32,64,128,256,512):raise ValueError('Unsupported sample budget')
    state=0x56a17c93
    def random():
        nonlocal state
        state^=(state<<13)&0xffffffff;state^=state>>17;state^=(state<<5)&0xffffffff
        state &= 0xffffffff
        return state/4294967296
    def permutation():
        values=list(range(count))
        for i in range(count-1,0,-1):
            j=int(random()*(i+1));values[i],values[j]=values[j],values[i]
        return values
    order,px,py,shutter=[permutation() for _ in range(4)]
    rows=2**int(math.log2(count)/2);cols=count//rows;points=[]
    for i,cell in enumerate(order):
        x=2*((cell%cols+random())/cols)-1;y=2*((cell//cols+random())/rows)-1
        r=a=0
        if x!=0 or y!=0:
            if abs(x)>abs(y):r=x;a=math.pi/4*y/x
            else:r=y;a=math.pi/2-math.pi/4*x/y
        points.append(dict(disk=[r*math.cos(a),r*math.sin(a)],pixel=[(px[i]+random())/count-.5,(py[i]+random())/count-.5],time=(shutter[i]+random())/count))
    return points
