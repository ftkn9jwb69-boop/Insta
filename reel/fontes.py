import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageFilter
F='fonts/'; W,H=540,960
bg=ImageOps.fit(ImageOps.exif_transpose(Image.open('/home/user/Insta/material/lote02/25.jpg')).convert('RGB'),(W,H),centering=(.5,.4))
bg=ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(.55)).enhance(.72)
end=Image.open('/tmp/claude-0/s/309191132460/render/touca.jpg') if False else None
opts=[('1 · Inter (atual)','/usr/share/fonts/opentype/inter/Inter-Bold.otf','/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',True),
      ('2 · Instrument Serif',F+'InstrumentSerif-Regular.ttf',F+'InstrumentSerif-Italic.ttf',False),
      ('3 · Playfair Display',F+'PlayfairDisplay%5Bwght%5D.ttf',F+'PlayfairDisplay-Italic%5Bwght%5D.ttf',False),
      ('4 · DM Serif Display',F+'DMSerifDisplay-Regular.ttf',F+'InstrumentSerif-Italic.ttf',False)]
def center(d,y,txt,f):
    bb=d.textbbox((0,0),txt,font=f); d.text(((W-(bb[2]-bb[0]))/2-bb[0],y),txt,font=f,fill='white')
tiles=[]
for name,ft,fi,upper in opts:
    im=bg.copy(); lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    words=['ESSA','É','MINHA','ARTE.'] if upper else ['Essa','é','minha','arte.']
    f=ImageFont.truetype(ft,84 if upper else 100); y=220
    for w in words: center(d,y,w,f); y+= (90 if upper else 96)
    fn=ImageFont.truetype(ft,150); center(d,640,'1.095',fn)
    fs=ImageFont.truetype(fi,40); center(d,810,'dias',fs)
    a=lay.split()[3].filter(ImageFilter.GaussianBlur(6)).point(lambda v:int(v*.5)); sh=Image.new('RGBA',(W,H),(0,0,0,0)); sh.putalpha(a)
    im=im.convert('RGBA'); im.alpha_composite(sh); im.alpha_composite(lay)
    lab=ImageDraw.Draw(im); lab.rectangle([0,0,W,56],fill=(0,0,0)); lab.text((14,10),name,font=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf',30),fill=(255,220,0))
    tiles.append(im.convert('RGB'))
sheet=Image.new('RGB',(W*4+30,H),(0,0,0))
for i,t in enumerate(tiles): sheet.paste(t,(i*(W+10),0))
sheet.save('/home/user/Insta/material/opcoes_fonte.jpg',quality=88)
