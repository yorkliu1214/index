import unittest,tempfile,ast
from pathlib import Path
from aircontrol.advanced import Filter,Pinch,Classifier,features
class Advanced(unittest.TestCase):
    def test_filter(self):
        f=Filter(); self.assertEqual(f.update((0,0)),(0,0)); self.assertTrue(0<f.update((.1,.1))[0]<.1); f.reset(); self.assertEqual(f.update((1,1)),(1,1))
    def test_pinch(self):
        p=Pinch(); self.assertEqual(p.update(.1,.28,.42),''); p.update(.6,.28,.42); self.assertEqual(p.update(.1,.28,.42),'press'); self.assertEqual(p.update(.1,.28,.42),''); self.assertEqual(p.update(.6,.28,.42),'release')
    def test_classifier(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'data.json'; p=[(i*.01,i*.02) for i in range(21)]; c=Classifier(path); c.add('test',p); self.assertEqual(Classifier(path).predict(p),'test'); self.assertEqual(len(features(p)),42)
    def test_qt_event_collision(self):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'aircontrol/ui.py').read_text(encoding="utf-8")); self.assertFalse(any(isinstance(n,ast.FunctionDef) and n.name=='event' for n in ast.walk(tree)))
