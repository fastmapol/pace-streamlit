"""Spherical Mie spectra for the research demonstration; radius and wavelength in µm."""
import numpy as np
import miepython as mp
from scipy.integrate import trapezoid

BANDS_NM = (355., 440.159, 549.465, 664.564, 865.283, 2250.)
M6_RADII = (.1, .1732, .3, 1., 2.9, 8.4)

def spectrum(radius, sigma, wavelengths_nm, mr550, mi550, cr=0., beta=0., nodes=161):
    """Volume-lognormal bulk Q (area weighted), K (per volume), SSA and limiting curves."""
    wl=np.asarray(wavelengths_nm,dtype=float)
    if radius<=0 or sigma<0 or np.any(wl<=0) or mi550<0:
        raise ValueError("Invalid size, wavelength or absorption.")
    mr=mr550+cr*((550/wl)**2-1)
    mi=mi550*(550/wl)**beta
    if np.any(mr<=1) or np.any(mi<0) or not np.all(np.isfinite(mr+mi)):
        raise ValueError("Spectral refractive index is outside the demonstration domain (mr>1, mi>=0).")
    if sigma==0:
        r=np.array([radius]); weights=np.array([1.])
    else:
        z=np.linspace(-6*sigma,6*sigma,nodes)
        r=radius*np.exp(z)
        weights=np.exp(-.5*(z/sigma)**2)
        weights[[0,-1]]*=.5
        weights/=weights.sum()
    area=weights*3/(4*r)
    # Normalized area weights for bulk Q; cross sections per volume for K.
    geom=area.sum()
    reff=radius*np.exp(-sigma*sigma/2)
    xeff=2*np.pi*reff/(wl/1000)
    out={k:[] for k in ("Qext","Qsca","Qabs","SSA","Kext","Ksca","Kabs","eta_ext",
                        "Rayleigh_Qext","Rayleigh_Qsca","Rayleigh_Qabs","Rayleigh_SSA",
                        "Large_Qext","Large_Qsca","Large_Qabs","Large_SSA","Rayleigh_area_fraction","Large_weak_area_fraction")}
    for w,a,b in zip(wl,mr,mi):
        x=2*np.pi*r/(w/1000)
        e,s,_,_=mp.efficiencies_mx(complex(a,-b),x)
        e=np.asarray(e);s=np.asarray(s)
        if not np.all(np.isfinite(e+s)) or np.any(s>e+1e-8) or np.any(s<0):
            raise ValueError("Invalid Mie result")
        ke=area@e;ks=area@s;ka=max(0.,ke-ks)
        # Rayleigh leading-order terms, positive imaginary convention.
        f=(complex(a,b)**2-1)/(complex(a,b)**2+2)
        rs=(8/3)*x**4*abs(f)**2
        ra=4*x*f.imag
        re=rs+ra
        # Illustrative thresholds, requiring 95% of relevant predicted signal
        # within the limit, not just a small median x.
        ray=(x<=.3)&(abs(complex(a,b))*x<=.5)
        rw=area*re
        rayfrac=(rw@ray)/max(rw.sum(),1e-300)
        rayok=rayfrac>=.95
        # Large-particle weak absorption: straight chords, ignoring refraction/reflection.
        # mean chord length = 4r/3; Qabs approx (8/3) mi*x.
        la=(8/3)*b*x
        large=(x>=10)&(4*b*x<=.1)
        largefrac=(area@large)/geom
        largeok=largefrac>=.95 and (area@la)/geom<=.1
        lqa=(area@la)/geom
        vals=dict(Qext=ke/geom,Qsca=ks/geom,Qabs=ka/geom,SSA=ks/ke,
                  Kext=ke,Ksca=ks,Kabs=ka,eta_ext=2*reff*ke/3,
                  Rayleigh_Qext=(area@re)/geom,Rayleigh_Qsca=(area@rs)/geom,
                  Rayleigh_Qabs=(area@ra)/geom,Rayleigh_SSA=(area@rs)/(area@re),
                  Large_Qext=2.,Large_Qsca=2-lqa,Large_Qabs=lqa,Large_SSA=1-lqa/2,
                  Rayleigh_area_fraction=rayfrac,Large_weak_area_fraction=largefrac)
        if not rayok:
            for k in ("Qext","Qsca","Qabs","SSA"): vals["Rayleigh_"+k]=np.nan
        if not largeok:
            for k in ("Qext","Qsca","Qabs","SSA"): vals["Large_"+k]=np.nan
        for k,v in vals.items(): out[k].append(v)
    return dict(wavelength_nm=wl,mr=mr,mi=mi,x_eff=xeff,
                diameter_absorption_depth=4*mi*xeff,reff_um=np.full(len(wl),reff),
                veff=np.full(len(wl),np.expm1(sigma*sigma)),
                **{k:np.asarray(v) for k,v in out.items()})
