import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "prism"))
from ri_spectra import ri_figure

def test_unique_ri_and_log_zero():
    base = pd.DataFrame(dict(wavelength_nm=[440.,550.,865.], mr=[1.46,1.45,1.44],
                             mi=[.02,.01,.005], mr550=1.45, cr=.01, mi550=.01,beta=1.))
    zero = base.assign(mi=0., mi550=0.)
    fig = ri_figure([base,base.copy(),zero], ["blue","red","green"], [440.,865.])
    assert len(fig.data) == 3
    np.testing.assert_allclose(fig.data[0].y, base.mr)
    np.testing.assert_allclose(fig.data[1].y, base.mi)
    np.testing.assert_allclose(fig.data[2].y, 0.)
    log = ri_figure([base,zero], ["blue","green"], [], log_mi=True)
    assert log.layout.yaxis2.type == "log"
    assert np.isnan(np.asarray(log.data[2].y,dtype=float)).all()
