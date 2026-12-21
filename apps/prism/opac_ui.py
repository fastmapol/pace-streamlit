"""Optional independent OPAC model-fitting playground."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from opac_reference import URL, parse_archive, download_archive, model, fit_metrics, fit_parameters

@st.cache_data(show_spinner=False)
def load_reference(raw):
    return parse_archive(raw)

@st.cache_data(show_spinner=False)
def fetch_reference():
    return download_archive()

def render_opac():
    st.subheader("OPAC reference spectra and spectral models")
    st.caption("Native OPAC 4.0b component data, not retrieved atmospheric mixtures. Fit each material independently, then explore a manual model. These controls do not change the scattering experiment.")
    st.latex(r"m_r(\lambda)=m_{r,550}+c_r[(550/\lambda)^2-1],\quad m_i(\lambda)=m_{i,550}(550/\lambda)^\beta")
    st.markdown("[Original OPAC 4.0b archive]("+URL+")")
    upload=st.file_uploader("Optional local OPAC ZIP archive",type=["zip"],key="opac_zip")
    try:
        with st.spinner("Reading OPAC reference spectra…"):
            raw=upload.getvalue() if upload is not None else fetch_reference()
            data,errors,sha=load_reference(raw)
    except Exception as exc:
        st.warning(f"OPAC unavailable: {exc}. Try uploading the original ZIP.")
        return
    st.caption(f"Archive SHA256: {sha[:16]}… · {data.dataset_id.nunique()} parsed spectra")
    if errors:
        st.warning(f"{len(errors)} source tables could not be parsed.")
        st.text("\n".join(errors[:10]))
    comps=sorted(data.component.unique(),key=lambda c:data.loc[data.component==c,"material"].iloc[0])
    labels={c:data.loc[data.component==c,"material"].iloc[0] for c in comps}
    sel=st.multiselect("Aerosol components",comps,default=comps,
                       format_func=lambda c:labels[c],key="opac_components")
    if not sel:return
    rhs=sorted(data.loc[data.component.isin(sel),"RH"].unique())
    rh=st.selectbox("Relative humidity (%)",["All", *rhs],key="opac_rh")
    d=data[data.component.isin(sel)]
    if rh!="All":
        d=d[d.RH.eq(rh)]
    missing=set(sel)-set(d.component)
    if missing:st.caption("No table at selected RH: "+", ".join(labels[c] for c in sorted(missing)))
    lo,hi=st.slider("Fit / display wavelength interval (nm)",300,2500,(355,2250),5,key="opac_wl")
    d=d[d.wavelength_nm.between(lo,hi)]
    if d.empty:
        st.info("No native samples in this interval.")
        return
    st.subheader("Independent best fits")
    logfit=st.checkbox("Logarithmic imaginary RI",True,key="opac_best_log")
    show=st.checkbox("Show individual fitted curves",True,key="opac_best_show")
    fig=make_subplots(rows=1,cols=2,subplot_titles=["Real RI — Cauchy","Imaginary RI — power law"])
    rows=[]
    palette=["#2878b5","#e07a28","#249578","#9a62bd","#b63c57","#847135","#447e99","#686868","#d89f35"]
    for i,(name,g) in enumerate(d.groupby("dataset_id")):
        g=g.sort_values("wavelength_nm")
        if g.wavelength_nm.nunique()<2:
            continue
        p=fit_parameters(g)
        label=f"{g.material.iloc[0]} · RH {g.RH.iloc[0]:g}%"
        color=palette[comps.index(g.component.iloc[0])%len(palette)]
        w=np.geomspace(g.wavelength_nm.min(),g.wavelength_nm.max(),150)
        fitted=model(w,*p)
        for j,k in enumerate(("mr","mi"),1):
            y=g[k].to_numpy()
            v=fitted[j-1]
            if j==2 and logfit:
                y=np.where(y>0,y,np.nan)
                v=np.where(v>0,v,np.nan)
            fig.add_trace(go.Scatter(x=g.wavelength_nm,y=y,name=label,legendgroup=name,showlegend=j==1,mode="markers",marker=dict(color=color,size=5)),row=1,col=j)
            if show:
                fig.add_trace(go.Scatter(x=w,y=v,name=label+" fit",legendgroup=name,showlegend=False,line=dict(color=color,width=1.5)),row=1,col=j)
            fig.update_xaxes(type="log",title_text="Wavelength (nm)",row=1,col=j)
        rows.append(dict(material=label,dataset_id=name,mr550=p[0],mi550=p[1],cr=p[2],beta=p[3],**fit_metrics(g,*p)))
    fig.update_yaxes(type="log" if logfit else "linear",row=1,col=2)
    fig.update_layout(height=550,legend=dict(orientation="h",y=-.25),margin=dict(b=120))
    st.plotly_chart(fig,use_container_width=True)
    table=pd.DataFrame(rows)
    st.dataframe(table,hide_index=True,use_container_width=True)
    st.caption("Markers: native OPAC values; lines: independent fits. Cauchy minimizes squared mr residuals; power law minimizes squared log10(mi) residuals over positive samples. No retrieval bounds imposed. Zero values are not replaced by a floor; fewer than two positive samples do not constrain β.")
    st.download_button("Download best-fit parameters and errors",table.to_csv(index=False),"opac_best_fits.csv","text/csv",key="opac_best_csv")
    st.subheader("Manual model comparison")
    ids=list(d.dataset_id.unique())
    target=st.selectbox("Fit target",ids,format_func=lambda s:labels[d.loc[d.dataset_id==s,"component"].iloc[0]]+" · "+s.split("/")[-1],key="opac_target")
    ref=d[d.dataset_id==target]
    st.caption("Drag the four parameters, or estimate a starting fit to the selected target. The same trial model is compared against all selected types.")
    if st.button("Fit selected type",key="opac_autofit",disabled=len(ref)<2):
        mr,mi,cr,beta=fit_parameters(ref)
        st.session_state.update(opac_mr=float(np.clip(mr,1.0,2.5)),
                                opac_mi=float(np.clip(mi,0.,1.5)),
                                opac_cr=float(np.clip(cr,-.2,.2)),
                                opac_beta=float(np.clip(beta,-8.,8.)))
    a,b=st.columns(2)
    with a:
        mr=st.slider("mr at 550 nm",1.0,2.5,1.45,.001,key="opac_mr")
        cr=st.slider("Cauchy coefficient cr",-.2,.2,.0,.0005,key="opac_cr")
    with b:
        mi=st.number_input("mi at 550 nm",0.,1.5,.01,step=.0001,format="%.7f",key="opac_mi")
        beta=st.slider("Absorption exponent β",-8.,8.,1.,.05,key="opac_beta")
    log=st.checkbox("Logarithmic imaginary RI",True,key="opac_log")
    w=np.unique(np.r_[np.geomspace(lo,hi,240),[550.] if lo<=550<=hi else []])
    m,n=model(w,mr,mi,cr,beta)
    fig=make_subplots(rows=1,cols=2,subplot_titles=["Real RI","Imaginary RI"])
    results=[]
    for i,(name,g) in enumerate(d.groupby("dataset_id")):
        label=labels[g.component.iloc[0]]+" · RH "+str(g.RH.iloc[0])+"%"
        color=["#2878b5","#e07a28","#249578","#9a62bd","#b63c57","#847135","#447e99","#686868","#d89f35"][i%9]
        for col,key in enumerate(("mr","mi"),1):
            y=g[key].where(g[key]>0) if log and key=="mi" else g[key]
            fig.add_trace(go.Scatter(x=g.wavelength_nm,y=y,name=label,legendgroup=name,showlegend=col==1,
                          mode="markers+lines",line=dict(color=color,dash="dot"),marker=dict(size=6)),row=1,col=col)
        results.append(dict(type=label,**fit_metrics(g,mr,mi,cr,beta)))
    for col,y in enumerate((m,np.where(n>0,n,np.nan) if log else n),1):
        fig.add_trace(go.Scatter(x=w,y=y,name="Trial model",legendgroup="trial",showlegend=col==1,
                                 line=dict(color="#444444",width=3)),row=1,col=col)
        fig.update_xaxes(title_text="Wavelength (nm)",type="log",row=1,col=col)
    fig.update_yaxes(type="log" if log else "linear",row=1,col=2)
    fig.update_layout(height=460,legend=dict(orientation="h",y=-.22),margin=dict(b=80))
    st.plotly_chart(fig,use_container_width=True,config={"displaylogo":False})
    st.dataframe(pd.DataFrame(results),hide_index=True,use_container_width=True)
    st.caption("RMSE uses native samples within the selected interval; log10 RMSE uses positive pairs only. Zero absorption is not replaced by a floor. Auto-fit uses linear least squares for mr and log10(mi), with slider-range clipping. Broad exploratory ranges include pure soot and are not retrieval priors.")
    if not (1.33<=mr<=1.65 and 0<=cr<=.03 and 0<=mi<=.08 and -2<=beta<=4):
        st.caption("Trial parameters exceed at least one candidate PRISM training range (real RI 1.33–1.65, cr 0–0.03, mi 0–0.08 fine / 0–0.03 coarse, β −2–4).")
    st.download_button("Download selected native OPAC spectra",d.to_csv(index=False),"opac_selected.csv","text/csv",key="opac_csv")
