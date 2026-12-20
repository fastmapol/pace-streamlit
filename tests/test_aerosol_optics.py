import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"explorer"))
from aerosol_optics import spectrum

def test_scaling_and_energy():
    a=spectrum(.1,0,[355,550,870],1.45,.01)
    b=spectrum(.2,0,[710,1100,1740],1.45,.01)
    for k in ["Qext","Qsca","Qabs","SSA"]:
        np.testing.assert_allclose(a[k],b[k],rtol=1e-10)
    np.testing.assert_allclose(a["Qext"],a["Qsca"]+a["Qabs"])
    assert np.all((a["SSA"]>=0)&(a["SSA"]<=1))

def test_nonabsorbing_and_lognormal():
    a=spectrum(.3,.35,[440,550,865],1.45,0.)
    np.testing.assert_allclose(a["SSA"],1.,atol=1e-10)
    np.testing.assert_allclose(a["Qabs"],0.,atol=1e-10)
    np.testing.assert_allclose(a["eta_ext"],2*a["reff_um"]*a["Kext"]/3)


def test_angular_sphere():
    from aerosol_optics import angular_matrix
    a=angular_matrix(.1,0,550.,1.45,.01)
    np.testing.assert_allclose(a["phase"][0],a["phase"][2])
    np.testing.assert_allclose(a["phase"][3],a["phase"][5])
    assert abs(a["integral"]-1)<.02
    np.testing.assert_allclose(a["fixed_aod"],a["fixed_volume"]/a["Kext550"])
