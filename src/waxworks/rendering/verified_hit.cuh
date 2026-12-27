// Replay the whole ray, including other primitives at shared boundaries.
// Use original packed positions widened before subtraction. No triangle dilation.
struct D {
  double x,y,z;
  HD D operator-(D b) const {return {x-b.x,y-b.y,z-b.z};}
};
HD D widen(V v){return {v.x,v.y,v.z};}
HD D cross(D a,D b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
HD double dot(D a,D b){return a.x*b.x+a.y*b.y+a.z*b.z;}

__device__ __noinline__ void replay(const Params &p,V o,V d,const T *&hit,
                                     float &distance,float &u,float &v){
  atomicAdd(p.stats,1ULL);
  const T *original=hit;
  hit=nullptr;
  double best=500;
  D dir=widen(d);
  for(int k=0;k<p.scene.count;){
    const Node &node=p.scene.nodes[k];
    double lo=.000002,hi=best;
    for(int a=0;a<3;++a){
      double start=o[a],delta=d[a];
      if(delta==0){
        if(start<node.lo[a] || start>node.hi[a]) hi=-1;
      }else{
        double x=(node.lo[a]-start)/delta,y=(node.hi[a]-start)/delta;
        lo=fmax(lo,fmin(x,y));
        hi=fmin(hi,fmax(x,y));
      }
    }
    if(lo>hi+1e-12){k=node.next;continue;}
    ++k;
    for(int i=node.i;i<node.j;++i){
      const T &tri=p.scene.tris[i];
      D a=widen(tri.a.v),e=widen(tri.b.v)-a,f=widen(tri.c.v)-a;
      D s=widen(o)-a,h=cross(dir,f),q=cross(s,e);
      double det=dot(e,h);
      if(det==0) continue;
      double x=dot(s,h)/det,y=dot(dir,q)/det,t=dot(f,q)/det;
      if(x>=0 && y>=0 && x+y<=1 && t>=.000002 && t<best){
        best=t; hit=&tri; u=float(x); v=float(y);
      }
    }
  }
  distance=float(best);
  if(original!=hit) atomicAdd(p.stats+1,1ULL);
}
