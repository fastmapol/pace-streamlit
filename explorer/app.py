from pathlib import Path
import os
import numpy as np
import pandas as pd
import streamlit as st
from data import discover,load,screen
from metrics import stats,station_stats,time_groups,temporal
from plots import map_fig,scatter,series,BLUE,ORANGE,PINK
from selection import map_selection,scatter_selection
from imagery.viewer import render_rgb

st.set_page_config(page_title='PACE Validation Explorer',layout='wide')
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('MAPOL_DATA_DIR',str(ROOT/'data')))
@st.cache_data
def cached(path,mtime): return load(path)

def fmt(x): return f'{x:.4f}' if np.isfinite(x) else '—'
def cards(d):
    s=stats(d)
    for c,(label,v) in zip(st.columns(5),[('Matchups',f"{s['n']:,}"),('Sites',s['stations']),('Bias',fmt(s['bias'])),('RMSD',fmt(s['rmsd'])),('R',fmt(s['r']))]): c.metric(label,v)

def plot(fig,key,handler=None,review_mode=None,review_population=None):
    options=dict(key=key,use_container_width=True,theme=None,
                 config=dict(displaylogo=False,scrollZoom=True))
    if handler is not None:
        widget_key=f'{key}_{st.session_state.chart_epoch}'
        def callback():
            focus,ids=handler(st.session_state.get(widget_key,{}))
            if focus is not None: st.session_state.pending_focus=focus
            if ids is not None: st.session_state.pending_chosen=ids
            if review_mode and (focus is not None or ids is not None):
                # A map point represents a station, not an individual matchup.
                # A scatter/time-series point carries an exact row UID.
                review_ids = ids or []
                if review_mode == 'map' and review_population is not None:
                    if focus:
                        review_ids = review_population.loc[review_population.station.eq(focus),'uid'].tolist()
                    elif ids:
                        review_ids = review_population.loc[review_population.uid.isin(ids),'uid'].tolist()
                st.session_state.rgb_review_ids = review_ids
                st.session_state.rgb_uid = review_ids[0] if len(review_ids)==1 else None
                st.session_state.rgb_reset_scope = True
        options.update(key=widget_key,on_select=callback,selection_mode=('points','box','lasso'))
    return st.plotly_chart(fig,**options)

def limit(g,metric):
    if metric=='bias':
        m=max(.001,float(g.bias.abs().quantile(.98))); return -m,m
    if metric in ['reference','satellite']: return 0,max(.001,float(pd.concat([g.reference,g.satellite]).quantile(.98)))
    return 0,max(.001,float(g[metric].quantile(.98)))

st.title('PACE Validation Explorer')
st.caption('PACE polarimeter product validation and scientific exploration')
st.info('All results are preliminary and subject to revision.')
files=discover(DATA)
if not files:
    st.info('No internal datasets found. Place compact matchup CSV files in explorer/data/ or set MAPOL_DATA_DIR.'); st.stop()
file=st.sidebar.selectbox('Dataset',files,format_func=lambda p:p.stem.replace('_matchups',''))
dataset_identity=(str(file),file.stat().st_mtime_ns)
d=cached(*dataset_identity)
if d.empty: st.warning('Dataset has no valid matchups.'); st.stop()
if st.session_state.get('dataset')!=dataset_identity:
    for k in ['focus','chosen','pending_focus','pending_chosen','last_events','dates','surfaces','coverage','frame','time_mode','station_search','rgb_review_ids','rgb_uid','rgb_choice','rgb_scope','rgb_reset_scope']:
        st.session_state.pop(k,None)
    st.session_state.dataset=dataset_identity
    st.session_state.chart_epoch=st.session_state.get('chart_epoch',0)+1
ss=st.session_state
ss.setdefault('focus',''); ss.setdefault('chosen',[]); ss.setdefault('last_events',{}); ss.setdefault('chart_epoch',0)
if 'pending_focus' in ss: ss.focus=ss.pop('pending_focus'); ss.station_search=ss.focus
if 'pending_chosen' in ss: ss.chosen=ss.pop('pending_chosen')
surfaces=st.sidebar.multiselect('Surface',sorted(d.surface.unique()),default=sorted(d.surface.unique()),key='surfaces')
dates=st.sidebar.date_input('UTC date range',(d.time.min().date(),d.time.max().date()),min_value=d.time.min().date(),max_value=d.time.max().date(),key='dates')
has_coverage=d.coverage.notna().any()
coverage=st.sidebar.slider('Minimum spatial coverage (%)',0,100,50 if has_coverage else 0,5,key='coverage',disabled=not has_coverage,help='Valid satellite pixels / available pixels within matchup window. Missing coverage is excluded when threshold > 0.')
rules=[]
with st.sidebar.expander('Advanced screening'):
    for key,label in [('n_pixels','Minimum valid pixels'),('n_reference','Minimum reference observations'),('reference_aod550','Minimum reference AOD'),('nv_ref','Minimum REF observations'),('nv_dolp','Minimum DoLP observations')]:
        if key in d and d[key].notna().any():
            if key=='reference_aod550':
                v=st.number_input(label,min_value=0.,value=0.,step=.01,format='%.3f',key='rule_'+key)
            else:
                v=st.number_input(label,min_value=0,value=0,step=1,key='rule_'+key)
            if v>0: rules.append((key,v,None))
    if 'chi2' in d and d.chi2.notna().any() and st.checkbox('Screen chi-square'):
        rules.append(('chi2',0,st.number_input('Maximum chi-square',min_value=0.,value=3.)))
if len(dates)!=2: st.info('Choose both dates.'); st.stop()
precoverage=screen(d,surfaces,dates,0,rules)
q=screen(d,surfaces,dates,coverage,rules)
st.sidebar.caption(f'{len(q):,} of {len(d):,} supplied matchups retained ({100*len(q)/len(d):.1f}%).')
if q.empty: st.warning('No matchups remain. Relax screening.'); st.stop()
options=['']+sorted(d.station.unique())
if ss.focus not in options: ss.focus=''
if ss.get('station_search') not in options: ss.station_search=ss.focus
def reset_rgb_focus():
    ss.rgb_review_ids=[]; ss.rgb_uid=None; ss.rgb_reset_scope=True
focus=st.sidebar.selectbox('Find AERONET station',options,format_func=lambda x:x or 'All stations',
                           key='station_search',on_change=reset_rgb_focus)
ss.focus=focus
if st.sidebar.button('Clear focus'):
    ss.pending_focus=''; reset_rgb_focus(); ss.chart_epoch+=1; st.rerun()
if st.sidebar.button('Clear point selection'):
    ss.chosen=[]; reset_rgb_focus(); ss.chart_epoch+=1; st.rerun()
min_n=st.sidebar.number_input('Minimum map/ranking matchups',min_value=1,value=1)
g=station_stats(q); eligible=g[g.n>=min_n].copy()
rank=st.sidebar.selectbox('Highlight stations',['None','Highest RMSD','Lowest RMSD','Largest absolute bias'])
percent=st.sidebar.slider('Ranked station percentage',0,100,10,5,disabled=rank=='None')
ranked=[]
if rank!='None' and percent:
    order=eligible.assign(abs_bias=eligible.bias.abs()).sort_values('abs_bias' if rank=='Largest absolute bias' else 'rmsd',ascending=rank=='Lowest RMSD')
    ranked=order.head(int(np.ceil(len(order)*percent/100))).station.tolist()
selected=q[q.uid.isin(ss.chosen)|q.station.isin(ranked)]
selected_stations=selected.station.unique().tolist()
visible_map=g[(g.n>=min_n)|g.station.eq(focus)|g.station.isin(selected_stations)]
with st.sidebar.expander('About & contact'):
    st.markdown('**Developer and maintainer:** Meng Gao  \n**Contact:** [meng.gao@nasa.gov](mailto:meng.gao@nasa.gov)')
    st.markdown('This work is supported by the NASA PACE Team to facilitate PACE polarimeter product validation and scientific exploration.')
    st.markdown('[NASA PACE](https://pace.gsfc.nasa.gov/) · [AERONET](https://aeronet.gsfc.nasa.gov/) · [GitHub](https://github.com/kiwiriver/pace-streamlit)')
page=st.radio('View',['Overview','Temporal','Station'],horizontal=True,label_visibility='collapsed')
cards(q)
if page=='Overview':
    cols=2 if st.radio('Map layout',['Full width','2 × 2'],horizontal=True)=='2 × 2' else 1
    for i,metric in enumerate(['reference','satellite','bias','rmsd']):
        fig=map_fig(visible_map,metric,focus,selected_stations,limit(g,metric),full_width=cols==1)
        if cols==1:
            plot(fig,'map_'+metric,lambda event: map_selection(event,q),review_mode='map')
        else:
            if i%cols==0: cells=st.columns(cols)
            with cells[i%cols]:
                plot(fig,'map_'+metric,lambda event: map_selection(event,q),review_mode='map')
    st.caption('Click a map station or scatter point to focus its site. Use box/lasso selection on either chart to highlight matchups. Magenta = focused station; orange = selected or ranked matchups.')
    log=st.toggle('Log–log scatter',value=True)
    if log:
        omitted=int(((q.reference<=0)|(q.satellite<=0)).sum())
        if omitted: st.caption(f'{omitted:,} nonpositive matchups are omitted from the logarithmic scatter only.')
    left,right=st.columns([1,1])
    with left:
        plot(scatter(q,focus,selected.uid.tolist(),log),'scatter',
             lambda event: scatter_selection(event,q),review_mode='matchup')
    with right:
        render_rgb(q,focus,selected)
    if focus:
        st.subheader('Focused station: '+focus); cards(q[q.station==focus])
    if len(selected): st.subheader('Highlighted matchups'); cards(selected)
    with st.expander('Coverage sensitivity'):
        if precoverage.coverage.notna().any():
            sweep=pd.DataFrame([dict(threshold=x,**stats(precoverage if x==0 else precoverage[precoverage.coverage.ge(x)])) for x in range(0,101,5)])
            sweep['retained_percent']=100*sweep.n/len(precoverage)
            plot(series(sweep,'threshold',[('bias','Bias',BLUE),('rmsd','RMSD',ORANGE)],'Error vs minimum coverage',True),'coverage_error')
            plot(series(sweep,'threshold',[('retained_percent','Retained (%)',BLUE)],'Matchups retained'),'coverage_retained')
            st.caption('Coverage threshold in percent; other screening rules held fixed. Zero retains missing coverage.')
        else: st.info('Coverage unavailable in this dataset.')
    st.subheader('Station ranking')
    table=eligible.drop(columns='stations').sort_values('rmsd',ascending=False)
    ev=st.dataframe(table,hide_index=True,use_container_width=True,on_select='rerun',selection_mode='single-row',key='ranking')
    rows=ev.selection.rows; sig=repr(rows)
    if rows and rows[0]<len(table) and ss.last_events.get('ranking')!=sig:
        ss.last_events['ranking']=sig; ss.pending_focus=str(table.iloc[rows[0]].station); reset_rgb_focus(); st.rerun()
    st.download_button('Download filtered matchups',q.drop(columns='uid').to_csv(index=False),'filtered_matchups.csv','text/csv')
elif page=='Temporal':
    kind=st.selectbox('Time bins',['Daily','Weekly','Monthly','Yearly'],key='time_mode')
    b=time_groups(q,kind); t=temporal(b); bins=t.bin.tolist()
    metric=st.selectbox('Map quantity',['bias','reference','satellite','rmsd'])
    if len(bins)>1: frame=st.select_slider('Time bin',options=bins,format_func=lambda x:x.strftime('%Y-%m-%d'),key='frame_'+kind)
    else: frame=bins[0]; st.caption('Only one time bin: '+frame.strftime('%Y-%m-%d'))
    h=station_stats(b[b.bin==frame]); h=h[(h.n>=min_n)|h.station.eq(focus)|h.station.isin(selected_stations)]
    bin_rows=b[b.bin==frame]
    plot(map_fig(h,metric,focus,selected_stations,limit(g,metric),full_width=True),
         'temporal_map',lambda event: map_selection(event,q),review_mode='map',review_population=bin_rows)
    render_rgb(q,focus,selected)
    plot(series(t,'bin',[('reference','AERONET',BLUE),('satellite','FastMAPOL',ORANGE)],'Temporal mean'),'time_mean')
    plot(series(t,'bin',[('bias','Bias',BLUE),('rmsd','RMSD',ORANGE)],'Error statistics',True),'time_error')
    plot(series(t,'bin',[('n','Matchups',BLUE),('stations','Stations',ORANGE)],'Sampling'),'time_n')
    st.caption('Matchup-weighted means. Changing spatial sampling can affect apparent temporal trends. Map colors are fixed across time bins.')
else:
    if not focus:
        st.info('Search an AERONET station in the sidebar or select one on the overview map.')
    else:
        h=q[q.station==focus].sort_values('time')
        st.subheader(focus)
        st.markdown('[Access reference observations at the AERONET website](https://aeronet.gsfc.nasa.gov/)')
        if h.empty:
            st.info('No matchups for this station under current screening.')
        else:
            r=station_stats(h).iloc[0]; st.caption(f"Latitude {r.latitude:.4f}°, longitude {r.longitude:.4f}°")
            cards(h)
            def site_selection(event):
                _, ids=scatter_selection(event,h)
                return (focus,ids) if ids is not None else (None,None)
            left,right=st.columns([1,1])
            with left:
                plot(series(h,'time',[('reference','AERONET',BLUE),('satellite','FastMAPOL',ORANGE)],
                            'Matched AERONET and retrieval time series',matchup_ids=True),
                     'site_mean',site_selection,review_mode='matchup')
                plot(series(h,'time',[('error','Retrieval − AERONET',PINK)],
                            'Signed matchup difference',True,matchup_ids=True),
                     'site_error',site_selection,review_mode='matchup')
            with right:
                render_rgb(q,focus,selected)
            st.caption('Only collocated AERONET observations in the supplied matchup dataset are shown, not the full AERONET record.')
            table_key=f'site_matchups_{ss.chart_epoch}_{focus}'
            def select_matchup_row():
                event=ss.get(table_key,{})
                rows=event.get('selection',{}).get('rows',[])
                if rows and 0<=rows[0]<len(h):
                    uid=str(h.iloc[rows[0]].uid)
                    ss.rgb_review_ids=[uid]; ss.rgb_uid=uid; ss.rgb_reset_scope=True
            st.dataframe(h[['time','surface','reference','satellite','error','coverage']],
                         hide_index=True,use_container_width=True,key=table_key,
                         on_select=select_matchup_row,selection_mode='single-row')
            st.download_button('Download station matchups',h.drop(columns='uid').to_csv(index=False),'station_matchups.csv','text/csv')

# Public attribution shared by all analysis views.
st.divider()
st.markdown('**PACE Validation Explorer** · Developed and maintained by Meng Gao')
st.markdown('This work is supported by the NASA PACE Team for PACE polarimeter product validation and scientific exploration.')
st.markdown('We gratefully acknowledge the AERONET team, site principal investigators, instrument operators and supporting staff for maintaining the global observation network, calibrating instruments and providing aerosol measurements. Geographical boundaries are provided by Natural Earth.')
st.markdown('**All results are preliminary and subject to revision.**')
st.markdown('[NASA PACE](https://pace.gsfc.nasa.gov/) · [AERONET](https://aeronet.gsfc.nasa.gov/) · [FastMAPOL documentation](https://fastmapol.github.io/mapol-doc/) · [GitHub](https://github.com/kiwiriver/pace-streamlit) · [Contact](mailto:meng.gao@nasa.gov)')
