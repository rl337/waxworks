"""Deterministic build-time data reduction; no render device required."""
import numpy as np


def pass_indices(materials):
    kinds=np.asarray(materials)[:,2].reshape(-1,3)
    possible_glass=(kinds.max(axis=1)>3.5)&(kinds.min(axis=1)<4.5)
    all_glass=(kinds.min(axis=1)>3.5)&(kinds.max(axis=1)<4.5)
    all_sky=kinds.min(axis=1)>8.5
    indices=np.arange(kinds.size,dtype=np.uint32).reshape(-1,3)
    return {'glass':indices[possible_glass].ravel(),
            'shadow':indices[~(all_glass|all_sky)].ravel()}



def ambiguity_flags(records,nodes,node_count,margin=.0006):
    """Conservative triangle AABB overlap flags for distinct optical payloads.

    Uses the existing threaded BVH, with no triangle removal or material changes.
    Adjacent same-medium edges are handled by a barycentric guard in the shader.
    """
    records=np.asarray(records);vertices=records[:,:3,:3]
    lower=vertices.min(axis=1)-margin;upper=vertices.max(axis=1)+margin
    payload=np.column_stack([records[:,:3,3],records[:,6,:3]])
    flags=np.zeros(len(records),np.uint32)
    nodes=np.asarray(nodes).reshape(-1,4)[:node_count*3].reshape(node_count,3,4)
    # Batch independent bounding-box queries; no Python loop per triangle/node.
    for start in range(0,len(records),4096):
        ids=np.arange(start,min(len(records),start+4096));cursor=np.zeros(len(ids),np.int32)
        active=np.ones(len(ids),bool)
        while active.any():
            lane=np.flatnonzero(active);which=ids[lane];node=nodes[cursor[lane]]
            overlap=np.all(lower[which]<=node[:,1,:3],axis=1)&np.all(upper[which]>=node[:,0,:3],axis=1)
            leaf=node[:,1,3]>=0
            work=np.flatnonzero(overlap&leaf)
            for j in range(6):
                take=work[node[work,2,0]>j]
                if not len(take):continue
                other=node[take,1,3].astype(int)+j;ours=which[take]
                different=np.any(payload[ours]!=payload[other],axis=1)
                touch=np.all(lower[ours]<=vertices[other].max(axis=1),axis=1)&np.all(upper[ours]>=vertices[other].min(axis=1),axis=1)
                flags[ours[different&touch]]=1
            cursor[lane]=np.where(overlap&~leaf,cursor[lane]+1,node[:,0,3].astype(int))
            active=(cursor<node_count)&(flags[ids]==0)
    return flags
