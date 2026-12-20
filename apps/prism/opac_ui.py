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
    with st.expander("OPAC aerosol types — spectral RI fitting", expanded=False):
        st.caption("Independent fitting playground. These sliders do not change the main Mie calculations. Native OPAC 4.0b component data, not retrieved atmospheric mixtures.")
        st.markdown("[Original OPAC 4.0b archive]("+URL+")")
        upload=st.file_uploader("Optional local OPAC ZIP archive",type=["zip"],key="opac_zip")
        if st.button("Load OPAC reference data",key="opac_load"):
            st.session_state["opac_enabled"]=True
        if upload is None and not st.session_state.get("opac_enabled"):
            st.info("Load the public archive on demand, or upload the original opac_40b.zip.")
            return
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
        sel=st.multiselect("Aerosol components",comps,default=[c for c in ("minn","mian","micn") if c in comps] or comps[:1],
                           format_func=lambda c:labels[c],key="opac_components")
        if not sel:return
        rhs=sorted(data.loc[data.component.isin(sel),"RH"].unique())
        rh=st.selectbox("Relative humidity (%)",rhs,index=rhs.index(0.) if 0. in rhs else 0,key="opac_rh")
        d=data[data.component.isin(sel)&data.RH.eq(rh)]
        missing=set(sel)-set(d.component)
        if missing:st.caption("No table at selected RH: "+", ".join(labels[c] for c in sorted(missing)))
        lo,hi=st.slider("Fit / display wavelength interval (nm)",300,2500,(355,2250),5,key="opac_wl")
        d=d[d.wavelength_nm.between(lo,hi)]
        if d.empty:
            st.info("No native samples in this interval.")
            return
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
            label=labels[g.component.iloc[0]]+" · RH "+str(rh)+"%"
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
