from io import BytesIO
import pytest
from PIL import Image, ImageDraw
from core.engine import run, decode, process, ImageError

@pytest.fixture
def sample():
    im=Image.new('RGB',(100,80),'white'); ImageDraw.Draw(im).rectangle((25,20,74,59), fill='red'); b=BytesIO(); im.save(b,format='PNG'); return b.getvalue()

@pytest.mark.parametrize('opts, expected', [({'width':50},(50,40)),({'height':40},(50,40)),({'width':50,'height':20},(25,20)),({'width':50,'height':20,'keep_aspect':False},(50,20)),({'rotation':90},(80,100)),({'left':25,'right':75},(50,80)),({'top':25,'bottom':75},(100,40))])
def test_dimensions(sample,opts,expected):
    data,ext,dim=run(sample,opts); assert dim==expected; assert Image.open(BytesIO(data)).size==expected

@pytest.mark.parametrize('fmt,ext', [('PNG','png'),('JPEG','jpg'),('WEBP','webp'),('BMP','bmp')])
def test_formats(sample,fmt,ext):
    data,e,_=run(sample,{'format':fmt}); assert e==ext; assert Image.open(BytesIO(data)).format==fmt

@pytest.mark.parametrize('f',['grayscale','sepia','invert','blur','edges','denoise','none'])
def test_filters(sample,f): assert run(sample,{'filter':f})[2]==(100,80)

def test_background(sample):
    im=process(decode(sample),{'remove_bg':True}); assert im.getpixel((0,0))[3]==0; assert im.getpixel((50,40))==(255,0,0,255)

def test_interior_not_removed():
    im=Image.new('RGBA',(20,20),'white'); d=ImageDraw.Draw(im);d.rectangle((3,3,16,16),fill='red');d.rectangle((7,7,12,12),fill='white');result=process(im,{'remove_bg':True});assert result.getpixel((9,9))[3]==255

def test_grayscale(sample):
    r,g,b,a=process(decode(sample),{'filter':'grayscale'}).getpixel((50,40)); assert r==g==b and a==255

def test_jpeg_flattens_alpha(sample):
    data,_,_=run(sample,{'remove_bg':True,'format':'JPEG'}); assert Image.open(BytesIO(data)).mode=='RGB'

@pytest.mark.parametrize('opts',[{'left':90,'right':10},{'width':-1},{'brightness':'nan'},{'rotation':45},{'filter':'invalid'},{'format':'GIF'},{'quality':0},{'width':6000,'height':6000,'keep_aspect':False},[]])
def test_reject(sample,opts):
    with pytest.raises(ImageError):run(sample,opts)

def test_invalid_file():
    with pytest.raises(ImageError):decode(b'not image')
