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

    elif kind=="balloon":
        p=[path([[256,297],[275,366],[245,418],[266,449],[253,455],[228,419],[259,365],[243,300]],dark),ellipse(256,210,220,246,main),ellipse(213,152,45,73,accent),path([[256,326],[235,348],[277,348]],main),star(362,125,24,light,4)]
    elif kind=="planet":
        p=[ellipse(256,260,280,280,main),ellipse(211,194,61,44,accent),ellipse(295,302,78,52,accent),path([[75,300],[103,263],[194,214],[328,194],[425,206],[445,240],[412,280],[337,317],[209,341],[107,336],[75,300],[113,302],[211,315],[332,289],[403,250],[414,232],[334,224],[205,242],[116,289]],light),star(407,105,30,accent,4),star(104,391,21,light,4)]
    elif kind=="cup":
        p=[ellipse(256,402,310,40,accent),ellipse(360,270,120,115,main),ellipse(360,270,72,65,light),rect(229,286,210,185,48,main),ellipse(229,194,210,56,accent),ellipse(229,194,174,38,"#805445"),heart(229,281,85,light),rect(208,125,13,64,6,accent),rect(254,102,13,70,6,accent)]
    elif kind=="book":
        p=[rect(256,271,286,265,24,main),rect(256,266,259,232,18,accent),rect(188,260,116,209,12,light),rect(324,260,116,209,12,light),rect(256,262,12,225,5,main),path([[315,155],[349,155],[349,234],[332,219],[315,234]],main)]
        for y in (215,251,287,323):
            p += [rect(188,y,73,8,4,accent),rect(324,y,73,8,4,accent)]
    elif kind=="cloud":
        p=[ellipse(256,300,292,125,main),ellipse(164,270,118,123,main),ellipse(249,231,165,165,main),ellipse(338,271,126,126,main),ellipse(213,278,15,20,dark),ellipse(299,278,15,20,dark),ellipse(190,302,33,16,accent),ellipse(322,302,33,16,accent),heart(256,306,30,accent),star(377,146,34,light,4),star(137,165,22,light,4)]
    elif kind=="sun":
        p=[star(256,256,180,accent,12),ellipse(256,256,240,240,main),ellipse(214,246,17,25,dark),ellipse(298,246,17,25,dark),ellipse(199,279,38,17,accent),ellipse(313,279,38,17,accent),heart(256,280,41,light),star(320,162,28,light,4)]
    elif kind=="leaf":
        p=[path([[124,357],[135,250],[200,152],[355,99],[378,237],[343,324],[261,380],[124,357]],main),path([[125,357],[190,269],[265,194],[355,99],[307,220],[220,306],[125,357]],accent),path([[135,374],[174,331],[184,343],[148,388]],dark),star(385,150,29,light,4)]
    elif kind=="umbrella":
        p=[rect(256,316,15,170,7,dark),ellipse(279,391,61,58,dark),ellipse(279,384,32,28,light),path([[101,245],[122,190],[178,142],[256,124],[334,142],[390,190],[411,245],[359,230],[308,245],[256,230],[204,245],[153,230]],main),path([[256,124],[204,166],[178,237],[204,245],[256,230],[308,245],[334,237],[308,166]],accent),ellipse(256,112,23,23,dark)]
    elif kind=="panda":
        p=[ellipse(155,162,99,99,dark),ellipse(357,162,99,99,dark),ellipse(256,267,269,232,light),ellipse(204,243,76,88,dark),ellipse(308,243,76,88,dark),ellipse(204,237,22,29,shine),ellipse(308,237,22,29,shine),ellipse(256,282,32,23,dark),heart(256,323,44,accent),ellipse(174,292,38,18,accent),ellipse(338,292,38,18,accent)]
    elif kind=="butterfly":
        p=[ellipse(173,209,151,145,main),ellipse(339,209,151,145,main),ellipse(185,308,113,119,accent),ellipse(327,308,113,119,accent),ellipse(176,207,69,69,light),ellipse(336,207,69,69,light),ellipse(256,258,37,177,dark),ellipse(256,168,45,45,dark),path([[251,165],[205,112],[215,104],[260,157]],dark),path([[261,165],[307,112],[297,104],[252,157]],dark)]
    elif kind=="snowman":
        p=[ellipse(256,345,222,184,light),ellipse(256,209,179,164,light),rect(256,139,145,25,5,main),rect(256,105,91,67,12,main),rect(256,131,91,17,3,accent),ellipse(223,204,18,22,dark),ellipse(289,204,18,22,dark),path([[252,225],[252,250],[315,236]],"#F59A48"),rect(256,273,169,32,12,accent),rect(312,307,37,77,8,accent),ellipse(256,330,21,21,main),ellipse(256,375,21,21,main)]
    elif kind=="music":
        p=[ellipse(176,349,112,82,main),ellipse(327,310,112,82,main),rect(223,244,20,211,8,main),rect(374,209,20,211,8,main),path([[213,145],[384,104],[384,158],[213,200]],accent),star(139,141,33,light,4),star(403,369,29,accent,4)]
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
    ("balloon","Wish Balloon",15,"#E9799E","#F9C3D7",0),
    ("planet","Ringed Planet",25,"#8479CA","#B9AEED",0),
    ("cup","Cozy Cocoa",25,"#B77A58","#E7BD9F",0),
    ("book","Story Book",25,"#657FC2","#A8B9E6",0),
    ("cloud","Dream Cloud",15,"#C5DDF5","#F2B6D7",0),
    ("sun","Morning Sun",15,"#F3BF54","#F9DB8E",0),
    ("leaf","Spring Leaf",15,"#54A885","#91D3AA",0),
    ("umbrella","Rainy Day",25,"#6C9AC7","#AAD7E7",0),
    ("panda","Bamboo Panda",25,"#58617B","#E8A6B6",0),
    ("butterfly","Meadow Wings",25,"#A27AC6","#D9A6E5",0),
    ("snowman","Snow Friend",25,"#6786B6","#D885A0",0),
    ("music","Melody Notes",15,"#7477C4","#B6A9E9",0),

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
