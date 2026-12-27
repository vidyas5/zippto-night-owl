CREATE TABLE raw AS SELECT * FROM read_csv('{SRC}/orders.csv', types={'created_at':'VARCHAR'});
CREATE TABLE typed AS SELECT * REPLACE (
 CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'blr' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
 WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram' ELSE 'Hyderabad' END AS city),
 CASE WHEN created_at LIKE '%Z' THEN replace(rtrim(created_at,'Z'),'T',' ')::TIMESTAMP + INTERVAL 330 MINUTE ELSE created_at::TIMESTAMP END AS ts,
 regexp_replace(order_id,'-R$','') AS oid FROM raw;
CREATE TABLE dedup AS SELECT * FROM typed QUALIFY row_number() OVER (PARTITION BY order_id,status ORDER BY source_system)=1;
CREATE TABLE refunds AS SELECT oid, -sum(gmv) refund FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
CREATE TABLE o AS
WITH b AS (SELECT d.oid order_id, customer_id, store_id, city, ts, gmv, discount, delivery_fee, promised_minutes, delivered_minutes,
  coalesce(refund,0) refund, hour(ts) hr, hour(ts)<4 night, ts>=TIMESTAMP '2026-09-28' launched,
  date_diff('day',DATE '2026-08-03',ts::DATE)//7+1 wk
 FROM dedup d LEFT JOIN refunds r ON r.oid=d.oid WHERE status='DELIVERED' AND NOT is_test),
c AS (SELECT b.*, rc.rider_cost_per_order rider, e.experiment_group grp,
 CASE WHEN night AND launched THEN 2300.0*7/count(*) OVER (PARTITION BY store_id,wk,night) ELSE 0 END store_cost
 FROM b JOIN read_csv('data/cost_rider_by_hour.csv') rc ON rc.hour=b.hr
 LEFT JOIN read_csv('data/experiment_assignment.csv') e USING(customer_id))
SELECT *, 0.22*(gmv-discount)+delivery_fee-rider-7-store_cost AS cm FROM c;
