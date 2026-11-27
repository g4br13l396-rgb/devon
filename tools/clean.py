import cv2, numpy as np, sys
im=cv2.imread(sys.argv[1])
g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
mask=np.zeros(g.shape,np.uint8)
boxes=[(95,480,192,630),(255,470,432,630),(560,505,632,615),(705,505,780,615),
 (870,470,1150,630),(730,192,810,292),(835,305,910,405),(930,135,1005,230),
 (435,895,470,990),(525,898,600,990),(240,862,392,945),(280,1032,358,1075),(995,918,1092,990),(875,915,975,992)]
for x0,y0,x1,y1 in boxes:
    sub=g[y0:y1,x0:x1]
    m=(sub>95).astype(np.uint8)*255
    mask[y0:y1,x0:x1]=np.maximum(mask[y0:y1,x0:x1],m)
mask=cv2.dilate(mask,np.ones((7,7),np.uint8))
out=cv2.inpaint(im,mask,9,cv2.INPAINT_TELEA)
# darken the inpainted patches slightly so no grey smudge remains
dark=cv2.addWeighted(out,0.55,np.zeros_like(out),0.45,0)
mb=cv2.GaussianBlur(mask,(9,9),0).astype(np.float32)[...,None]/255
out=(out*(1-mb)+dark*mb).astype(np.uint8)
# RAZOR: rifai la fascia con metallo spazzolato sintetico
x0,y0,x1,y1=208,240,610,288
reg=out[y0:y1,x0:x1].astype(np.float32)
gg=reg.mean(axis=2)
rng=np.random.default_rng(1)
new=np.empty_like(reg)
for r in range(y1-y0):
    row=gg[r]; ref=np.percentile(row,80)
    ok=row>ref-25
    med=np.median(reg[r][ok],axis=0)
    new[r]=med
noise=rng.normal(0,1,(y1-y0,x1-x0)).astype(np.float32)
noise=cv2.GaussianBlur(noise,(61,1),0)*28
new+=noise[...,None]
w=np.ones((y1-y0,x1-x0),np.float32)
w[:,:12]=np.linspace(0,1,12);w[:,-12:]=np.linspace(1,0,12)
w[:4,:]*=np.linspace(0,1,4)[:,None];w[-4:,:]*=np.linspace(1,0,4)[:,None]
out[y0:y1,x0:x1]=np.clip(reg*(1-w[...,None])+new*w[...,None],0,255).astype(np.uint8)
cv2.imwrite(sys.argv[2],out)
