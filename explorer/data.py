from pathlib import Path
from io import BytesIO
import re
import numpy as np
import pandas as pd

REQUIRED = ['station','latitude','longitude','time','reference','satellite']
OPTIONAL = ['product','surface','reference_aod550','valid_pixel_fraction','n_pixels','n_pixels_available','n_reference','meets_requirement','chi2','nv_ref','nv_dolp','country','city','i','j','granule']

def discover(directory):
    """Discover internally supplied matchup CSV files, including named experiments."""
    return sorted(p for p in Path(directory).glob("*.csv") if p.is_file())

def compact(source, destination):
    df = pd.read_csv(source)
    missing = set(REQUIRED)-set(df)
    if missing: raise ValueError(f'Missing columns: {missing}')
    df[REQUIRED+[c for c in OPTIONAL if c in df]].to_csv(destination,index=False)

PRODUCT_LABELS = {'aod550':'AOD 550 nm','ssa550':'SSA 550 nm','aaod550':'AAOD 550 nm','unspecified':'Unspecified product'}
PRODUCT_ALIASES = {
    'aod':'aod550','aod550':'aod550','aot':'aod550','aot550':'aod550',
    'ssa':'ssa550','ssa550':'ssa550','aaod':'aaod550','aaod550':'aaod550',
    'aaot':'aaod550','aaot550':'aaod550',
}

def normalize_product(value):
    key = re.sub(r'[^a-z0-9]', '', str(value).lower())
    return PRODUCT_ALIASES.get(key, str(value).strip().lower())

def infer_product(name):
    match = re.search(r'(?:^|[^a-z0-9])(aaod|aaot|aod|aot|ssa)[_-]?550(?:[^a-z0-9]|$)',str(name).lower())
    return normalize_product(match.group(1)) if match else 'unspecified'

def products(d):
    order = list(PRODUCT_LABELS)
    return sorted(d['product'].unique(),key=lambda p:(order.index(p) if p in order else len(order),p))

def load_upload(payload, name):
    # No disk write or shared cache for user uploads.
    return load(BytesIO(payload), name=name)

def load(path, name=None):
    d = pd.read_csv(path, dtype={'station':'string','product':'string','granule':'string'})
    missing = set(REQUIRED)-set(d)
    if missing: raise ValueError(f'Missing columns: {missing}')
    d = d.copy()
    d['uid'] = np.arange(len(d)).astype(str)
    fallback = infer_product(name if name is not None else getattr(path,'name',path))
    if 'product' not in d:
        d['product'] = fallback
    else:
        labels=d['product'].astype('string').str.strip().replace('',pd.NA)
        known=labels.dropna().map(normalize_product).unique()
        if labels.isna().any() and len(known)>1:
            raise ValueError('Combined datasets must specify product on every row.')
        d['product']=labels.fillna(known[0] if len(known)==1 else fallback).map(normalize_product)
    d['station']=d['station'].str.strip().replace('',pd.NA)
    d['time'] = pd.to_datetime(d.time,utc=True,errors='coerce',format='mixed')
    for c in ['latitude','longitude','reference','satellite','reference_aod550','valid_pixel_fraction','n_pixels','n_pixels_available','n_reference','chi2','nv_ref','nv_dolp']:
        if c in d: d[c] = pd.to_numeric(d[c],errors='coerce').replace([np.inf,-np.inf],np.nan)
    for c in ['i','j']:
        if c in d:
            v=pd.to_numeric(d[c],errors='coerce').replace([np.inf,-np.inf],np.nan)
            d[c]=v.where(v.ge(0)&v.mod(1).eq(0)&v.lt(2**63)).astype('Int64')
    d = d.dropna(subset=REQUIRED)
    d = d[d.latitude.between(-90,90)&d.longitude.between(-180,180)].copy()
    if 'surface' not in d: d['surface']='unknown'
    d['surface']=d.surface.fillna('unknown').astype(str).str.lower()
    if 'valid_pixel_fraction' in d: d['coverage']=100*d.valid_pixel_fraction
    else: d['coverage']=np.nan
    if {'n_pixels','n_pixels_available'}<=set(d):
        d['coverage']=d.coverage.fillna(100*d.n_pixels/d.n_pixels_available.where(d.n_pixels_available>0))
    d['coverage']=d.coverage.where(d.coverage.between(0,100))
    d['error']=d.satellite-d.reference
    return d

def screen(d, surfaces, dates, coverage=0, rules=None):
    start,end=(pd.Timestamp(x,tz='UTC') for x in dates)
    mask=d.surface.isin(surfaces)&(d.time>=start)&(d.time<end+pd.Timedelta(days=1))
    if coverage>0: mask &= d.coverage.ge(coverage)
    for key,lo,hi in rules or []:
        if lo is not None: mask &= d[key].ge(lo)
        if hi is not None: mask &= d[key].le(hi)
    return d.loc[mask].copy()
