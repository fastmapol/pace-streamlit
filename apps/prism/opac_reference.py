"""Native OPAC 4.0b RI reference spectra, independent of HUB5."""
from pathlib import Path
import io
import hashlib
import zipfile
from urllib.request import urlopen
import numpy as np
import pandas as pd

URL = "https://zenodo.org/records/7275005/files/opac_40b.zip"
COMPONENTS = {"inso":"Insoluble", "waso":"Water-soluble", "soot":"Soot (black carbon)",
              "ssam":"Sea salt accumulation", "sscm":"Sea salt coarse",
              "minn":"Mineral nucleation", "mian":"Mineral accumulation",
              "micn":"Mineral coarse", "suso":"Sulfate"}

def parse_archive(raw):
    frames, errors = [], []
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for item in archive.infolist():
            name = item.filename
            stem = Path(name).name
            code = stem[:4]
            if item.is_dir() or "/optdat/" not in name or code not in COMPONENTS:
                continue
            try:
                rh = float(stem[4:])
                lines = archive.read(item).decode("ascii", errors="replace").splitlines()
                start = next(i for i,l in enumerate(lines)
                             if all(k in l.lower() for k in ("wavelength","ref.real","ref.imag")))
                rows = []
                for line in lines[start+1:]:
                    try:
                        vals = [float(v.replace("D","E").replace("d","e"))
                                for v in line.strip().lstrip("#").split()]
                    except ValueError:
                        if rows: break
                        continue
                    if len(vals)!=9 or (rows and vals[0]<=rows[-1][0]):
                        if rows: break
                        continue
                    rows.append(vals)
                a = np.asarray(rows, float)
                if a.ndim!=2 or len(a)<2 or not np.isfinite(a).all() or np.any(a[:,0]<=0) or np.any(a[:,7]<=0) or np.any(a[:,8]>0):
                    raise ValueError("Invalid native table or imaginary RI sign")
                frames.append(pd.DataFrame(dict(dataset_id=name, component=code, material=COMPONENTS[code],
                              RH=rh, wavelength_nm=a[:,0]*1000, mr=a[:,7], mi=-a[:,8])))
            except Exception as exc:
                errors.append(f"{name}: {exc}")
    if not frames:
        raise ValueError("No recognized OPAC aerosol tables; " + "; ".join(errors[:3]))
    return pd.concat(frames, ignore_index=True), errors, hashlib.sha256(raw).hexdigest()

def download_archive():
    with urlopen(URL, timeout=45) as response:
        return response.read()

def model(w, mr550, mi550, cr, beta):
    w=np.asarray(w,float)
    return mr550+cr*((550/w)**2-1), mi550*(550/w)**beta

def fit_metrics(d, mr550, mi550, cr, beta):
    mr,mi=model(d.wavelength_nm, mr550,mi550,cr,beta)
    dr=mr-d.mr.to_numpy()
    di=mi-d.mi.to_numpy()
    good=(mi>0)&(d.mi.to_numpy()>0)
    return dict(n=len(d), mr_rmse=np.sqrt(np.mean(dr**2)), mi_rmse=np.sqrt(np.mean(di**2)),
                mi_log10_rmse=np.sqrt(np.mean((np.log10(mi[good])-np.log10(d.mi.to_numpy()[good]))**2)) if good.any() else np.nan,
                n_log=int(good.sum()))

def fit_parameters(d):
    """Unconstrained least squares in mr and log10(mi), for diagnostic comparison."""
    w=d.wavelength_nm.to_numpy()
    a=np.column_stack([np.ones(len(w)),(550/w)**2-1])
    mr,cr=np.linalg.lstsq(a,d.mr.to_numpy(),rcond=None)[0]
    ok=d.mi.to_numpy()>0
    if ok.sum()<2:
        return mr, 0., cr, 0.
    a=np.column_stack([np.ones(ok.sum()),np.log10(550/w[ok])])
    logmi,beta=np.linalg.lstsq(a,np.log10(d.mi.to_numpy()[ok]),rcond=None)[0]
    return mr,10**logmi,cr,beta
