import streamlit as st, pandas as pd, numpy as np
st.set_page_config(layout='wide',page_title='Zippto Night Owl')
@st.cache_data
def load():
    d=pd.read_parquet('data/orders_clean.parquet')
    d['band']=np.select([d.hr<4,d.hr<10,d.hr<16,d.hr<20],['00-04','04-10','10-16','16-20'],'20-24')
    d['ontime']=d.delivered_minutes<=d.promised_minutes
    return d
d=load(); st.title('Zippto Night Owl')
for col,label in [('city','City'),('band','Hour band (IST)'),('wk','Week'),('grp','Experiment group')]:
    s=st.sidebar.multiselect(label,sorted(d[col].dropna().unique()))
    if s: d=d[d[col].isin(s)]
if d.empty: st.warning('No orders match.'); st.stop()
m=st.columns(6)
for c,(k,v) in zip(m,{'Orders':f'{len(d):,}','GMV':f'₹{d.gmv.sum()/1e7:.2f} cr','AOV':f'₹{d.gmv.mean():.0f}','Margin/order':f'₹{d.cm.mean():.1f}',
 'Repeat rate':f'{(d.customer_id.value_counts()>=2).mean():.1%}','On-time':f'{d.ontime.mean():.1%}'}.items()): c.metric(k,v)
st.caption('Repeat = customers with 2+ orders in the selection. Margin excludes refunds; night store cost is spread over each store-week’s night orders.')
def agg(by): return d.groupby(by).agg(orders=('gmv','size'),gmv=('gmv','sum'),aov=('gmv','mean'),margin_per_order=('cm','mean'),on_time=('ontime','mean'))
w=agg('wk'); a,b=st.columns(2)
for i,k in enumerate(['orders','gmv','aov','margin_per_order']): (a if i%2==0 else b).subheader(k); (a if i%2==0 else b).line_chart(w[k])
st.subheader('Drill down')
by=st.selectbox('Break down by',['city','band','grp','store_id'])
st.dataframe(agg(by).round(2),width='stretch')
pick=st.selectbox(f'Open one {by}',agg(by).index)
st.dataframe(d[d[by]==pick].head(500),width='stretch')
