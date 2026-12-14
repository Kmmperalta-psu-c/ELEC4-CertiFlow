"""150 seminar theme templates; previews and issued PDFs share geometry."""
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
from html import escape
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import ImageReader

W,H=landscape(A4)
PALETTES={
 'modern': [('Sunburst Gold','#153B52','#D8A642','#FFF9EA'),('Crimson Accent','#8D2434','#E3A33E','#FFF5EF'),('Azure Blue','#143D86','#5DB6D8','#F2F8FF'),('Forest Green','#124A39','#B4C95A','#F7FAEC'),('Amber Orange','#8C4020','#F1A43C','#FFF6ED'),('Vivid Violet','#493475','#B89BDD','#F7F3FD'),('Ocean Teal','#124F5D','#70C5C1','#F0FAFA'),('Midnight Navy','#172A45','#DAAB56','#F8F7F1'),('Ruby Crimson','#6B1734','#D37C89','#FFF3F5'),('Urban Slate','#34465A','#93B4CB','#F1F6F8')],
 'classic': [('Academic Gold','#172D42','#C5A36A','#FFFCF5'),('Laurel Green','#214938','#A5B97C','#FAFBF2'),('University Blue','#203B79','#8BA7D5','#F3F7FF'),('Regal Burgundy','#6B273C','#CA9B70','#FFF8F4'),('Ivory Black','#292929','#AD945C','#FFFCF4'),('Royal Purple','#4A326B','#B79BC9','#FBF5FF'),('Sage Ivory','#38534A','#93B4A2','#F2F8F4'),('Copper Scholar','#6C3B2A','#CB9673','#FFF8F1'),('Oxford Slate','#303D52','#A3AFC7','#F5F6F9'),('Classic Rose','#75455B','#D1A3B3','#FFF4F8')],
 'elegant': [('Merit Gold','#24384B','#CBA76A','#FFFCF3'),('Distinction Emerald','#165445','#7EBAA2','#F3FBF6'),('Honor Blue','#214A80','#9AB9E7','#F3F7FD'),('Excellence Plum','#59375E','#C5A1C7','#FBF5FC'),('Achievement Copper','#734327','#D4A070','#FFF8F0'),('Service Teal','#1B5058','#87C7C2','#F2FAFA'),('Prestige Maroon','#6C2838','#C79190','#FFF6F5'),('Leadership Slate','#39495C','#9EAFC1','#F5F8FA'),('Appreciation Rose','#71465B','#D9A8B7','#FFF5F7'),('Distinguished Olive','#475538','#ADBA82','#FAFBF2')]
}
LAYOUTS=('Heritage Frame','Diagonal Ribbon','Side Column','Crest Corners','Modern Bands')
TITLE='CERTIFICATE OF PARTICIPATION'
LEGACY_THEMES={'palaro':'modern','graduation':'classic','recognition':'elegant'}

def canonical_design_id(design_id):
    if not design_id: return design_id
    prefix,sep,suffix=design_id.partition('-')
    return LEGACY_THEMES.get(prefix,prefix)+sep+suffix
SUBTITLE='SEMINAR & WORKSHOP'
@dataclass(frozen=True)
class Design:
    id:str; category:str; name:str; layout:int; ink:str; accent:str; paper:str

def catalog(category=None):
    return [Design(f'{cat}-{layout*10+i+1:02}',cat,f'{name} / {LAYOUTS[layout]}',layout,ink,accent,paper)
            for cat in ('classic','modern','elegant') if category is None or cat==category
            for palettes in (PALETTES[cat],)
            for layout in range(5) for i,(name,ink,accent,paper) in enumerate(palettes)]
DESIGNS={d.id:d for d in catalog()}

def shapes(d):
    """Return rectangle, line and polygon primitives in PDF coordinates."""
    a,b=d.ink,d.accent
    r=[('rect',0,0,W,H,d.paper),('rect',0,H-9,W,9,a),('rect',0,0,W,9,a)]
    if d.layout==0:
        r += [('frame',22,22,W-44,H-44,a,2),('frame',31,31,W-62,H-62,b,1),('line',80,H-57,W-80,H-57,b,2),('line',80,57,W-80,57,b,2)]
    elif d.layout==1:
        r += [('poly',[(0,H),(215,H),(0,H-170)],a),('poly',[(0,H-170),(215,H),(240,H),(0,H-189)],b),('poly',[(W,0),(W-180,0),(W,145)],a),('poly',[(W,145),(W-180,0),(W-205,0),(W,164)],b),('frame',30,30,W-60,H-60,b,1)]
    elif d.layout==2:
        r += [('rect',0,0,45,H,a),('rect',45,0,9,H,b),('rect',W-18,0,18,H,a),('line',80,H-55,W-48,H-55,b,2),('line',80,55,W-48,55,b,2)]
    elif d.layout==3:
        r += [('frame',26,26,W-52,H-52,b,1.5)]
        for x,y,sx,sy in ((20,20,1,1),(W-20,20,-1,1),(20,H-20,1,-1),(W-20,H-20,-1,-1)):
            r += [('poly',[(x,y),(x+sx*100,y),(x+sx*75,y+sy*12),(x+sx*12,y+sy*12),(x+sx*12,y+sy*75),(x,y+sy*100)],a)]
    else:
        r += [('rect',0,H-30,W,21,a),('rect',0,H-36,W,6,b),('rect',0,9,W,17,a),('rect',0,26,W,5,b),('line',65,H-72,W-65,H-72,b,1.5),('line',65,54,W-65,54,b,1.5)]
    # Theme-specific decorative emblems; no event-type branding.
    cx,cy=W/2,H-113
    if d.category=='classic':
        # Open book, suitable for seminars and workshops.
        r += [('poly',[(cx-23,cy+14),(cx-4,cy+10),(cx-4,cy-15),(cx-23,cy-10)],a),('poly',[(cx+23,cy+14),(cx+4,cy+10),(cx+4,cy-15),(cx+23,cy-10)],a),('line',cx,cy+12,cx,cy-16,b,2)]
    elif d.category=='modern':
        # Geometric diamond mark.
        r += [('poly',[(cx,cy+22),(cx+22,cy),(cx,cy-22),(cx-22,cy)],a),('poly',[(cx,cy+12),(cx+12,cy),(cx,cy-12),(cx-12,cy)],b)]
    else:
        import math
        r += [('poly',[(cx+math.cos(math.pi/2+i*math.pi/5)*(20 if i%2==0 else 9),cy+math.sin(math.pi/2+i*math.pi/5)*(20 if i%2==0 else 9)) for i in range(10)],b)]
    return r

def text_items(d, name, seminar, code):
    # x, y, content, font, size, max width, color
    return [(W/2,H-68,'CERTIFLOW  /  '+SUBTITLE,'Helvetica-Bold',10,570,d.ink),
            (W/2,H-174,TITLE,'Times-Bold',33,650,d.ink),
            (W/2,H-206,'This certificate is presented to','Helvetica',13,590,d.ink),
            (W/2,H-265,name,'Times-Bold',39,650,d.ink),
            (W/2,H-298,'For participating in the seminar','Helvetica',12,590,d.ink),
            (W/2,H-332,str(seminar.get('title','Seminar title')),'Helvetica-Bold',22,650,d.ink),
            (W/2,H-360,str(seminar.get('seminar_date',''))+'  |  '+str(seminar.get('venue','')),'Helvetica',12,650,d.ink),
            (W/2,108,str(seminar.get('organizer_name','Seminar Coordinator')),'Helvetica-Bold',13,300,d.ink),
            (W/2,90,'Seminar Coordinator','Helvetica',10,300,d.ink),
            (W/2,43,'Certificate ID: '+code,'Helvetica',9,560,d.ink)]

def _size(text,font,size,maxw):
    width=stringWidth(text,font,size)
    return min(size,size*maxw/max(width,1))

def generate_designed(design_id, participant, seminar, output_dir, certificate_code=None, qr_factory=None):
    """Called inside existing PDF generator, preserving its return contract."""
    d=DESIGNS[canonical_design_id(design_id)]
    if qr_factory is None:
        from pipeline.qr_service import generate_qr
        qr_factory=generate_qr
    code=certificate_code or 'CF-'+uuid4().hex.upper()
    if not code.startswith('CF-') or not code[3:].isalnum():
        raise ValueError('Invalid certificate code')
    directory=Path(output_dir); directory.mkdir(parents=True,exist_ok=True)
    path=directory/(code+'.pdf'); tmp=directory/(code+'.tmp')
    try:
        c=canvas.Canvas(str(tmp),pagesize=(W,H)); c.setTitle('CertiFlow '+TITLE); c.setAuthor('CertiFlow')
        for s in shapes(d):
            kind,*p=s
            if kind=='rect':
                x,y,w,h,col=p;c.setFillColor(HexColor(col));c.rect(x,y,w,h,fill=1,stroke=0)
            elif kind=='frame':
                x,y,w,h,col,sw=p;c.setStrokeColor(HexColor(col));c.setLineWidth(sw);c.rect(x,y,w,h,fill=0,stroke=1)
            elif kind=='line':
                x,y,x2,y2,col,sw=p;c.setStrokeColor(HexColor(col));c.setLineWidth(sw);c.line(x,y,x2,y2)
            elif kind=='poly':
                pts,col=p;c.setFillColor(HexColor(col));q=c.beginPath();q.moveTo(*pts[0]);[q.lineTo(*v) for v in pts[1:]];q.close();c.drawPath(q,fill=1,stroke=0)
        for x,y,text,font,size,maxw,col in text_items(d,participant['name'],seminar,code):
            c.setFont(font,_size(text,font,size,maxw));c.setFillColor(HexColor(col));c.drawCentredString(x,y,text)
        c.setStrokeColor(HexColor(d.accent));c.setLineWidth(1.2);c.line(W/2-180,H-279,W/2+180,H-279);c.line(W/2-100,126,W/2+100,126)
        from .signatures import draw_signature
        draw_signature(c,seminar.get('_cf_signature'),W/2,128,180,36)
        qr,_=qr_factory(code)
        x,y=105,80;c.setFillColor(HexColor('#FFFFFF'));c.rect(x-4,y-4,88,88,fill=1,stroke=0);c.drawImage(ImageReader(qr),x,y,80,80)
        c.setFont('Helvetica',8);c.setFillColor(HexColor(d.ink));c.drawCentredString(x+40,y-13,'Verify with Certificate ID')
        c.showPage();c.save();tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    return {'certificate_code':code,'file_path':str(path),'name':participant['name'],'email':participant['email']}

def preview_svg(design_id):
    d=DESIGNS[canonical_design_id(design_id)]; out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(d.name)} sample certificate">']
    for s in shapes(d):
        kind,*p=s
        if kind=='rect':
            x,y,w,h,col=p;out.append(f'<rect x="{x}" y="{H-y-h}" width="{w}" height="{h}" fill="{col}"/>')
        elif kind=='frame':
            x,y,w,h,col,sw=p;out.append(f'<rect x="{x}" y="{H-y-h}" width="{w}" height="{h}" fill="none" stroke="{col}" stroke-width="{sw}"/>')
        elif kind=='line':
            x,y,x2,y2,col,sw=p;out.append(f'<line x1="{x}" y1="{H-y}" x2="{x2}" y2="{H-y2}" stroke="{col}" stroke-width="{sw}"/>')
        else:
            pts,col=p;out.append(f'<polygon points="{" ".join(f"{x},{H-y}" for x,y in pts)}" fill="{col}"/>')
    sample={'title':'Sample Seminar','seminar_date':'2026-12-14','venue':'Sample Venue','organizer_name':'Seminar Coordinator'}
    for x,y,t,font,size,maxw,col in text_items(d,'Sample Recipient',sample,'SAMPLE / NOT VALID'):
        family='serif' if font.startswith('Times') else 'sans-serif';weight='bold' if 'Bold' in font else 'normal'
        out.append(f'<text x="{x}" y="{H-y}" font-family="{family}" font-weight="{weight}" font-size="{_size(t,font,size,maxw)}" text-anchor="middle" fill="{col}">{escape(t)}</text>')
    out.append(f'<rect x="101" y="{H-164}" width="88" height="88" fill="white" stroke="{d.accent}"/><text x="145" y="{H-124}" font-size="10" text-anchor="middle" fill="{d.ink}">QR on issued</text><text x="145" y="{H-110}" font-size="10" text-anchor="middle" fill="{d.ink}">certificate</text></svg>')
    return ''.join(out)
