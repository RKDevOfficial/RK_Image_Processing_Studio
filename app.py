import json
import os
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from flask import Flask, render_template, request, jsonify, send_file
from core.engine import run, ImageError, MAX_BYTES

app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=65*1024*1024
app.config['MAX_FORM_PARTS']=32
MIME={'png':'image/png','jpg':'image/jpeg','webp':'image/webp','bmp':'image/bmp'}

@app.after_request
def headers(response):
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response

@app.before_request
def local_origin():
    if request.method=='POST' and (request.headers.get('Sec-Fetch-Site')=='cross-site' or (request.headers.get('Origin') and request.headers['Origin']!=request.host_url.rstrip('/'))):
        return jsonify(error='Cross-origin requests are not allowed.'),403

@app.get('/')
def index(): return render_template('index.html')

@app.errorhandler(413)
def too_large(_): return jsonify(error='Total upload must be under 65 MiB.'),413

def inputs():
    try: options=json.loads(request.form.get('options','{}'))
    except ValueError: raise ImageError('Invalid processing options.') from None
    files=request.files.getlist('images')
    if not 1<=len(files)<=10: raise ImageError('Select 1–10 images.')
    return options,files

@app.post('/api/process')
def process():
    try:
        options,files=inputs()
        if len(files)!=1: raise ImageError('Preview accepts one image.')
        data,ext,size=run(files[0].read(MAX_BYTES+1),options)
        response=send_file(BytesIO(data),mimetype=MIME[ext],download_name='rk-edited.'+ext)
        response.headers['X-Image-Width']=str(size[0]); response.headers['X-Image-Height']=str(size[1])
        return response
    except ImageError as exc: return jsonify(error=str(exc)),400

@app.post('/api/batch')
def batch():
    try:
        options,files=inputs(); out=BytesIO(); total=0
        with ZipFile(out,'w',ZIP_DEFLATED) as archive:
            for i,f in enumerate(files,1):
                try: data,ext,_=run(f.read(MAX_BYTES+1),options)
                except ImageError as exc: raise ImageError(f'Image {i}: {exc}') from None
                total+=len(data)
                if total>100*1024*1024: raise ImageError('Batch output exceeds 100 MiB. Use smaller batches.')
                archive.writestr(f'rk-edited-{i:02}.{ext}',data)
        out.seek(0)
        return send_file(out,mimetype='application/zip',as_attachment=True,download_name='rk-image-batch.zip')
    except ImageError as exc: return jsonify(error=str(exc)),400

if __name__=='__main__':
    from waitress import serve
    port=int(os.environ.get('RK_PORT','5015'))
    print(f'RK Image Processing Studio: http://127.0.0.1:{port}',flush=True)
    serve(app,host='127.0.0.1',port=port,threads=2,max_request_body_size=65*1024*1024)
