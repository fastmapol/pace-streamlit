import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"apps"/"prism"))
from opac_reference import model,fit_parameters,fit_metrics,parse_archive
import io,zipfile

def test_fit():
    w=np.array([400.,550.,870.,1000.])
    mr,mi=model(w,1.5,.01,.02,1.2)
    d=pd.DataFrame(dict(wavelength_nm=w,mr=mr,mi=mi))
    p=fit_parameters(d)
    np.testing.assert_allclose(p,[1.5,.01,.02,1.2])
    assert fit_metrics(d,*p)["mi_log10_rmse"]<1e-12

def test_native_parser():
    f=io.BytesIO()
    with zipfile.ZipFile(f,"w") as z:
        z.writestr("opac/optdat/minn00","wavelength a b c d e f ref.real ref.imag\n0.44 0 0 0 0 0 0 1.5 -0.01\n0.55 0 0 0 0 0 0 1.48 -0.005\n")
    d,errors,sha=parse_archive(f.getvalue())
    assert not errors
    np.testing.assert_allclose(d.mi,[.01,.005])
    np.testing.assert_allclose(d.wavelength_nm,[440,550])
