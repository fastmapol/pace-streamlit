"""Decode native Plotly selection events without relying on trace indices."""


def selected_points(event):
    return (event or {}).get('selection',{}).get('points',[])


def map_selection(event, population):
    valid=set(population.station.astype(str))
    names=[]
    for point in selected_points(event):
        c=point.get('customdata')
        if isinstance(c,(list,tuple)) and len(c)==2 and str(c[0]) in valid:
            names.append(str(c[0]))
    names=list(dict.fromkeys(names))
    if len(names)==1:
        return names[0],None
    if names:
        return '',population.loc[population.station.astype(str).isin(names),'uid'].astype(str).tolist()
    return None,None


def scatter_selection(event, population):
    lookup=dict(zip(population.uid.astype(str),population.station.astype(str)))
    ids=[]
    for point in selected_points(event):
        c=point.get('customdata')
        if isinstance(c,(list,tuple)) and len(c)==2 and lookup.get(str(c[0]))==str(c[1]):
            ids.append(str(c[0]))
    ids=list(dict.fromkeys(ids))
    if not ids:
        return None,None
    names={lookup[i] for i in ids}
    return (next(iter(names)) if len(ids)==1 else ''),ids
