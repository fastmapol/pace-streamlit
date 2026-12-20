import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'apps'/'narwhal'))
import pandas as pd
import numpy as np
from data import discover,load,screen,compact
from metrics import stats,station_stats,time_groups,temporal
from plots import map_fig,scatter,series,coastline,PINK,ORANGE
from selection import map_selection,scatter_selection
class ExplorerTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.csv'
        pd.DataFrame(dict(station=['A','A','B'],latitude=[0,0,5],longitude=[179,-179,0],time=['2026-08-01T00:00:00Z','2026-08-02T12:00:00Z','2026-08-02T10:00:00Z'],reference=[.1,.2,.3],satellite=[.2,.1,.5],surface=['land','land','ocean'],valid_pixel_fraction=[.3,.8,1],source_csv=['private']*3)).to_csv(self.path,index=False)
        self.d=load(self.path)
    def test_discover(self):
        named=self.path.with_name("mapol_harp2_v5_aeronet_box21_dt180m_test01_202608_aot550.csv")
        named.write_bytes(self.path.read_bytes())
        self.path.with_name("notes.txt").touch()
        self.assertEqual(discover(self.path.parent),sorted([named,self.path]))
    def test_compact(self):
        out=self.path.with_name('compact.csv');compact(self.path,out); self.assertNotIn('source_csv',pd.read_csv(out));self.assertEqual(len(load(out)),3)
    def test_screen(self):
        q=screen(self.d,['land','ocean'],[pd.Timestamp('2026-08-01').date(),pd.Timestamp('2026-08-02').date()],50); self.assertEqual(len(q),2)
    def test_stats(self):
        s=stats(self.d);self.assertAlmostEqual(s['bias'],.2/3);self.assertAlmostEqual(s['rmsd'],np.sqrt(.06/3)); self.assertAlmostEqual(abs(station_stats(self.d).iloc[0].longitude),180)
    def test_temporal(self):
        t=temporal(time_groups(self.d,'Daily'));self.assertEqual(t.n.tolist(),[1,2]); self.assertEqual(len(temporal(time_groups(self.d,'Monthly'))),1)
    def test_plots(self):
        g=station_stats(self.d)
        m=map_fig(g,'bias','A',['B'],(-1,1))
        self.assertEqual(len(m.data),2)
        self.assertEqual(m.data[0].type,'scatter')
        self.assertGreater(len(coastline()[0]),1000)
        self.assertEqual(m.data[1].type,'scatter')
        self.assertEqual(tuple(m.data[1].marker.line.color),(PINK,ORANGE))
        self.assertEqual(tuple(m.layout.xaxis.range),(-180,180))
        self.assertEqual(tuple(m.layout.yaxis.range),(-90,90))
        self.assertIsNone(m.layout.yaxis.scaleanchor)
        self.assertTrue(m.layout.autosize)
        self.assertEqual(m.layout.clickmode,'event+select')
        self.assertGreater(m.layout.height,map_fig(g,'bias',full_width=False).layout.height)
        self.assertEqual(m.layout.font.size,16)
        f=scatter(self.d,'A',['0'])
        self.assertEqual(len(f.data),4)
        self.assertEqual(f.layout.xaxis.type,'log')
        self.assertEqual(f.layout.yaxis.type,'log')
        self.assertEqual(f.layout.clickmode,'event+select')
        ids=[str(c[0]) for trace in f.data[:3] for c in trace.customdata]
        self.assertEqual(sorted(ids),['0','1','2'])
        d=self.d.copy(); d.loc[0,'reference']=0
        self.assertEqual(sum(len(trace.x) for trace in scatter(d).data[:3]),2)
        self.assertEqual(sum(len(trace.x) for trace in scatter(d,log=False).data[:3]),3)
        self.assertEqual(len(series(self.d,'time',[('reference','AERONET','blue')],'Series').data),1)
        t=series(self.d,'time',[('reference','AERONET','blue')],'Series',matchup_ids=True)
        self.assertEqual(t.layout.clickmode,'event+select')
        self.assertEqual([str(c[0]) for c in t.data[0].customdata],['0','1','2'])
    def test_selection(self):
        def event(*points):
            return {'selection':{'points':[{'customdata':p} for p in points]}}
        self.assertEqual(map_selection(event(['A',2]),self.d),('A',None))
        self.assertEqual(map_selection(event(['A',2],['B',1],['A',2]),self.d),('', ['0','1','2']))
        self.assertEqual(map_selection(event(None,['invalid',1]),self.d),(None,None))
        self.assertEqual(scatter_selection(event(['0','A']),self.d),('A',['0']))
        self.assertEqual(scatter_selection(event(['0','A'],['2','B'],['0','A']),self.d),('', ['0','2']))
        self.assertEqual(scatter_selection(event(['0','B'],None),self.d),(None,None))
        self.assertEqual(scatter_selection({},self.d),(None,None))
if __name__=='__main__': unittest.main()
