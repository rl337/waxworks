"""Original First Light pose and cable, before later keepsakes."""
import numpy as np
from tasklight_scene import LampPose, LampCord, TaskLamp, scene_meshes
pose=LampPose(shoulder_deg=-65,elbow_deg=145,shade_deg=58,yaw_deg=-25.7,lit=True)
posed=scene_meshes(pose=pose)
class RearCord(LampCord):
    def curves(self):
        socket=super().curves()[0][0]
        # Pre-composition coordinates; final lamp translation is (.35,-.28,0).
        z=self.tabletop_m+.004; x=socket[0]; edge=.37465+.28
        return ((socket,(x,socket[1]+.06,socket[2]),(x,.32,z),(x,.42,z)),
                ((x,.42,z),(x,.52,z),(x,edge-.04,z),(x,edge,z)),
                ((x,edge,z),(x,edge+.025,z),(x,edge+.025,z-.04),(x,edge+.025,z-.10)),
                ((x,edge+.025,z-.10),(x,edge+.025,z-.25),(x+.02,edge+.025,z-.4),(x+.02,edge+.025,z-.55)))
posed['cord']=RearCord(lamp_pose=pose).mesh()
for m in posed['cord']:m.name='cord_'+m.name
bulb=np.array(TaskLamp(pose).emitter()[0])+[0,-.18,.7493]
