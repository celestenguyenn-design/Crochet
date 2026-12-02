import os, sys, cv2, numpy as np
from PIL import Image
B = sys.argv[1]; OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
IND = os.path.join(B, "print/stickers/individual")
SHEETS = [b.split() for b in open(os.path.join(B, "print/stickers/order.txt")).read().split("---")]
DPI=300; SW, SH = int(6.75*DPI), int(9.25*DPI); GAP=int(.15*DPI); M=int(.08*DPI)
# repeats first from these (freebie-friendly), then the rest of the sheet
PRIO = ["merry-bright","thank-you","happy-mail","frog-merry","sheep-fleece-navidad","otter-merry","one-more-row","made-with-love","handmade-hugs"]
def load(n, s): im = Image.open(os.path.join(IND, n+".png")); return im if s==1 else im.resize((round(im.width*s), round(im.height*s)), Image.LANCZOS)
def pack(names, scale, height_left):
    """rows of stickers at scale; returns rows list until height runs out; names cycled."""
    rows=[]; i=0; used=0
    cache={}
    def get(n):
        if n not in cache: cache[n]=load(n, scale)
        return cache[n]
    while True:
        row=[]; w=M
        while True:
            n=names[i % len(names)]; im=get(n)
            if w + im.width + (GAP if row else 0) > SW - M: break
            row.append((n,im)); w += im.width + (GAP if len(row)>1 else 0); i+=1
        if not row: break
        h=max(im.height for _,im in row)
        if used + h + (GAP if rows else 0) > height_left: break
        used += h + (GAP if rows else 0); rows.append(row)
    return rows, used, i
report=[]
for si, base in enumerate(SHEETS, 1):
    rep = [n for n in PRIO if n in base] + [n for n in base if n not in PRIO]
    seq = base + rep*10
    best=None
    for k in range(0,21):
        sc=(1.0 if si<4 else .88)-k*.01
        if sc<.80: break
        r_,u_,c_=pack(seq, sc, SH-2*M)
        n_=sum(len(r) for r in r_)
        if n_>=len(base) and (best is None or n_>best[0]+ (1 if best else 0)): best=(n_,sc,r_,u_)
    _,scale,rows,used=best
    print('sheet',si,'scale',scale)
    # mini row(s) in leftover height
    left = SH-2*M-used-GAP
    mini=[]
    if left > .9*DPI:
        ms = min(1.0, left/ (2.41*DPI)) * .99
        ms = min(ms, scale*.75)
        mrows, mused, mc = pack(rep*10, ms, left)
        mini=mrows if ms>=.6 else []
    allrows = rows + mini
    total = sum(r_h for r_h in [max(im.height for _,im in r) for r in allrows]) + GAP*(len(allrows)-1)
    y = (SH-total)//2
    sheet = Image.new("RGBA",(SW,SH),(0,0,0,0)); place=[]
    for r in allrows:
        h=max(im.height for _,im in r); ws=sum(im.width for _,im in r)
        g=(SW-ws)//(len(r)+1); x=g
        for n,im in r:
            yy=y+(h-im.height)//2; sheet.alpha_composite(im,(x,yy)); place.append((n,im,x,yy)); x+=im.width+g
        y+=h+GAP
    # overlap check
    a=np.zeros((SH,SW),np.uint8)
    for n,im,x,yy in place:
        m=(np.array(im)[:,:,3]>0).astype(np.uint8); a[yy:yy+im.height,x:x+im.width]+=m
    assert a.max()<=1, f"overlap sheet {si}"
    sheet.save(os.path.join(OUT,f"freebie-sheet-{si}-6.75x9.25in.png"),dpi=(DPI,DPI))
    pv=Image.new("RGBA",(SW,SH),(238,232,238,255)); pv.alpha_composite(sheet); arr=np.array(pv)
    for n,im,x,yy in place:
        cs,_=cv2.findContours((np.array(im)[:,:,3]>0).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(arr,[c+np.array([x,yy]) for c in cs],-1,(150,150,160,255),3)
    Image.fromarray(arr).convert("RGB").resize((SW//3,SH//3),Image.LANCZOS).save(os.path.join(OUT,f"preview-{si}.png"))
    report.append(f"sheet {si}: {len(base)} -> {len(place)} stickers ({sum(len(r) for r in mini)} mini)")
print("\n".join(report))
