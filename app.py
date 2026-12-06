"""Local-only HTTP app. No cloud services, no camera frames stored to disk."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import base64, json, threading, argparse, uuid
from dataclasses import asdict
import cv2
import numpy as np
from engine import segment, overlay
from aerodynamics.flow2d.mapping import map_side_mask

ROOT=Path(__file__).parent
background=None
background_id=None
lock=threading.Lock()
side_map_lock=threading.Lock()


def map_side_request(p):
    """Stateless, single-user frozen SIDE mapping; never invokes the solver."""
    if not isinstance(p, dict) or p.get('view_mode') != 'SIDE':
        raise ValueError('SIDE request required')
    for key in ('source_id', 'setup_id', 'calibration_id', 'background_id'):
        if not isinstance(p.get(key), str) or not 1 <= len(p[key]) <= 160:
            raise ValueError(f'Valid {key} required')
    if type(p.get('generation')) is not int or not 0 <= p['generation'] <= 2**53-1:
        raise ValueError('Valid generation required')
    for key,default in (('threshold',25),('min_component',8),('close',0)):
        if type(p.get(key,default)) is not int:
            raise ValueError(f'Integer {key} required')
    if p.get('roi') is not None and (
            not isinstance(p['roi'],list) or len(p['roi']) != 4
            or any(type(v) is not int for v in p['roi'])):
        raise ValueError('ROI requires four integer pixel coordinates')
    with lock:
        if background is None or p['background_id'] != background_id:
            raise ValueError('Background identity changed; recapture empty scene')
        bg=background
    frame=decode_side_frame(p['frame'])
    mask,_,clipped=segment(frame,bg,p.get('threshold',25),p.get('min_component',8),
                           p.get('close',0),p.get('roi'))
    result=map_side_mask(mask.astype(bool),p['scale_m_per_px'],facing=p['facing'],
                         h_m=p['h_m'],upstream_m=p['upstream_m'],
                         downstream_m=p['downstream_m'],transverse_m=p['transverse_m'],
                         clipped=clipped)
    previews={}
    for key,image in (('grid_preview',result.solid.astype(np.uint8)*255),
                      ('source_overlay',overlay(frame,mask))):
        ok,encoded=cv2.imencode('.png',image)
        if not ok: raise ValueError('Preview encoding failed')
        previews[key]='data:image/png;base64,'+base64.b64encode(encoded).decode()
    with lock:
        if p['background_id'] != background_id:
            raise ValueError('Background changed during mapping; source invalidated')
    return {
        'schema_version':'side-map-1', 'view_mode':'SIDE', 'status':'mapped',
        'provenance':'EXPERIMENTAL_GEOMETRY', 'generation':p['generation'],
        **{key:p[key] for key in ('source_id','setup_id','calibration_id','background_id')},
        'grid_shape_yx':list(result.solid.shape), 'h_m':result.h_m,
        'requested_h_m':result.requested_h_m, 'transform':asdict(result.transform),
        'coordinates':{'image':'pixel centres x right, y down; unmirrored source',
                       'grid':'cell centres col right, row down; bicycle faces LEFT',
                       'physical':'x=(col+0.5)*h_m, y=-(row+0.5)*h_m; inlet +x'},
        'domain_xy_m':result.domain_xy_m, 'mapping_version':result.mapping_version,
        'source_mask_sha256':result.source_mask_sha256,
        'grid_mask_sha256':result.grid_mask_sha256,
        'diagnostics':asdict(result.diagnostics),
        'segmentation':{key:p.get(key,default) for key,default in
                        (('threshold',25),('min_component',8),('close',0),('roi',None))},
        'facing':p['facing'], **previews,
    }


def decode(s):
    if not isinstance(s,str): raise ValueError('Encoded image string required')
    data=base64.b64decode(s.split(',',1)[-1], validate=True)
    img=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
    if img is None or img.shape[0]*img.shape[1]>5_000_000: raise ValueError('Invalid image or resolution too high.')
    return img


def decode_side_frame(s):
    """Bound PNG/JPEG dimensions before OpenCV allocation on the new SIDE path."""
    if not isinstance(s,str): raise ValueError('Encoded image string required')
    data=base64.b64decode(s.split(',',1)[-1],validate=True)
    height=width=0
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        if len(data)<24 or data[8:16]!=b'\x00\x00\x00\rIHDR':
            raise ValueError('Invalid PNG header')
        width=int.from_bytes(data[16:20],'big'); height=int.from_bytes(data[20:24],'big')
    elif data.startswith(b'\xff\xd8'):
        pos=2
        while pos<len(data):
            if data[pos]!=255: raise ValueError('Invalid JPEG header')
            while pos<len(data) and data[pos]==255: pos+=1
            if pos>=len(data): break
            marker=data[pos]; pos+=1
            if marker in (0xda,0xd9): break
            if marker==0x01 or 0xd0<=marker<=0xd7: continue
            if pos+2>len(data): break
            length=int.from_bytes(data[pos:pos+2],'big')
            if length<2 or pos+length>len(data): raise ValueError('Invalid JPEG segment')
            if marker in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf):
                if length<8: raise ValueError('Invalid JPEG dimensions')
                height=int.from_bytes(data[pos+3:pos+5],'big')
                width=int.from_bytes(data[pos+5:pos+7],'big')
                break
            pos+=length
    else:
        raise ValueError('SIDE snapshot must be PNG or JPEG')
    if min(height,width)<5 or max(height,width)>8192 or height*width>5_000_000:
        raise ValueError('Invalid SIDE image dimensions or resolution too high')
    image=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
    if image is None or image.shape[:2]!=(height,width):
        raise ValueError('Invalid SIDE image or header dimensions changed')
    return image

class Handler(BaseHTTPRequestHandler):
    def respond(self,obj,code=200):
        data=json.dumps(obj,allow_nan=False).encode()
        self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.path=='/healthz': self.respond({'status':'ok'}); return
        if self.path!='/': self.send_error(404); return
        data=(ROOT/'index.html').read_bytes()
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
    def do_POST(self):
        global background, background_id
        try:
            if self.headers.get('Origin') not in (None, 'http://'+self.headers.get('Host','')): self.respond({'error':'Cross-origin request rejected'},403); return
            if self.headers.get('Content-Type','').split(';')[0]!='application/json': raise ValueError('JSON required')
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=20_000_000: raise ValueError('Invalid request size')
            p=json.loads(self.rfile.read(size))
            if not isinstance(p,dict): raise ValueError('JSON object required')
            if self.path=='/side/map':
                if not side_map_lock.acquire(blocking=False):
                    self.respond({'error':'SIDE mapping busy; retry after current request'},429); return
                try: result=map_side_request(p)
                finally: side_map_lock.release()
                self.respond(result); return
            if self.path=='/background':
                images=[decode(s) for s in p['frames']]
                if not 1<=len(images)<=9 or any(i.shape!=images[0].shape for i in images): raise ValueError('Invalid background sequence')
                with lock:
                    background=np.median(np.stack(images),axis=0).astype(np.uint8)
                    background_id=uuid.uuid4().hex
                    identity=background_id
                self.respond({'ok':True,'background_id':identity}); return
            if self.path!='/process': self.respond({'error':'Unknown endpoint'},404); return
            frame=decode(p['frame'])
            with lock: bg=background
            if bg is None: raise ValueError('Capture empty background first.')
            mask,n,clipped=segment(frame,bg,int(p.get('threshold',25)),int(p.get('min_component',8)),int(p.get('close',0)),p.get('roi'))
            ok,jpeg=cv2.imencode('.jpg',overlay(frame,mask),[cv2.IMWRITE_JPEG_QUALITY,85])
            if not ok: raise ValueError('Overlay encoding failed')
            self.respond({'pixels':n,'clipped':clipped,'overlay':'data:image/jpeg;base64,'+base64.b64encode(jpeg).decode()})
        except (ValueError,KeyError,TypeError,cv2.error) as e: self.respond({'error':str(e)},400)
    def log_message(self,format,*args):
        if self.path!=' /process' and self.path!='/process': super().log_message(format,*args)

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=8765); parser.add_argument('--host',default='127.0.0.1'); a=parser.parse_args()
    print(f'AeroVision TT: http://localhost:{a.port} (single local user; Ctrl+C to stop)')
    ThreadingHTTPServer((a.host,a.port),Handler).serve_forever()
