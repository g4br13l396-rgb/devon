import cv2, numpy as np, sys
src=cv2.imread(sys.argv[1]).astype(np.float32)
N=1254;c=(N-1)/2
yy,xx=np.mgrid[0:N,0:N].astype(np.float32)
dx,dy=xx-c,yy-c
A=528.0;n=8
se=(np.abs(dx)**n+np.abs(dy)**n)**(1/n)
inside=se<A
out=src.copy()
# riempi fuori dal vecchio telaio prolungando il contenuto (righe a sx/dx, colonne in alto/basso)
hor=np.abs(dx)>=np.abs(dy)
bx=np.clip(A**n-np.abs(dy)**n,0,None)**(1/n)-14
by=np.clip(A**n-np.abs(dx)**n,0,None)**(1/n)-14
sx=np.where(hor,np.sign(dx)*bx+c,xx); sy=np.where(hor,yy,np.sign(dy)*by+c)
fill=cv2.remap(src,sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_LINEAR)
d=np.where(hor,np.abs(dx)-bx,np.abs(dy)-by)
k=np.clip(1-d/150,0.18,1)[...,None]
m=(~inside)[...,None]
out=np.where(m,fill*k,src)
# ammorbidisci il passaggio
blend=cv2.GaussianBlur(inside.astype(np.float32),(15,15),0)[...,None]
out=out*(1-0)+0
cv2.imwrite(sys.argv[2],np.clip(out,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,90])

# lunetta circolare in acciaio (coordinate di uscita)
R=np.hypot(dx,dy); th=np.arctan2(dy,dx)
Ro,Ri=627,584
rng=np.random.default_rng(3)
# spazzolatura circolare: rumore funzione del raggio
rad=rng.normal(0,1,700); rad=cv2.GaussianBlur(rad.reshape(1,-1),(1,1),0).ravel()
ang=rng.normal(0,1,4096); ang=np.convolve(ang,np.ones(40)/40,'same')*3
br=rad[np.clip(R,0,699).astype(int)]*7+ang[((th+np.pi)/(2*np.pi)*4095).astype(int)]*6
t=(R-Ri)/(Ro-Ri)
base=120+80*np.cos(2*(th+0.6))+28*np.cos(th-2.2)
prof=np.interp(t,[0,.05,.12,.45,.55,.88,.95,1],[40,235,120,200,110,190,245,50])
val=0.55*base+0.45*prof+br
val=np.clip(val,0,255)
ring=(R>=Ri)&(R<=Ro)
img=np.zeros((N,N,4),np.float32)
img[...,0]=val*0.99;img[...,1]=val*1.0;img[...,2]=val*1.03
alpha=np.zeros((N,N),np.float32)
alpha[ring]=1
# antialias bordi
alpha=np.clip(np.minimum(R-Ri+1,Ro-R+1),0,1)*ring+alpha*0
alpha=np.where((R>=Ri-1)&(R<=Ro+1),np.clip(np.minimum(R-Ri+1,Ro-R+1),0,1),0)
# ombra interna sul quadrante
sh=np.where(R<Ri,np.clip(1-(Ri-R)/30,0,1)**1.6*0.85,0)
a=np.maximum(alpha,sh)
col=np.where((alpha>0)[...,None],img[...,:3],0)
rgba=np.dstack([col[...,2],col[...,1],col[...,0],a*255]).astype(np.uint8)  # BGRA for cv2
cv2.imwrite(sys.argv[3],rgba)
