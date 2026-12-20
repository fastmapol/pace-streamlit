import numpy as np
import pandas as pd

def stats(d):
    n=len(d)
    return dict(n=n,stations=d.station.nunique(),reference=d.reference.mean(),satellite=d.satellite.mean(),bias=d.error.mean(),rmsd=np.sqrt((d.error**2).mean()),r=d.reference.corr(d.satellite) if n>1 and d.reference.nunique()>1 and d.satellite.nunique()>1 else np.nan)

def station_stats(d):
    rows=[]
    for name,g in d.groupby('station',sort=True):
        a=np.deg2rad(g.longitude)
        row=dict(station=name,latitude=g.latitude.mean(),longitude=np.rad2deg(np.arctan2(np.sin(a).mean(),np.cos(a).mean())),**stats(g))
        for c in ['country','city','station_label']:
            if c in g: row[c]='; '.join(sorted(set(g[c].dropna().astype(str))))
        rows.append(row)
    return pd.DataFrame(rows,columns=['station','latitude','longitude','n','stations','reference','satellite','bias','rmsd','r']+[c for c in ['country','city','station_label'] if c in d])

def time_groups(d, kind):
    t=d.time.dt.tz_localize(None)
    freq={'Daily':'D','Weekly':'W-SUN','Monthly':'M','Yearly':'Y'}[kind]
    return d.assign(bin=t.dt.to_period(freq).dt.start_time)

def temporal(d):
    return pd.DataFrame([dict(bin=k,**stats(g)) for k,g in d.groupby('bin')])
