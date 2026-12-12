import unittest,tempfile
from pathlib import Path
from aircontrol.logic import Gesture,map_cursor,ratio
from aircontrol.store import Store
class Tests(unittest.TestCase):
    def points(self,r):
        p=[(.5,.5)]*21; p[9]=(.5,.7); p[4]=(.5+r*.2,.5); return p
    def test_ratio(self): self.assertAlmostEqual(ratio(self.points(.2)),.2)
    def test_map(self): self.assertEqual(map_cursor((0,1)),(0,1))
    def test_click(self):
        g=Gesture(); self.assertTrue(g.update(self.points(.2),1)[1]); self.assertFalse(g.update(self.points(.2),2)[1]); g.update(self.points(.5),3); self.assertTrue(g.update(self.points(.2),4)[1])
    def test_loss(self):
        g=Gesture(); g.update(self.points(.2),1); self.assertIsNone(g.update([],2)[0]); self.assertIsNone(g.position)
    def test_store(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.db'; Store(p).add('QR','hello'); self.assertEqual(Store(p).recent()[0][1:],('QR','hello'))
if __name__=='__main__': unittest.main()
