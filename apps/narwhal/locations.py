"""Optional offline nearest-place labels from the GeoNames gazetteer."""
from functools import lru_cache
import numpy as np
import pandas as pd

def xyz(lat, lon):
    lat,lon=np.deg2rad(np.asarray(lat,dtype=float)),np.deg2rad(np.asarray(lon,dtype=float))
    return np.column_stack((np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)))

@lru_cache(maxsize=1)
def gazetteer():
    from geonamescache import GeonamesCache
    from scipy.spatial import cKDTree
    cache=GeonamesCache(min_city_population=500)
    cities=list(cache.get_cities().values())
    countries=cache.get_countries()
    tree=cKDTree(xyz([c['latitude'] for c in cities],[c['longitude'] for c in cities]))
    return tree,cities,countries

def nearest_places(lat,lon):
    tree,cities,countries=gazetteer()
    distance,idx=tree.query(xyz(lat,lon))
    km=6371.0088*2*np.arcsin(np.clip(distance/2,0,1))
    result=[]
    for i,k in zip(idx,km):
        c=cities[i]; cc=c['countrycode']
        # Do not assign a distant mainland city to an isolated ocean station.
        result.append((c['name'],countries.get(cc,{}).get('name',cc),float(k)) if k<=100 else (None,None,float(k)))
    return result

def add_locations(d):
    """Infer missing fields once per station from mean location. Never replace user-supplied values."""
    d=d.copy()
    for c in ['city','country']:
        if c not in d: d[c]=pd.NA
        d[c]=d[c].astype('string').str.strip().replace('',pd.NA)
    d['location_inferred']=False
    missing=d.city.isna()|d.country.isna()
    if missing.any():
        points=d[['station','latitude','longitude']].copy()
        a=np.deg2rad(points.longitude)
        points['sin']=np.sin(a); points['cos']=np.cos(a)
        points=points.groupby('station').agg(latitude=('latitude','mean'),sin=('sin','mean'),cos=('cos','mean'))
        points=points.loc[points.index.isin(d.loc[missing,'station'])]
        places=nearest_places(points.latitude,np.rad2deg(np.arctan2(points.sin,points.cos)))
        for c,k in [('city',0),('country',1)]:
            lookup=dict(zip(points.index,[p[k] for p in places]))
            inferred=d.station.map(lookup)
            fill=d[c].isna()&inferred.notna()
            d.loc[fill,c]=inferred[fill]
            d.loc[fill,'location_inferred']=True
    return d

def station_labels(d):
    """Keep original station ID as selection key; text is display only."""
    if 'city' not in d and 'country' not in d:
        return dict(zip(d.station,d.station))
    result={}
    for station,g in d.groupby('station',sort=False):
        parts=[]
        for c in ['city','country']:
            if c in g:
                vals=sorted(set(g[c].dropna().astype(str))-{''})
                if vals: parts.append('; '.join(vals))
        inferred='location_inferred' in g and g.location_inferred.any()
        result[station]=str(station)+(' — '+', '.join(parts)+(' (approx.)' if inferred else '') if parts else '')
    return result
