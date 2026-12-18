"""180 theme-specific designs; preview and issued PDF share artwork and text geometry."""
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
from html import escape
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth, registerFont
from reportlab.pdfbase.ttfonts import TTFont
from base64 import b64encode
from functools import lru_cache
from reportlab.lib.utils import ImageReader

W,H=landscape(A4)
FONT_ROOT=Path(__file__).resolve().parent.parent/'static'/'fonts'/'certificates'
for font in ('ClassicBold','ModernBold','ElegantBold','ElegantItalic'):
    registerFont(TTFont(font,str(FONT_ROOT/(font+'.ttf'))))
@lru_cache(maxsize=4)
def webfont(font):
    data=b64encode((FONT_ROOT/(font+'.woff')).read_bytes()).decode('ascii')
    return f"@font-face{{font-family:{font};src:url(data:font/woff;base64,{data}) format('woff');font-weight:normal;font-style:normal;}}"

PALETTES={
 'modern': [('Sunburst Gold','#153B52','#D8A642','#FFF9EA'),('Crimson Accent','#8D2434','#E3A33E','#FFF5EF'),('Azure Blue','#143D86','#5DB6D8','#F2F8FF'),('Forest Green','#124A39','#B4C95A','#F7FAEC'),('Amber Orange','#8C4020','#F1A43C','#FFF6ED'),('Vivid Violet','#493475','#B89BDD','#F7F3FD'),('Ocean Teal','#124F5D','#70C5C1','#F0FAFA'),('Midnight Navy','#172A45','#DAAB56','#F8F7F1'),('Ruby Crimson','#6B1734','#D37C89','#FFF3F5'),('Urban Slate','#34465A','#93B4CB','#F1F6F8')],
 'classic': [('Academic Gold','#172D42','#C5A36A','#FFFCF5'),('Laurel Green','#214938','#A5B97C','#FAFBF2'),('University Blue','#203B79','#8BA7D5','#F3F7FF'),('Regal Burgundy','#6B273C','#CA9B70','#FFF8F4'),('Ivory Black','#292929','#AD945C','#FFFCF4'),('Royal Purple','#4A326B','#B79BC9','#FBF5FF'),('Sage Ivory','#38534A','#93B4A2','#F2F8F4'),('Copper Scholar','#6C3B2A','#CB9673','#FFF8F1'),('Oxford Slate','#303D52','#A3AFC7','#F5F6F9'),('Classic Rose','#75455B','#D1A3B3','#FFF4F8')],
 'elegant': [('Merit Gold','#24384B','#CBA76A','#FFFCF3'),('Distinction Emerald','#165445','#7EBAA2','#F3FBF6'),('Honor Blue','#214A80','#9AB9E7','#F3F7FD'),('Excellence Plum','#59375E','#C5A1C7','#FBF5FC'),('Achievement Copper','#734327','#D4A070','#FFF8F0'),('Service Teal','#1B5058','#87C7C2','#F2FAFA'),('Prestige Maroon','#6C2838','#C79190','#FFF6F5'),('Leadership Slate','#39495C','#9EAFC1','#F5F8FA'),('Appreciation Rose','#71465B','#D9A8B7','#FFF5F7'),('Distinguished Olive','#475538','#ADBA82','#FAFBF2')]
}
LAYOUTS={
 'classic':('Academic Frame','Scholarly Corner','Traditional Border','Laurel Honors','Royal Diploma','Imperial Heritage'),
 'modern':('Minimal Grid','Angular Accent','Editorial Stripe','Architectural Cut','Dynamic Spectrum','Studio Geometry'),
 'elegant':('Fine Line','Silk Corners','Rosewater','Gilded Flourish','Luxury Ribbon','Prestige Noir')
}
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

    @property
    def premium(self): return self.layout>=3 or (self.category=="elegant" and self.layout==2)

def catalog(category=None):
    return [Design(f'{cat}-{layout*10+i+1:02}',cat,f'{name} / {LAYOUTS[cat][layout]}',layout,ink,accent,paper)
            for cat in ('classic','modern','elegant') if category is None or cat==category
            for palettes in (PALETTES[cat],)
            for layout in range(6) for i,(name,ink,accent,paper) in enumerate(palettes)]
DESIGNS={d.id:d for d in catalog()}

def shapes(d):
    """Distinct vector layouts; wide safe interior for long names, logo and signature."""
    import math
    a,b=d.ink,d.accent
    r=[('rect',0,0,W,H,d.paper)]
    def rect(x,y,w,h,col):r.append(('rect',x,y,w,h,col))
    def frame(m,col,width=1):r.append(('frame',m,m,W-2*m,H-2*m,col,width))
    def line(x,y,x2,y2,col,width=1):r.append(('line',x,y,x2,y2,col,width))
    def poly(pts,col):r.append(('poly',pts,col))
    def diamond(x,y,sz,col):poly([(x,y+sz),(x+sz,y),(x,y-sz),(x-sz,y)],col)
    def corner(x,y,sx,sy,rich=False):
        for off in (0,7,14) if rich else (0,7):
            line(x+sx*off,y+sy*off,x+sx*(76-off),y+sy*off,b,1.3)
            line(x+sx*off,y+sy*off,x+sx*off,y+sy*(76-off),b,1.3)
        diamond(x+sx*22,y+sy*22,5,a)
        if rich:
            for t in range(4):
                u=34+t*9
                diamond(x+sx*u,y+sy*8,2.5,b);diamond(x+sx*8,y+sy*u,2.5,b)
    def wave(x,y,sx,sy,length,height,col):
        # Sweeping art-deco ribbon bounded to the outside edge.
        pts=[(x,y),(x+sx*length,y)]
        pts.extend((x+sx*length*(1-i/36),y+sy*height*(i/36)**2) for i in range(37))
        poly(pts,col)
    def flourish(x,y,sx,sy):
        # Small folded gold leaves, confined to the margin.
        for j in range(7):
            t=j*0.18
            xx=x+sx*(9+65*math.sin(t)); yy=y+sy*(8+52*(1-math.cos(t)))
            poly([(xx,yy),(xx+sx*9,yy+sy*10),(xx+sx*18,yy+sy*3),(xx+sx*5,yy-sy*3)],b)
        line(x,y,x+sx*66,y+sy*32,a,1)
    if d.category=='classic':
        if d.layout==0:
            frame(22,a,2.2);frame(30,b,1);frame(35,a,0.5)
            for x in (W/2-80,W/2+80):diamond(x,H-51,4,b)
        elif d.layout==1:
            frame(28,a,1.6)
            for x,y,sx,sy in [(25,25,1,1),(W-25,25,-1,1),(25,H-25,1,-1),(W-25,H-25,-1,-1)]:corner(x,y,sx,sy)
        elif d.layout==2:
            rect(0,H-17,W,17,a);rect(0,0,W,17,a);frame(27,b,1.4)
            line(90,H-48,W-90,H-48,a,0.8);line(90,48,W-90,48,a,0.8)
        elif d.layout==3:
            rect(0,0,W,H,a);rect(15,15,W-30,H-30,d.paper);frame(25,b,2);frame(32,a,0.8)
            for x,y,sx,sy in [(39,39,1,1),(W-39,39,-1,1),(39,H-39,1,-1),(W-39,H-39,-1,-1)]:flourish(x,y,sx,sy)
            for x in (W/2-112,W/2+112):diamond(x,H-53,4,b)
        elif d.layout==4:
            frame(13,a,9);frame(24,b,2);frame(33,b,0.7)
            for x,y,sx,sy in [(38,38,1,1),(W-38,38,-1,1),(38,H-38,1,-1),(W-38,H-38,-1,-1)]:corner(x,y,sx,sy,True)
            line(190,H-48,W-190,H-48,b,1)
        else:
            rect(0,0,W,H,a);rect(20,20,W-40,H-40,b);rect(25,25,W-50,H-50,d.paper);frame(34,a,1.4);frame(41,b,0.7)
            for x,y,sx,sy in [(45,45,1,1),(W-45,45,-1,1),(45,H-45,1,-1),(W-45,H-45,-1,-1)]:corner(x,y,sx,sy,True)
            for x in range(175,667,24):diamond(x,H-50,2,b)
    elif d.category=='modern':
        if d.layout==0:
            rect(0,H-12,W,12,a);rect(0,0,W,8,b);rect(20,38,5,H-76,b)
            line(40,H-40,168,H-40,a,2);line(W-168,40,W-40,40,a,2)
        elif d.layout==1:
            poly([(0,H),(220,H),(0,H-145)],a);poly([(0,H-145),(220,H),(242,H),(0,H-160)],b)
            poly([(W,0),(W-160,0),(W,110)],a);frame(24,b,.6)
        elif d.layout==2:
            rect(0,0,35,H,a);rect(35,0,7,H,b);rect(W-12,0,12,H,a)
            rect(65,H-50,100,5,a);rect(W-160,45,100,5,b)
        elif d.layout==3:
            for sx in (1,-1):
                x=0 if sx==1 else W
                poly([(x,H),(x+sx*242,H),(x+sx*116,H-52),(x,H-155)],a)
                poly([(x,H-155),(x+sx*116,H-52),(x+sx*135,H-55),(x,H-177)],b)
            poly([(W,0),(W-240,0),(W-115,50),(W,150)],a)
            poly([(W,150),(W-115,50),(W-132,47),(W,168)],b)
        elif d.layout==4:
            poly([(0,H),(W,H),(W,H-28),(0,H-52)],a)
            poly([(0,H-52),(W,H-28),(W,H-36),(0,H-61)],b)
            poly([(0,0),(W,0),(W,43),(0,18)],a);poly([(0,18),(W,43),(W,50),(0,25)],b)
            for i in range(5):line(23+i*8,210,23+i*8,270,b,0.8)
        else:
            rect(0,0,W,H,a);rect(18,18,W-36,H-36,d.paper)
            poly([(0,H),(235,H),(145,H-37),(65,H-37),(0,H-108)],b)
            poly([(W,0),(W-235,0),(W-145,37),(W-65,37),(W,108)],b)
            for i in range(4):
                poly([(22+i*9,H-93-i*9),(27+i*9,H-89-i*9),(43+i*9,H-109-i*9),(38+i*9,H-113-i*9)],a)
    else:
        if d.layout==0:
            frame(30,b,0.8);frame(37,b,0.35)
            for x in (W/2-110,W/2+110):diamond(x,H-51,3,b)
        elif d.layout==1:
            frame(24,b,0.7)
            for x,y,sx,sy in [(32,32,1,1),(W-32,32,-1,1),(32,H-32,1,-1),(W-32,H-32,-1,-1)]:flourish(x,y,sx,sy)
        elif d.layout==2:
            rect(0,0,W,H,b);rect(10,10,W-20,H-20,d.paper);frame(25,b,1.2)
            for i in range(4):
                poly([(0,H-8*i),(76+i*8,H-8*i),(0,H-76-i*5)],b)
                poly([(W,8*i),(W-76-i*8,8*i),(W,76+i*5)],b)
            line(130,H-45,W-130,H-45,a,.6)
        elif d.layout==3:
            frame(23,b,2);frame(30,b,.6)
            for x,y,sx,sy in [(32,32,1,1),(W-32,32,-1,1),(32,H-32,1,-1),(W-32,H-32,-1,-1)]:
                corner(x,y,sx,sy,True);flourish(x+sx*15,y+sy*5,sx,sy)
            for i in range(9):diamond(W/2+(i-4)*15,H-49,4 if i==4 else 2,b)
        elif d.layout==4:
            wave(0,H,1,-1,276,205,b);wave(0,H,1,-1,248,179,a);wave(W,0,-1,1,276,205,b);wave(W,0,-1,1,248,179,a)
            frame(24,b,.75);frame(30,b,.45)
        else:
            rect(0,0,W,H,a);rect(21,21,W-42,H-42,b);rect(25,25,W-50,H-50,d.paper);frame(35,b,1.1)
            wave(0,H,1,-1,280,152,b);wave(0,H,1,-1,240,125,a);wave(W,0,-1,1,280,152,b);wave(W,0,-1,1,240,125,a)
            for x,y,sx,sy in [(39,39,1,1),(W-39,H-39,-1,-1)]:corner(x,y,sx,sy,True)
            for x in (W/2-150,W/2+150):diamond(x,H-53,5,b)
    return r

def text_items(d, name, seminar, code):
    # x, y, content, font, size, max width, color
    modern=d.category=='modern'
    elegant=d.category=='elegant'
    headline='ModernBold' if modern else ('ElegantBold' if elegant else 'ClassicBold')
    recipient='ModernBold' if modern else ('ElegantItalic' if elegant else 'ClassicBold')
    return [(W/2,H-68,'CERTIFLOW  /  '+SUBTITLE,'Helvetica-Bold',10,540,d.ink),
            (W/2,H-178,TITLE,headline,30 if modern else 34,640,d.ink),
            (W/2,H-212,'This certificate is presented to','Helvetica',13,590,d.ink),
            (W/2,H-267,name,recipient,43 if elegant else 40,650,d.ink),
            (W/2,H-303,'For participating in the seminar','Helvetica',12,590,d.ink),
            (W/2,H-337,str(seminar.get('title','Seminar title')),headline,22,650,d.ink),
            (W/2,H-365,str(seminar.get('seminar_date',''))+'  |  '+str(seminar.get('venue','')),'Helvetica',12,650,d.ink),
            (W/2,108,str(seminar.get('organizer_name','Seminar Coordinator')),'Helvetica-Bold',13,300,d.ink),
            (W/2,90,'Seminar Coordinator','Helvetica',10,300,d.ink),
            (W/2,61,'Certificate ID: '+code,'Helvetica',9,560,d.ink)]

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
        from .seminar_brand import draw_badge
        draw_badge(c,seminar.get("title",""),W/2,H-113)
        for x,y,text,font,size,maxw,col in text_items(d,participant['name'],seminar,code):
            c.setFont(font,_size(text,font,size,maxw));c.setFillColor(HexColor(col));c.drawCentredString(x,y,text)
        c.setStrokeColor(HexColor(d.accent));c.setLineWidth(1.2);c.line(W/2-180,H-279,W/2+180,H-279);c.line(W/2-100,126,W/2+100,126)
        from .signatures import draw_signature
        draw_signature(c,seminar.get('_cf_signature'),W/2,128,180,36)
        qr,_=qr_factory(code)
        x,y=154,80;c.setFillColor(HexColor('#FFFFFF'));c.rect(x-4,y-4,88,88,fill=1,stroke=0);c.drawImage(ImageReader(qr),x,y,80,80)
        c.setFont('Helvetica',8);c.setFillColor(HexColor(d.ink));c.drawCentredString(x+40,y-13,'Verify with Certificate ID')
        c.showPage();c.save();tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    return {'certificate_code':code,'file_path':str(path),'name':participant['name'],'email':participant['email']}

def preview_svg(design_id, seminar=None):
    d=DESIGNS[canonical_design_id(design_id)]; out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(d.name)} sample certificate">']
    fonts=('ModernBold',) if d.category=='modern' else (('ElegantBold','ElegantItalic') if d.category=='elegant' else ('ClassicBold',))
    out.append('<style>'+''.join(webfont(f) for f in fonts)+'</style>')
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
    sample.update(seminar or {})
    from .seminar_brand import svg_badge
    out.append(svg_badge(sample['title'],W/2,113))
    for x,y,t,font,size,maxw,col in text_items(d,'Sample Recipient',sample,'SAMPLE / NOT VALID'):
        family=font if font in fonts else 'sans-serif';weight='normal' if font in fonts else ('bold' if 'Bold' in font else 'normal');style='normal'
        out.append(f'<text x="{x}" y="{H-y}" font-family="{family}" font-weight="{weight}" font-style="{style}" font-size="{_size(t,font,size,maxw)}" text-anchor="middle" fill="{col}">{escape(t)}</text>')
    out.append(f'<line x1="{W/2-180}" y1="279" x2="{W/2+180}" y2="279" stroke="{d.accent}" stroke-width="1.2"/><line x1="{W/2-100}" y1="{H-126}" x2="{W/2+100}" y2="{H-126}" stroke="{d.accent}" stroke-width="1.2"/>')
    out.append(f'<rect x="150" y="{H-164}" width="88" height="88" fill="white" stroke="{d.accent}"/><text x="194" y="{H-124}" font-size="10" text-anchor="middle" fill="{d.ink}">QR on issued</text><text x="194" y="{H-110}" font-size="10" text-anchor="middle" fill="{d.ink}">certificate</text></svg>')
    return ''.join(out)
