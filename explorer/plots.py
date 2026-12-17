import json
import math
from functools import lru_cache
from pathlib import Path

import plotly.graph_objects as go

BLUE='#2475ac'; ORANGE='#df852b'; PINK='#c218a8'
FONT=dict(family='Arial, sans-serif',size=16,color='#25364a')
MAP_TITLES={'reference':'AERONET reference','satellite':'Satellite retrieval','bias':'Signed bias','rmsd':'RMSD'}


@lru_cache(maxsize=1)
def coastline():
    """Same offline Natural Earth outlines used in the original Explorer."""
    rings=json.loads(Path(__file__).with_name('natural_earth_110m_land.json').read_text())
    x=[]; y=[]
    for ring in rings:
        for lon,lat in ring:
            x.append(lon); y.append(lat)
        x.append(None); y.append(None)
    return x,y


def style(fig, height, title=None, margin=None):
    fig.update_layout(template='plotly_white',autosize=True,height=height,font=FONT,
                      title=dict(text=title,font=dict(size=20)),
                      margin=margin or dict(l=60,r=24,t=48,b=52),
                      legend=dict(font=dict(size=15)),hoverlabel=dict(font_size=15))
    fig.update_xaxes(tickfont=dict(size=14),title_font=dict(size=17),automargin=True)
    fig.update_yaxes(tickfont=dict(size=14),title_font=dict(size=17),automargin=True)
    return fig


def map_fig(g, metric, focus='', selected=(), limits=None, full_width=True):
    lo,hi=limits or (0,1)
    x,y=coastline()
    fig=go.Figure(go.Scatter(x=x,y=y,mode='lines',line=dict(color='#a9b5b0',width=.65),
                            hoverinfo='skip',showlegend=False,name='Natural Earth boundaries'))
    # Cartesian axes support native Plotly click, box and lasso selection.
    # Do not scale-anchor: the full longitude extent should occupy the panel width.
    focused=g.station.eq(focus) if focus else g.station.isin([])
    chosen=g.station.isin(selected)
    fig.add_trace(go.Scatter(x=g.longitude,y=g.latitude,mode='markers',
        customdata=g[['station','n']].to_numpy(),text=g.station_label if 'station_label' in g else g.station,
        marker=dict(size=[12 if f or s else 8 for f,s in zip(focused,chosen)],
                    color=g[metric],colorscale='RdBu_r' if metric=='bias' else 'Viridis',
                    cmin=lo,cmax=hi,showscale=True,
                    colorbar=dict(title=dict(text=metric,font=dict(size=16)),tickfont=dict(size=14),thickness=14),
                    line=dict(color=[PINK if f else ORANGE if s else '#526675' for f,s in zip(focused,chosen)],
                              width=[2.8 if f else 2.4 if s else .4 for f,s in zip(focused,chosen)])),
        unselected=dict(marker=dict(opacity=1)),selected=dict(marker=dict(opacity=1)),
        hovertemplate='%{text}<br>N=%{customdata[1]}<br>Value=%{marker.color:.3f}<extra></extra>',showlegend=False))
    style(fig,580 if full_width else 350,MAP_TITLES.get(metric,metric.capitalize()),
          dict(l=58,r=68,t=49,b=55))
    fig.update_layout(showlegend=False,dragmode='select',clickmode='event+select',
                      plot_bgcolor='#ffffff',paper_bgcolor='#ffffff',uirevision='global-map')
    fig.update_xaxes(title_text='Longitude (°)',range=[-180,180],dtick=60 if full_width else 90,
                     showgrid=True,gridcolor='#edf0f2',zeroline=False)
    fig.update_yaxes(title_text='Latitude (°)',range=[-90,90],dtick=30 if full_width else 45,
                     showgrid=True,gridcolor='#edf0f2',zeroline=False)
    return fig


def scatter(d,focus='',selected=(),log=True,selected_exact=(),axis_range=None):
    fig=go.Figure(); q=d[(d.reference>0)&(d.satellite>0)] if log else d
    chosen=q.uid.isin(selected); focused=q.station.eq(focus)&~q.uid.isin(selected_exact)
    # Disjoint traces: a focused matchup appears once, including when selected.
    for mask,label,color,size in [(~chosen&~focused,'All matchups',BLUE,5),(chosen&~focused,'Selected',ORANGE,8),(focused,'Focused station',PINK,9)]:
        h=q[mask]
        fig.add_trace(go.Scattergl(x=h.reference,y=h.satellite,mode='markers',name=label,
            customdata=h[['uid','station']].to_numpy(),text=h.station_label if 'station_label' in h else h.station,marker=dict(color=color,size=size,opacity=.75),
            selected=dict(marker=dict(opacity=1)),unselected=dict(marker=dict(opacity=.75)),
            hovertemplate='%{text}<br>AERONET %{x:.4f}<br>Retrieval %{y:.4f}<extra></extra>'))
    if len(q):
        lo=min(q.reference.min(),q.satellite.min()); hi=max(q.reference.max(),q.satellite.max())
        fig.add_trace(go.Scatter(x=[lo,hi],y=[lo,hi],mode='lines',line=dict(color='gray',dash='dash'),name='1:1',hoverinfo='skip'))
    style(fig,560,'Retrieval versus AERONET',dict(l=65,r=30,t=65,b=65))
    fig.update_layout(xaxis_title='AERONET',yaxis_title='FastMAPOL',dragmode='lasso',clickmode='event+select',
                      legend=dict(orientation='h',y=1.02,yanchor='bottom',font=dict(size=15)),uirevision='scatter-log' if log else 'scatter-linear')
    fig.update_xaxes(type='log' if log else 'linear'); fig.update_yaxes(type='log' if log else 'linear',scaleanchor='x',scaleratio=1)
    if axis_range is not None:
        lo,hi=axis_range
        if not log or lo>0:
            bounds=[math.log10(lo),math.log10(hi)] if log else [lo,hi]
            fig.update_xaxes(range=bounds); fig.update_yaxes(range=bounds)
            fig.update_layout(uirevision=f'scatter-{log}-{lo}-{hi}')
    return fig


def series(d,x,fields,title,zero=False,matchup_ids=False):
    fig=go.Figure()
    for key,label,color in fields:
        extra=dict(customdata=d[['uid','station']].to_numpy()) if matchup_ids else {}
        fig.add_trace(go.Scatter(x=d[x],y=d[key],mode='lines+markers',name=label,
                                line=dict(color=color),connectgaps=False,**extra))
    if matchup_ids:
        fig.update_layout(clickmode='event+select',dragmode='select')
    if zero: fig.add_hline(y=0,line_dash='dash',line_color='gray')
    style(fig,340,title,dict(l=65,r=24,t=60,b=55))
    fig.update_layout(legend=dict(orientation='h',font=dict(size=15)),xaxis_title='Minimum coverage (%)' if x=='threshold' else 'UTC')
    return fig
