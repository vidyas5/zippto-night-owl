# Zippto Night Owl report

## M1 Data quality
| Issue | Rows | Fix |
|---|---|---|
| UTC stamps (`legacy_pos`, ending Z) | 102,224 raw | +5:30 to IST |
| City spellings (13 variants) | 102,359 raw | mapped to 4 cities |
| Duplicate (order_id, status) | 3,702 removed (1,133 exact copies, 2,569 differing in format) | keep one, app row first |
| Test orders (C_TEST_QA, ₹1) | 900 after dedup (917 raw) | dropped |
| Cancelled | 8,661 | dropped |
| Refund rows (`-R` suffix, negative) | 10,005 orders | suffix stripped, joined to parent; night/day follows the parent order |

Rows: 340,249 raw → 336,547 deduplicated → 316,981 delivered.

## M2 Unit economics
Margin = 22% × (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost. Store cost: ₹2,300 × 16 stores × 56 nights = ₹20.6 lakh, spread within each store-week. Night orders are **not** margin-positive.
Refunds are left out of margin, following the question definition; `cm_after_refund` shows the stricter view.
```
 night        gmv      disc       fee      goods     rider     store         cm  before_store  after_refund         total      n
 False 575.300771 11.726497 15.000000 123.986340 34.812062  0.000000  97.174278     97.174278     86.759044  1.403031e+07 144383
  True 475.075972 10.840028 11.577719 102.131908 58.000000 70.231401 -21.521775     48.709627    -34.437914 -6.315134e+05  29343


   band      city     n    cm  cm_after_refund
a 00-04 Bengaluru 10070  -1.8            -15.1
a 00-04  Gurugram  5239 -50.7            -63.5
a 00-04 Hyderabad  5061 -52.1            -63.6
a 00-04    Mumbai  8973  -9.4            -22.7
b 04-10 Bengaluru  4866  98.0             87.0
b 04-10  Gurugram  2571  97.8             85.3
b 04-10 Hyderabad  2635  97.4             87.6
b 04-10    Mumbai  4457  97.4             86.5
c 10-16 Bengaluru 15604  98.9             88.4
c 10-16  Gurugram  8321  98.8             87.9
c 10-16 Hyderabad  8323  97.5             86.6
c 10-16    Mumbai 14272  98.3             87.5
d 16-20 Bengaluru 14848  97.0             86.2
d 16-20  Gurugram  7915  98.3             88.6
d 16-20 Hyderabad  7749  97.9             88.0
d 16-20    Mumbai 13445  97.3             87.4
e 20-24 Bengaluru 13361  94.4             84.4
e 20-24  Gurugram  6963  95.4             85.7
e 20-24 Hyderabad  6874  95.7             86.1
e 20-24    Mumbai 12179  95.5             84.7

```

## M3 Answers
| # | Answer |
|---|---|
| 1 | 316,981 |
| 2 | Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853 |
| 3 | 16.89% |
| 4 | Night ₹475.08; day ₹575.30 |
| 5 | Night 80.31%; day 66.58% |
| 6 | Night −₹21.52; day ₹97.17 |
| 7 | Hyderabad (−₹52.14) |
| 8 | 85.72% |
| 9 | Night 2.719%; day 1.810% |
| 10 | 3,702 |
| 11 | 102,224 |
| 12 | Free 0.7467; control 0.6501; lift 14.85% |

Queries (table `o` is built by `clean.sql`; Q10 and Q11 use the raw and staging tables):
```python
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
```

## M4 Experiment
Group sizes pass a ratio check (p=0.34) and city balance (p=0.49). Pre-period orders and GMV are balanced. **Signup tenure is not** (free users 3 days newer, p=0.009): small, but not adjusted for here.
Unit: assigned user. Welch 95% intervals. Margin metrics include delivery fees and refunds, and exclude fixed store cost.

| metric     |      free |   control |     diff |       lo |       hi |   lift_pct |      p |
|:-----------|----------:|----------:|---------:|---------:|---------:|-----------:|-------:|
| tenure     |  253.617  |  256.569  |  -2.9516 |  -5.1614 |  -0.7419 |    -1.1504 | 0.0088 |
| pre_orders |    3.4076 |    3.4141 |  -0.0065 |  -0.0648 |   0.0517 |    -0.1918 | 0.8257 |
| pre_gmv    | 1961.78   | 1972.91   | -11.1312 | -46.1879 |  23.9255 |    -0.5642 | 0.5337 |
| conv       |    0.2153 |    0.2118 |   0.0035 |  -0.0043 |   0.0114 |     1.6675 | 0.3773 |
| night_n    |    0.7467 |    0.6501 |   0.0966 |   0.067  |   0.1262 |    14.855  | 0      |
| aov        |  473.893  |  474.338  |  -0.445  |  -6.4473 |   5.5572 |    -0.0938 | 0.8845 |
| night_cm   |   18.2165 |   31.8609 | -13.6443 | -15.3838 | -11.9049 |   -42.8247 | 0      |
| day_n      |    3.4539 |    3.4213 |   0.0326 |  -0.026  |   0.0912 |     0.9537 | 0.2752 |
| all_cm     |  318.892  |  327.664  |  -8.7727 | -15.0165 |  -2.5289 |    -2.6773 | 0.0059 |

Weekly lift (novelty check):
```
 wk     free      ctl      lift
  9 0.108399 0.079370 36.573467
 10 0.100341 0.078892 27.188181
 11 0.095364 0.085111 12.046574
 12 0.090435 0.079035 14.423409
 13 0.088302 0.080136 10.190613
 14 0.091667 0.081475 12.509288
 15 0.087970 0.081858  7.466850
 16 0.084226 0.084250 -0.028864

```
The lift fades to zero, so the 8-week average overstates the lasting effect. The p-values are not corrected for multiple tests.

## Bonus
Day orders: night adopters went 0.432 → 0.430 a week, others 0.425 → 0.430. Adopters are self-selected, so the randomised day-order comparison above is the stronger evidence.
4-week night forecast (weekday mean of last 28 days, `data/night_forecast_4w.csv`): about 3,570 orders a week; 1-week holdout error 3.0%. It assumes no further change in fees or trend.

## M7 AI judgment
AI (Claude) profiled the data and wrote the SQL, statistics, dashboard and drafts.
Checks run: row reconciliation (340,249 − 3,702 − 900 − 8,661 − 10,005 = 316,981); no refund without a parent; 128 store-weeks × ₹16,100 = ₹20.6 lakh store cost.
One error: an AI-written helper replaced every letter “O” in a query with a file path, which corrupted `FROM`. The SQL parser rejected it and the placeholder was renamed.
