from io import BytesIO
import json
from zipfile import ZipFile
import pytest
from PIL import Image
pytest.importorskip('flask')
from app import app

def image():
    b=BytesIO(); Image.new('RGB',(12,10),'green').save(b,format='PNG'); b.seek(0); return b

def test_index(): assert app.test_client().get('/').status_code==200

def test_process():
    res=app.test_client().post('/api/process',data={'images':(image(),'a.png'),'options':json.dumps({'width':6})}); assert res.status_code==200; assert res.headers['X-Image-Width']=='6'

def test_batch():
    res=app.test_client().post('/api/batch',data={'images':[(image(),'a.png'),(image(),'b.png')]}); assert res.status_code==200; assert len(ZipFile(BytesIO(res.data)).namelist())==2

def test_bad_input(): assert app.test_client().post('/api/process',data={'images':(BytesIO(b'bad'),'a.png')}).status_code==400

def test_cross_origin(): assert app.test_client().post('/api/process',headers={'Origin':'https://example.org'}).status_code==403
