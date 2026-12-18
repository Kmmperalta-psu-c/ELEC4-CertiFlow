"""Original seminar pictograms; replace a PNG only with authorized artwork."""
from pathlib import Path
from base64 import b64encode
from database.seminar_names import SEMINAR_NAMES
from reportlab.lib.utils import ImageReader
KEYS=('python','web','cybersecurity','ai','database','cloud','mobile','network','uiux','software','analytics','forensics','iot','git','api','project','innovation','privacy','testing','business')
ROOT=Path(__file__).resolve().parent.parent/'static'/'images'/'seminars'
def brand_key(title):
    t=str(title).strip().lower()
    for name,key in zip(SEMINAR_NAMES,KEYS):
        if t==name.lower():return key
    for term,key in [('python','python'),('forensic','forensics'),('privacy','privacy'),('cyber','cybersecurity'),('security','cybersecurity'),('machine learning','ai'),('artificial intelligence','ai'),('database','database'),('sql','database'),('cloud','cloud'),('mobile','mobile'),('network','network'),('ui/ux','uiux'),('software testing','testing'),('quality assurance','testing'),('software engineering','software'),('analytics','analytics'),('visualization','analytics'),('internet of things','iot'),('iot','iot'),('github','git'),('git ','git'),('api ','api'),('project management','project'),('innovation','innovation'),('entrepreneur','business'),('web','web')]:
        if term in t:return key
    return 'seminar'
def logo_path(title):
    return ROOT/(brand_key(title)+'.png')
def draw_badge(c,title,x,y):
    c.drawImage(ImageReader(str(logo_path(title))),x-29,y-29,58,58,mask='auto',preserveAspectRatio=True,anchor='c')
def svg_badge(title,x,y):
    data=b64encode(logo_path(title).read_bytes()).decode('ascii')
    return f'<image x="{x-29}" y="{y-29}" width="58" height="58" href="data:image/png;base64,{data}" preserveAspectRatio="xMidYMid meet"/>'
