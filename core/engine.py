"""Bounded local image processing; no external services."""
from io import BytesIO
import math
import warnings
import numpy as np
import cv2
from PIL import Image, ImageOps, ImageEnhance, ImageFilter, UnidentifiedImageError

MAX_PIXELS = 20_000_000
MAX_BYTES = 20 * 1024 * 1024
FORMATS = {'PNG':'png', 'JPEG':'jpg', 'WEBP':'webp', 'BMP':'bmp'}

class ImageError(ValueError):
    pass

def number(options, key, default, low, high, integer=False):
    value = options.get(key, default)
    try:
        if isinstance(value, bool): raise ValueError()
        value = float(value)
        if not math.isfinite(value) or not low <= value <= high or (integer and not value.is_integer()): raise ValueError()
    except (ValueError, TypeError, OverflowError):
        raise ImageError(f'{key} must be between {low} and {high}.') from None
    return int(value) if integer else value

def decode(data):
    if not data or len(data)>MAX_BYTES: raise ImageError('Each image must be 1 byte–20 MiB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as im:
                if im.width*im.height > MAX_PIXELS: raise ImageError('Image exceeds 20 megapixels.')
                if im.format not in ('JPEG','PNG','WEBP','BMP','TIFF','GIF'): raise ImageError('Unsupported image format.')
                return ImageOps.exif_transpose(im).convert('RGBA')
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ImageError('Invalid or oversized image.') from exc

def remove_background(im, tolerance):
    """Remove only border-connected pixels similar to the median corner color."""
    arr = np.array(im)
    rgb = arr[:,:,:3].astype(np.int16)
    corners = np.array([rgb[0,0],rgb[0,-1],rgb[-1,0],rgb[-1,-1]])
    target = np.median(corners, axis=0)
    close = (np.max(np.abs(rgb-target),axis=2)<=tolerance).astype(np.uint8)
    # Add a connected exterior; flood fill only the matching border regions.
    padded = np.pad(close,1,constant_values=1)
    cv2.floodFill(padded,None,(0,0),2,flags=4)
    arr[:,:,3][padded[1:-1,1:-1]==2] = 0
    return Image.fromarray(arr)

def process(im, options):
    if not isinstance(options,dict): raise ImageError('Options must be an object.')
    # Crop coordinates are percentages of the original, EXIF-corrected image.
    left = number(options,'left',0,0,100); top = number(options,'top',0,0,100)
    right = number(options,'right',100,0,100); bottom = number(options,'bottom',100,0,100)
    if right<=left or bottom<=top: raise ImageError('Crop must have positive width and height.')
    if (left,top,right,bottom)!=(0,0,100,100):
        box=(round(im.width*left/100),round(im.height*top/100),round(im.width*right/100),round(im.height*bottom/100))
        if box[2]<=box[0] or box[3]<=box[1]: raise ImageError('Crop is smaller than one pixel.')
        im=im.crop(box)
    rotation=number(options,'rotation',0,0,270,True)
    if rotation not in (0,90,180,270): raise ImageError('Rotation must be 0, 90, 180 or 270.')
    if rotation: im=im.rotate(-rotation,expand=True)
    for key,func in [('flip_h',ImageOps.mirror),('flip_v',ImageOps.flip)]:
        if options.get(key,False) is True: im=func(im)
    width=number(options,'width',0,0,6000,True); height=number(options,'height',0,0,6000,True)
    if width or height:
        if options.get('keep_aspect',True):
            factor=min(width/im.width if width else float('inf'),height/im.height if height else float('inf'))
            size=(max(1,round(im.width*factor)),max(1,round(im.height*factor)))
        else: size=(width or im.width,height or im.height)
        if max(size)>6000 or size[0]*size[1]>MAX_PIXELS: raise ImageError('Resized image exceeds output limits.')
        im=im.resize(size,Image.Resampling.LANCZOS)
    if options.get('remove_bg') is True: im=remove_background(im,number(options,'tolerance',25,0,255,True))
    alpha=im.getchannel('A'); rgb=im.convert('RGB')
    for key,cls in [('brightness',ImageEnhance.Brightness),('contrast',ImageEnhance.Contrast),('saturation',ImageEnhance.Color),('sharpness',ImageEnhance.Sharpness)]:
        factor=number(options,key,1,0,3)
        if factor!=1: rgb=cls(rgb).enhance(factor)
    filt=options.get('filter','none')
    if filt=='grayscale': rgb=ImageOps.grayscale(rgb).convert('RGB')
    elif filt=='sepia': rgb=ImageOps.colorize(ImageOps.grayscale(rgb),'#25160b','#fff0c4')
    elif filt=='invert': rgb=ImageOps.invert(rgb)
    elif filt=='blur': rgb=rgb.filter(ImageFilter.GaussianBlur(2))
    elif filt=='edges': rgb=Image.fromarray(cv2.Canny(np.array(rgb),80,160)).convert('RGB')
    elif filt=='denoise': rgb=Image.fromarray(cv2.medianBlur(np.array(rgb),3))
    elif filt!='none': raise ImageError('Unknown filter.')
    rgb.putalpha(alpha)
    return rgb

def encode(im, fmt='PNG', quality=85):
    if not isinstance(fmt,str) or fmt.upper() not in FORMATS: raise ImageError('Unsupported output format.')
    fmt=fmt.upper(); quality=number({'quality':quality},'quality',85,1,100,True)
    out=BytesIO()
    if fmt in ('JPEG','BMP'):
        flat=Image.new('RGB',im.size,'white'); flat.paste(im,mask=im.getchannel('A')); im=flat
    kw={'quality':quality,'optimize':True} if fmt=='JPEG' else {'quality':quality} if fmt=='WEBP' else {'optimize':True} if fmt=='PNG' else {}
    im.save(out,format=fmt,**kw)
    return out.getvalue()

def run(data, options):
    im=process(decode(data),options)
    fmt=options.get('format','PNG')
    result=encode(im,fmt,options.get('quality',85))
    return result, FORMATS[fmt.upper()], im.size
