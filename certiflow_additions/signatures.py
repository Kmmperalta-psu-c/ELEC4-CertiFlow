"""Seminar-specific PNG storage and aspect-preserving PDF placement."""
from io import BytesIO
from PIL import Image,ImageOps
MAX_BYTES=2*1024*1024

def normalize(data):
    if not data or len(data)>MAX_BYTES:raise ValueError('Choose a PNG or JPEG image up to 2 MB.')
    try:
        with Image.open(BytesIO(data)) as im:
            if im.format not in ('PNG','JPEG') or im.width*im.height>4_000_000:raise ValueError('Use a PNG or JPEG image with at most 4 million pixels.')
            im=ImageOps.exif_transpose(im).convert('RGBA');im.thumbnail((800,300));out=BytesIO();im.save(out,'PNG');return out.getvalue()
    except (OSError,Image.DecompressionBombError) as exc:raise ValueError('Invalid signature image.') from exc

def ensure(db):
    db.execute('CREATE TABLE IF NOT EXISTS cf_seminar_signatures(seminar_id INTEGER PRIMARY KEY REFERENCES seminars(id) ON DELETE CASCADE,image BLOB NOT NULL)')

def get_signature(db,sid):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cf_seminar_signatures'").fetchone():return None
    row=db.execute('SELECT image FROM cf_seminar_signatures WHERE seminar_id=?',(sid,)).fetchone();return row[0] if row else None

def draw_signature(canvas,data,cx,y,width=180,height=40):
    if not data:return
    from reportlab.lib.utils import ImageReader
    image=ImageReader(BytesIO(data));w,h=image.getSize();scale=min(width/w,height/h);canvas.drawImage(image,cx-w*scale/2,y,w*scale,h*scale,mask='auto')
