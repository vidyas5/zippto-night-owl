import re, textwrap
exec(open('report.py').read().split("D('CFO_memo.pdf'")[0])
from reportlab.platypus import Preformatted, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont('M','/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'))
code=s['Code']; code.fontName='M'; code.fontSize=6.5; code.leading=8; code.leftIndent=0
body=[PageBreak()]; buf=[]
def flush():
    if buf: body.append(Preformatted('\n'.join(x for l in buf for x in (textwrap.wrap(l,125,subsequent_indent='    ',drop_whitespace=False) or [''])),code)); buf.clear()
for l in open('REPORT.md',encoding='utf-8'):
    l=l.rstrip('\n')
    if l.startswith('#'): flush(); body.append(H(l.lstrip('# ')))
    elif l.startswith('```'): flush()
    else: buf.append(l)
flush()
D('Zippto_Report.pdf',topMargin=40,bottomMargin=40,leftMargin=40,rightMargin=40).build(memo+body)
