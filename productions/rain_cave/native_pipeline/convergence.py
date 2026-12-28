"""Conservative within-frame tile stopping; experimental, not a variance guarantee."""
import numpy as np

class TileConvergence:
    def __init__(self, height, width, tile=8, threshold=1/255, minimum=128, halo=1):
        if height<=0 or width<=0 or tile<=0:raise ValueError('Positive dimensions required')
        self.height,self.width,self.tile=height,width,tile
        if halo not in (0,1):raise ValueError("halo must be zero or one")
        self.halo=halo
        self.threshold,self.minimum=threshold,minimum
        self.shape=((height+tile-1)//tile,(width+tile-1)//tile)
        self.streak=np.zeros(self.shape,np.uint8)
        self.active=np.ones(self.shape,bool)
        self.previous=None

    def update(self, image, samples):
        image=np.asarray(image,dtype=np.float32)
        if image.shape!=(self.height,self.width,3) or not np.isfinite(image).all():
            raise ValueError('Expected finite RGB image')
        if self.previous is not None:
            delta=np.max(np.abs(image-self.previous),axis=2)
            padded=np.pad(delta,((0,self.shape[0]*self.tile-self.height),(0,self.shape[1]*self.tile-self.width)))
            error=padded.reshape(self.shape[0],self.tile,self.shape[1],self.tile).max(axis=(1,3))
            self.streak=np.where(error<=self.threshold,np.minimum(self.streak.astype(int)+1,255),0).astype(np.uint8)
            if samples>=self.minimum:
                noisy=self.streak<2
                # Keep a tile halo around unresolved areas (silhouettes/highlights).
                pad=np.pad(noisy,1,constant_values=False)
                expanded=np.zeros_like(noisy)
                for y in range(3):
                    for x in range(3):expanded|=pad[y:y+self.shape[0],x:x+self.shape[1]]
                self.active &= expanded if self.halo else noisy
        self.previous=image.copy()
        return np.repeat(np.repeat(self.active,self.tile,0),self.tile,1)[:self.height,:self.width].astype(np.uint8)*255


def image_error(reference,candidate):
    error=np.abs(np.asarray(reference,dtype=float)-np.asarray(candidate,dtype=float))/255
    return {'mean_absolute':float(error.mean()),'p99':float(np.quantile(error,.99)),
            'p999':float(np.quantile(error,.999)),'maximum':float(error.max())}
