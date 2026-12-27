from reportlab.platypus import SimpleDocTemplate as D,Paragraph as P,Spacer
from reportlab.lib.styles import getSampleStyleSheet as S
s=S(); H=lambda t:P(t,s['Heading3']); T=lambda t:P(t,s['BodyText'])
memo=[P('CFO memo: Night Owl',s['Title']),H('Decision'),
T('End free night delivery and charge Rs 25. Keep nights in Bengaluru and Mumbai. Pause Gurugram and Hyderabad (or trial 2 stores instead of 4 in each). Review in 6 weeks.'),H('Evidence'),
T('1. Night contribution is Rs -21.5 per order against Rs +97.2 by day, a loss of Rs 6.3 lakh in 8 weeks (about Rs 79,000 a week), before refunds. Before night store cost it is Rs +48.7.'),
T('2. At the Rs 25 fee (control group), Bengaluru earns Rs +10.6 and Mumbai Rs +4.4 per night order; Gurugram Rs -37.4 and Hyderabad Rs -38.7. They run about 23 orders per store-night against a breakeven near 37.'),
T('3. Free delivery raised night orders per user 14.9% at first reading, but the weekly lift fell from 37% (week 9) to 0% (week 16). Night margin per assigned user fell 43%.'),H('Habit claim'),
T('85.7% of night users ordered at night again, but day orders did not move: free 3.45 vs control 3.42 per user (p = 0.28). No sign that nights build daytime habit.'),H('Risks'),
T('After refunds, Bengaluru (Rs -3) and Mumbai (Rs -9) are still slightly negative at Rs 25, so night refunds (2.7% vs 1.8% by day) need fixing. Eight weeks is short. Stores with fewer nights open may not keep all their demand. The fee test compares Rs 0 with Rs 25 only.')]
D('CFO_memo.pdf',topMargin=40,bottomMargin=40).build(memo)
