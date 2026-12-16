import glob, os, subprocess, re
from PIL import Image, ImageOps, ImageDraw, ImageFont
M='/home/user/Insta/material'; S='/tmp/claude-0/s/309191132460/scratchpad/thumbs'; os.makedirs(S,exist_ok=True)
files={}
for f in glob.glob(M+'/lote*/*'):
    n=int(re.match(r'(\d+)',os.path.basename(f)).group(1)); files[n]=f
dups={20:'= 13',33:'= 27'}
W,H=300,420; cols=8
nums=sorted(files); rows=(len(nums)+cols-1)//cols
sheet=Image.new('RGB',(cols*W,rows*H),(20,20,20)); d=ImageDraw.Draw(sheet)
fb=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf',40)
fs=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',24)
for i,n in enumerate(nums):
    f=files[n]; vid=not f.endswith('.jpg')
    if vid:
        t=os.path.join(S,f'{n}.jpg'); dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
        subprocess.run(['ffmpeg','-v','error','-y','-ss',str(dur*0.4),'-i',f,'-frames:v','1',t]); im=Image.open(t)
    else: im=ImageOps.exif_transpose(Image.open(f))
    im=ImageOps.fit(im.convert('RGB'),(W-8,H-8))
    x,y=(i%cols)*W+4,(i//cols)*H+4; sheet.paste(im,(x,y))
    lab=str(n)+(' ▶' if vid else ''); 
    d.rectangle([x,y,x+ (130 if vid else 80),y+52],fill=(0,0,0))
    d.text((x+10,y+4),str(n),font=fb,fill=(255,220,0))
    if vid: d.text((x+70,y+12),'VÍDEO',font=fs,fill=(255,120,120))
    if n in dups: d.rectangle([x,y+H-50,x+W-8,y+H-8],fill=(0,0,0)); d.text((x+10,y+H-46),'repetida '+dups[n],font=fs,fill=(200,200,200))
sheet.save('/home/user/Insta/material/fotos_numeradas.jpg',quality=85); print(sheet.size,len(nums))
