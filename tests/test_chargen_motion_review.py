"""The review clock and fixed framing must not change the pose."""
import pytest
from PIL import Image

from ambition_sprite2d_renderer.chargen.motion_review import phase_times, review_clip


def test_phase_times_include_only_the_nonloop_terminal_pose():
    assert phase_times(4,True)==[0.,.25,.5,.75]
    assert phase_times(3,False)==[0.,.5,1.]
    with pytest.raises(ValueError):phase_times(1,True)


class FakeDoc:
    def __init__(self, shift):
        self.frame={'width':100,'height':100,'center_x':50,'ground_y':85}
        self.clips={'jump':{'loop':False,'frames':3,'duration_ms':100}}
        self.shift=shift
    def solve(self, clip, t):return {},{}


def test_review_uses_one_crop_for_every_view_and_phase(monkeypatch):
    from ambition_sprite2d_renderer.chargen import motion_review as mr
    def paint(doc,clip,t,**kw):
        img=Image.new('RGBA',(100,100));y=round(75-30*t)+doc.shift
        img.paste((220,20,30,255),(47,y,53,y+10));return img
    monkeypatch.setattr(mr,'render_visible',paint)
    frames,report=review_clip({'front':FakeDoc(0),'side':FakeDoc(-4)},'jump',scale=1)
    assert len(frames)==3 and len(set(im.size for im in frames))==1
    assert report['samples']==[0.,.5,1.]
    def top(im):
        return min(y for y in range(im.height) for x in range(im.width)
                   if im.getpixel((x,y))==(220,20,30))
    assert top(frames[0])-top(frames[-1])==30
