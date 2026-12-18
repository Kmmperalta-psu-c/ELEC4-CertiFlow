"""Original topic badges, not official institutional logos."""
from database.seminar_names import SEMINAR_NAMES
BADGES=[('PY','#3776AB','#FFD343'),('WEB','#E34F26','#F7DF1E'),('SEC','#23395D','#40C9A2'),('AI','#6941C6','#C4B5FD'),('SQL','#00758F','#F29111'),('CLD','#1677B8','#A9DFFF'),('APP','#31834A','#B6E388'),('NET','#245B78','#62D2DC'),('UX','#9B397C','#F4A7D3'),('DEV','#34495E','#83C5BE'),('DATA','#176B87','#F9C74F'),('DF','#344054','#F79009'),('IOT','#126B64','#70D6B5'),('GIT','#D34B32','#FFD0B5'),('API','#4059AD','#A8C7FA'),('PM','#795548','#E8C39E'),('INNO','#6842A0','#F9D65C'),('PRIV','#205C49','#A7D7C5'),('QA','#33691E','#C5E1A5'),('BIZ','#854D0E','#FDE68A')]
def badge(title):
    t=str(title).lower()
    for name,b in zip(SEMINAR_NAMES,BADGES):
        if t==name.lower():return b
    for key,i in [('python',0),('web',1),('cybersecurity',2),('machine learning',3),('sql',4),('cloud',5),('mobile',6),('network',7),('ui/ux',8),('software engineering',9),('analytics',10),('forensics',11),('iot',12),('github',13),('api',14),('project management',15),('innovation',16),('privacy',17),('testing',18),('entrepreneurship',19)]:
        if key in t:return BADGES[i]
    return ('SEM','#34495E','#C5A36A')
def draw_badge(c,title,x,y):
    from reportlab.lib.colors import HexColor
    label,a,b=badge(title)
    c.setFillColor(HexColor(a));c.roundRect(x-27,y-21,54,42,9,fill=1,stroke=0)
    c.setFillColor(HexColor(b));c.roundRect(x-20,y+11,40,5,2,fill=1,stroke=0)
    c.setFillColor(HexColor('#FFFFFF'));c.setFont('Helvetica-Bold',15);c.drawCentredString(x,y-7,label)
def svg_badge(title,x,y):
    label,a,b=badge(title)
    return f'<rect x="{x-27}" y="{y-21}" width="54" height="42" rx="9" fill="{a}"/><rect x="{x-20}" y="{y-16}" width="40" height="5" rx="2" fill="{b}"/><text x="{x}" y="{y+7}" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="bold" fill="white">{label}</text>'
