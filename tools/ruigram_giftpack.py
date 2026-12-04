#!/usr/bin/env python3
"""Deterministic, original RuiGram vector gift pack. No external art/assets."""
import json
import math
import sys
import zipfile
from pathlib import Path


def static(k):
    return {"a": 0, "k": k}


def rgba(h):
    h = h.lstrip("#")
    return [int(h[i:i+2], 16)/255 for i in (0, 2, 4)] + [1]


def transform():
    return {"ty":"tr","nm":"Transform","p":static([0,0]),"a":static([0,0]),"s":static([100,100]),"r":static(0),"o":static(100),"sk":static(0),"sa":static(0)}


def group(shape, color, name):
    return {"ty":"gr","nm":name,"hd":False,"it":[shape,{"ty":"fl","nm":"Fill","hd":False,"r":1,"c":static(rgba(color)),"o":static(100)},transform()]}


def ellipse(x,y,w,h,c):
    return group({"ty":"el","nm":"Ellipse","hd":False,"d":1,"p":static([x,y]),"s":static([w,h])},c,"Ellipse")


def rect(x,y,w,h,r,c):
    return group({"ty":"rc","nm":"Rectangle","hd":False,"d":1,"p":static([x,y]),"s":static([w,h]),"r":static(r)},c,"Rectangle")


def path(points,c):
    zero=[[0,0] for _ in points]
    return group({"ty":"sh","nm":"Path","hd":False,"ks":static({"v":points,"i":zero,"o":zero,"c":True})},c,"Path")


def star(x,y,r,c,n=5):
    return path([[x+math.cos(-math.pi/2+i*math.pi/n)*r*(1 if i%2==0 else .44),y+math.sin(-math.pi/2+i*math.pi/n)*r*(1 if i%2==0 else .44)] for i in range(2*n)],c)


def heart(x,y,s,c):
    pts=[]
    for i in range(64):
        t=i*2*math.pi/64
        pts.append([x+s*16*math.sin(t)**3/32,y-s*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/32])
    return path(pts,c)


def art(kind,main,accent,variant=0):
    dark="#273047"; light="#FFF4E1"; shine="#FFFFFF"
    if kind=="bear":
        p=[ellipse(175,151,87,87,main),ellipse(337,151,87,87,main),ellipse(175,151,52,52,accent),ellipse(337,151,52,52,accent),ellipse(256,351,202,176,main),ellipse(174,328,93,110,main),ellipse(338,328,93,110,main),ellipse(192,407,90,75,accent),ellipse(320,407,90,75,accent),ellipse(256,224,234,184,main),ellipse(256,261,116,76,light),ellipse(211,219,24,30,dark),ellipse(301,219,24,30,dark),ellipse(256,247,34,23,dark),heart(256,349,104,accent)]
    elif kind=="duck":
        p=[ellipse(257,328,240,153,main),ellipse(171,283,94,92,main),ellipse(281,204,182,162,main),ellipse(265,331,125,78,accent),ellipse(325,194,25,30,dark),ellipse(331,188,8,8,shine),ellipse(365,238,104,48,"#F59A48"),rect(365,243,79,6,3,"#C06D32")]
    elif kind=="heart":
        p=[heart(256,263,300,main),heart(230,225,172,accent),ellipse(197,195,53,22,light),star(365,141,32,shine,4)]
    elif kind=="box":
        p=[rect(256,305,245,184,24,main),rect(256,222,279,65,18,accent),rect(256,305,46,186,5,light),rect(256,222,46,65,5,light),ellipse(204,167,105,66,accent),ellipse(308,167,105,66,accent),ellipse(209,167,50,27,main),ellipse(303,167,50,27,main),ellipse(256,189,43,43,light)]
    elif kind=="rose":
        p=[rect(256,330,21,171,10,"#479B76"),path([[256,345],[154,300],[176,363],[256,376]],"#5BC48D"),path([[256,380],[350,324],[345,385],[256,407]],"#368662"),ellipse(256,230,190,155,main),ellipse(196,204,105,109,accent),ellipse(317,204,105,109,accent),ellipse(256,180,130,110,main),ellipse(256,218,122,93,accent),ellipse(256,206,62,54,main),ellipse(239,191,31,15,light)]
    elif kind=="star":
        p=[star(256,258,166,main),star(256,254,123,accent),star(256,252,89,main),star(202,189,25,light,4),star(349,120,26,shine,4)]
    elif kind=="cake":
        p=[ellipse(256,383,300,36,"#B7C7DE"),rect(256,302,236,145,28,main),rect(256,263,240,52,22,accent),ellipse(256,244,240,52,light),rect(256,324,235,21,8,accent)]
        for x in (194,256,318):
            p += [rect(x,202,19,80,5,"#F4B6CF"),ellipse(x,151,22,39,"#FFD06D"),ellipse(x,157,9,20,light)]
    elif kind=="gem":
        p=[path([[256,405],[104,220],[159,135],[353,135],[408,220]],main),path([[104,220],[159,135],[207,220]],accent),path([[159,135],[353,135],[303,220],[207,220]],light),path([[353,135],[408,220],[303,220]],accent),path([[104,220],[207,220],[256,405]],accent),path([[303,220],[408,220],[256,405]],dark),path([[207,220],[303,220],[256,405]],main),star(353,150,38,shine,4)]
    elif kind=="rocket":
        p=[path([[183,310],[129,385],[218,356]],accent),path([[329,310],[383,385],[294,356]],accent),path([[256,447],[216,351],[296,351]],"#FBB86B"),path([[256,414],[240,351],[272,351]],light),path([[256,86],[194,169],[183,300],[217,353],[295,353],[329,300],[318,169]],main),path([[256,86],[194,169],[318,169]],accent),ellipse(256,233,92,92,dark),ellipse(256,233,66,66,"#9DE5F0"),ellipse(241,215,22,16,shine)]
    elif kind=="moon":
        p=[ellipse(256,256,300,300,main),ellipse(206,220,53,53,accent),ellipse(302,298,72,72,accent),ellipse(205,337,32,32,accent),ellipse(314,167,26,26,accent),ellipse(256,256,0,0,main),star(402,105,42,light,4),star(115,380,25,shine,4)]
    elif kind=="cat":
        p=[path([[148,205],[125,101],[227,164]],main),path([[364,205],[387,101],[285,164]],main),path([[159,177],[149,137],[200,168]],accent),path([[353,177],[363,137],[312,168]],accent),ellipse(256,275,252,223,main),ellipse(210,257,35,43,dark),ellipse(302,257,35,43,dark),ellipse(199,247,11,11,shine),ellipse(291,247,11,11,shine),path([[240,293],[272,293],[256,310]],accent),ellipse(180,303,38,19,accent),ellipse(332,303,38,19,accent),rect(256,384,132,22,11,accent),ellipse(256,402,32,32,light)]
    elif kind=="trophy":
        p=[ellipse(151,222,110,117,accent),ellipse(361,222,110,117,accent),ellipse(151,222,68,72,light),ellipse(361,222,68,72,light),path([[159,150],[353,150],[335,266],[292,316],[220,316],[177,266]],main),rect(256,334,30,82,8,accent),rect(256,385,146,34,10,main),rect(256,410,191,32,8,dark),star(256,223,49,light)]
    else:
        raise ValueError(kind)
    if variant:
        p += [star(395,344,22,light,4),star(113,148,19,shine,4)]
    return p


def animation(name,shapes,bob=True):
    position=static([256,256,0])
    if bob:
        position={"a":1,"k":[
            {"t":0,"s":[256,256,0],"i":{"x":.42,"y":1},"o":{"x":.58,"y":0}},
            {"t":30,"s":[256,244,0],"i":{"x":.42,"y":1},"o":{"x":.58,"y":0}},
            {"t":60,"s":[256,256,0]}]}
    return {"v":"5.7.4","fr":30,"ip":0,"op":60,"w":512,"h":512,"nm":name,"ddd":0,"assets":[],
        "layers":[{"ddd":0,"ind":1,"ty":4,"nm":name,"sr":1,"ks":{"o":static(100),"r":static(0),"p":position,"a":static([256,256,0]),"s":static([100,100,100])},"ao":0,
        "shapes":list(reversed(shapes)),"ip":0,"op":60,"st":0,"bm":0}]}


ITEMS=[
    ("heart","Velvet Heart",15,"#EB6A89","#F8A8BD",0),
    ("box","Ribbon Box",25,"#658EDC","#9CB7F4",0),
    ("rose","Garden Rose",25,"#C75476","#F28CA4",0),
    ("star","Little Star",15,"#E7B652","#FFD77D",0),
    ("bear","Pocket Bear",50,"#B17C52","#DFA984",10000),
    ("duck","Sunny Duck",50,"#E7B84E","#F9D887",10000),
    ("cake","Party Cake",75,"#D882B2","#F8BFDB",5000),
    ("gem","Prism Gem",100,"#5F96DA","#B5DAFF",4000),
    ("rocket","Orbit Rocket",100,"#C4D9EB","#7485C8",4000),
    ("moon","Lunar Charm",75,"#95A4CB","#C6D0EE",6000),
    ("cat","Cloud Cat",50,"#A6A1C9","#E4B7D0",8000),
    ("trophy","Victory Cup",150,"#E0A944","#F7D88D",2500),
]
BACKDROPS=[
    {"name":"Ocean","center":"#5998D4","edge":"#245489","pattern":"#173B69","text":"#FFFFFF","permille":500},
    {"name":"Orchid","center":"#B288DD","edge":"#61458D","pattern":"#47336D","text":"#FFFFFF","permille":300},
    {"name":"Mint","center":"#62BDAA","edge":"#28796E","pattern":"#205D56","text":"#FFFFFF","permille":200},
]


def write_pack(output):
    files={}
    def add(name,obj):
        files[name]=json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode()
        return name
    patterns=[
        {"name":"Spark","animation":add("patterns/spark.json",animation("Spark",[star(256,256,155,"#FFFFFF",4)],False)),"permille":600},
        {"name":"Orbit","animation":add("patterns/orbit.json",animation("Orbit",[ellipse(256,256,224,224,"#FFFFFF"),ellipse(256,256,148,148,"#B6C5D8"),ellipse(256,256,76,76,"#FFFFFF")],False)),"permille":400},
    ]
    gifts=[]
    for kind,title,price,main,accent,supply in ITEMS:
        slug="rui-"+kind
        g={"id_slug":slug,"title":title,"stars":price,"convert_stars":price//2,
           "base_animation":add(slug+"/base.json",animation(title,art(kind,main,accent)))}
        if supply:
            g.update(limited=True,availability_total=supply,resell_min_stars=price)
            models=[]
            for name,m,a,weight,index in [("Classic",main,accent,650,0),("Aurora","#6C91DE","#B1D7F2",250,1),("Sunset","#D98579","#F6C39C",100,2)]:
                models.append({"name":name,"animation":add(slug+"/"+name.lower()+".json",animation(title+" "+name,art(kind,m,a,index))),"permille":weight})
            g["upgrade"]={"upgrade_stars":25,"supply_total":supply,"slug_prefix":slug,"models":models,"patterns":patterns,"backdrops":BACKDROPS}
        gifts.append(g)
    add("pack.json",{"pack_name":"RuiGram Originals","author":"RuiGram","description":"Original animated gifts. In-app points only; not blockchain assets.","icon":"rui-bear","gifts":gifts})
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,data)
    print(f"{output}: {len(gifts)} gifts, {sum('upgrade' in g for g in gifts)} upgradeable, {len(files)-1} animations")


if __name__=="__main__":
    write_pack(sys.argv[1] if len(sys.argv)>1 else "dist/ruigram-originals.zip")
