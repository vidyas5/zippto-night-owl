import duckdb, sys, numpy as np, pandas as pd
from scipy import stats
SRC=sys.argv[1] if len(sys.argv)>1 else 'raw'
db=duckdb.connect()
db.execute(open('clean.sql').read().replace('{SRC}',SRC))
q=lambda s:db.sql(s).df()
def show(t,s): print(f'\n## {t}\n'+q(s).to_string(index=False))
L="FROM o WHERE launched"
Q={
1:"SELECT count(*) n FROM o",
2:f"SELECT city, round(sum(gmv-refund)) net_gmv {L} GROUP BY 1 ORDER BY 2 DESC",
3:f"SELECT round(100*avg(night::INT),2) night_pct {L}",
4:f"SELECT night, round(avg(gmv),2) aov {L} GROUP BY 1",
5:f"SELECT night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) ontime {L} GROUP BY 1",
6:f"SELECT night, round(avg(cm),2) cm_per_order {L} GROUP BY 1",
7:f"SELECT city, round(avg(cm),2) cm {L} AND night GROUP BY 1 ORDER BY 2",
8:f"SELECT round(100*avg((n>=2)::INT),2) repeat_pct FROM (SELECT customer_id,count(*) n {L} AND night GROUP BY 1)",
9:f"SELECT night, round(100*sum(refund)/sum(gmv),3) refund_pct {L} GROUP BY 1",
10:"SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) removed",
11:"SELECT count(*) n FROM raw WHERE created_at LIKE '%Z'",
12:"""WITH a AS (SELECT experiment_group g, count(*) users FROM read_csv('data/experiment_assignment.csv') GROUP BY 1),
 n AS (SELECT grp g, count(*) orders FROM o WHERE launched AND night GROUP BY 1)
 SELECT g, users, orders, round(orders/users,4) per_user, round(100*(orders/users/min(orders/users) OVER ()-1),2) lift_pct FROM a JOIN n USING(g)"""}
for k,s in Q.items(): show(f'Q{k}',s)
show('QA counts',"SELECT (SELECT count(*) FROM raw) raw,(SELECT count(*) FROM dedup) dedup,(SELECT count(*) FROM dedup WHERE is_test) test,(SELECT count(*) FROM dedup WHERE status='CANCELLED' AND NOT is_test) cancelled,(SELECT count(*) FROM refunds) refunds,(SELECT count(*) FROM refunds WHERE oid NOT IN (SELECT order_id FROM o)) orphan,(SELECT count(*) FROM raw WHERE city NOT IN ('Mumbai','Bengaluru','Gurugram','Hyderabad')) city_fixed")
show('store check',"SELECT night_enabled,count(*) n FROM read_csv('data/stores.csv') GROUP BY 1")
show('span',"SELECT min(ts),max(ts),count(DISTINCT (store_id,wk)) FILTER(night AND launched) storeweeks FROM o")
show('band x city',f"""SELECT CASE WHEN hr<4 THEN 'a 00-04' WHEN hr<10 THEN 'b 04-10' WHEN hr<16 THEN 'c 10-16' WHEN hr<20 THEN 'd 16-20' ELSE 'e 20-24' END band, city, count(*) n, round(avg(cm),1) cm, round(avg(cm-refund),1) cm_after_refund {L} GROUP BY 1,2 ORDER BY 1,2""")
show('night build',f"SELECT night,avg(gmv) gmv,avg(discount) disc,avg(delivery_fee) fee,avg(0.22*(gmv-discount)) goods,avg(rider) rider,avg(store_cost) store,avg(cm) cm,avg(cm+store_cost) before_store,avg(cm-refund) after_refund,sum(cm) total,count(*) n {L} GROUP BY 1")
# experiment: one row per assigned user
u=q("""SELECT e.customer_id, e.experiment_group g, c.city, date_diff('day',c.signup_date,DATE '2026-09-28') tenure,
 count(*) FILTER(NOT launched) pre_orders, coalesce(sum(gmv) FILTER(NOT launched),0) pre_gmv,
 count(*) FILTER(launched AND night) night_n, count(*) FILTER(launched AND NOT night) day_n, (count(*) FILTER(launched AND night)>0)::INT conv,
 coalesce(sum(cm+store_cost-refund) FILTER(launched AND night),0) night_cm, coalesce(sum(cm+store_cost-refund) FILTER(launched),0) all_cm,
 avg(gmv) FILTER(launched AND night) aov
 FROM read_csv('data/experiment_assignment.csv') e JOIN read_csv('data/customers.csv') c USING(customer_id) LEFT JOIN o USING(customer_id) GROUP BY ALL""")
a,b=u[u.g=='free_delivery'],u[u.g=='control']
print('\nSRM p',stats.binomtest(len(a),len(u)).pvalue,'city p',stats.chi2_contingency(pd.crosstab(u.g,u.city))[1])
def eff(m):
    x,y=a[m].dropna(),b[m].dropna(); d=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
    return [m,x.mean(),y.mean(),d,d-1.96*se,d+1.96*se,100*d/y.mean(),stats.ttest_ind(x,y,equal_var=False).pvalue]
E=pd.DataFrame([eff(m) for m in ['tenure','pre_orders','pre_gmv','conv','night_n','aov','night_cm','day_n','all_cm']],columns='metric free control diff lo hi lift_pct p'.split())
print(E.to_string(index=False))
show('weekly lift',"""WITH w AS (SELECT wk,grp,count(*) n FROM o WHERE launched AND night GROUP BY 1,2), s AS (SELECT experiment_group grp,count(*) u FROM read_csv('data/experiment_assignment.csv') GROUP BY 1)
 SELECT wk, max(n/u) FILTER(grp='free_delivery') free, max(n/u) FILTER(grp='control') ctl, 100*(free/ctl-1) lift FROM w JOIN s USING(grp) GROUP BY 1 ORDER BY 1""")
show('fees',"SELECT grp,night,launched,delivery_fee,count(*) n FROM o GROUP BY ALL ORDER BY ALL")
# bonus: day habit (difference-in-differences) and forecast
u['user']=np.where(u.night_n>0,'night user','other')
h=u.groupby('user')[['pre_orders','day_n']].mean()/8; print('\nweekly day orders pre vs post\n',h)
d=q("SELECT ts::DATE d, count(*) n FROM o WHERE launched AND night GROUP BY 1 ORDER BY 1"); d['dow']=pd.to_datetime(d.d).dt.dayofweek
f=lambda t:t.tail(28).groupby('dow').n.mean()
tr,te=d[:-7],d[-7:]; print('backtest MAPE',100*np.mean(abs(te.n-te.dow.map(f(tr)))/te.n))
fut=pd.DataFrame({'d':pd.date_range(pd.to_datetime(d.d.max())+pd.Timedelta(days=1),periods=28)}); fut['forecast']=fut.d.dt.dayofweek.map(f(d)).round()
fut.to_csv('data/night_forecast_4w.csv',index=False); print('weekly forecast',fut.forecast.sum()/4,'last week',te.n.sum())
db.sql("COPY o TO 'data/orders_clean.parquet'"); E.round(4).to_csv('data/experiment_results.csv',index=False)
