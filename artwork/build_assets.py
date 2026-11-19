"""Editable original illustration sources. Development: Pillow + librsvg/Cairo.

Run from anywhere: python artwork/build_assets.py
The app itself just loads the bundled PNGs with Tkinter (no extra packages).
"""

from pathlib import Path
import ctypes as C
import ctypes.util
from io import BytesIO
import math
import random
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets"
SOURCE = Path(__file__).parent / "svg"
G = "#244c3b"
SKIN = "#d7a680"
SHIRT = "#39785c"
PANTS = "#274638"


def rasterize(svg):
    """Render the editable vectors at 4x size before making the bundled PNGs."""
    rsvg=C.CDLL(ctypes.util.find_library("rsvg-2"))
    cairo=C.CDLL(ctypes.util.find_library("cairo"))
    objects=C.CDLL(ctypes.util.find_library("gobject-2.0"))
    rsvg.rsvg_handle_new_from_data.argtypes=[C.c_char_p,C.c_size_t,C.c_void_p]
    rsvg.rsvg_handle_new_from_data.restype=C.c_void_p
    rsvg.rsvg_handle_render_cairo.argtypes=[C.c_void_p,C.c_void_p]
    rsvg.rsvg_handle_render_cairo.restype=C.c_int
    cairo.cairo_image_surface_create.argtypes=[C.c_int,C.c_int,C.c_int]
    cairo.cairo_image_surface_create.restype=C.c_void_p
    cairo.cairo_create.argtypes=[C.c_void_p];cairo.cairo_create.restype=C.c_void_p
    cairo.cairo_scale.argtypes=[C.c_void_p,C.c_double,C.c_double]
    cairo.cairo_surface_write_to_png_stream.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p]
    cairo.cairo_destroy.argtypes=[C.c_void_p]
    cairo.cairo_surface_destroy.argtypes=[C.c_void_p]
    objects.g_object_unref.argtypes=[C.c_void_p]
    data=svg.encode();handle=rsvg.rsvg_handle_new_from_data(data,len(data),None)
    if not handle: raise ValueError("Invalid SVG illustration.")
    surface=cairo.cairo_image_surface_create(0,800,560)
    context=cairo.cairo_create(surface)
    chunks=[]
    @C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(C.c_ubyte),C.c_uint)
    def write_png(_, pointer, length):
        chunks.append(C.string_at(pointer,length));return 0
    try:
        cairo.cairo_scale(context,4,4)
        if not rsvg.rsvg_handle_render_cairo(handle,context): raise ValueError("Could not render illustration.")
        if cairo.cairo_surface_write_to_png_stream(surface,write_png,None): raise ValueError("Could not export illustration.")
        return Image.open(BytesIO(b"".join(chunks))).convert("RGBA")
    finally:
        cairo.cairo_destroy(context);cairo.cairo_surface_destroy(surface);objects.g_object_unref(handle)


def path(d, fill="none", stroke=None, width=2, **attrs):
    options = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<path d="{d}" fill="{fill}" stroke="{stroke or "none"}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {options}/>'


def ellipse(x,y,rx,ry,fill,stroke=None,width=1,**attrs):
    options=" ".join(f'{k.replace("_", "-")}="{v}"' for k,v in attrs.items())
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke or "none"}" stroke-width="{width}" {options}/>'


def rect(x,y,w,h,fill,r=3,stroke=None,width=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke or "none"}" stroke-width="{width}"/>'


def line(points, color=G, width=3):
    return path("M"+" L".join(f"{x},{y}" for x,y in points),stroke=color,width=width)


def plate():
    return ellipse(100,100,79,27,"#cedece")+ellipse(100,96,79,27,"#fcfdf8", "#becfbe",1.5)+ellipse(100,95,63,19,"#f1f3e9")


def leaf(x,y,angle=0):
    return f'<g transform="translate({x},{y}) rotate({angle})">'+path("M0,0 Q4,-19 25,-13 Q20,2 0,0", "#4f8954")+path("M2,-1 L19,-10",stroke="#a4c181",width=1.2)+"</g>"


def bowl(contents, rim="#dfe8d8"):
    return ellipse(100,115,56,9,"#c6d8c6",opacity=".4")+path("M35,72 Q39,122 100,125 Q161,122 165,72 Z","#f9fbf7","#b9cfbe",1.5)+path("M119,81 Q155,86 155,101 Q145,116 120,120",stroke="#d8e4d5",width=5)+ellipse(100,72,65,25,rim,"#adc6af",1.5)+contents+path("M36,75 Q100,109 164,75",stroke="#bdd0ba",width=2)


def food(kind):
    s = ""
    if kind in ("apple","orange","pear"):
        if kind=="apple":
            s += path("M101,39 C73,20 45,44 48,74 C50,106 73,121 96,112 C121,123 151,99 153,72 C154,40 130,27 109,39 Z","url(#red)","#b94437",1.5)
            s += path("M65,52 Q55,70 63,83",stroke="#f8b6a0",width=6)
            s += path("M101,41 Q103,23 113,15",stroke="#775640",width=5)+leaf(108,30,0)
        elif kind=="orange":
            s += ellipse(92,76,46,44,"url(#orange)","#cf7a22",1.5)+leaf(92,33,-8)
            for x,y in ((65,57),(78,88),(104,51),(115,87),(59,77),(93,105)): s += ellipse(x,y,1.3,1.3,"#d28c35")
            s += ellipse(139,92,26,27,"#fff1c6","#e7a144",3)
            for angle in range(0,360,45):
                x,y=139+22*math.cos(math.radians(angle)),92+23*math.sin(math.radians(angle))
                s += path(f"M139,92 L{x},{y}",stroke="#f5af44",width=12)
            s += ellipse(139,92,3,3,"#fff4d0")
        else:
            s += path("M94,29 C75,30 79,56 65,69 C40,95 61,120 101,119 C141,118 158,95 132,69 C118,54 123,32 106,29 Z","url(#pear)","#8ca24a",1.5)
            s += path("M100,30 L104,15",stroke="#806448",width=4)+leaf(103,22)
            s += path("M78,75 Q64,94 76,104",stroke="#e4eeb0",width=5)
            for x,y in ((90,77),(117,93),(100,105),(110,69)): s+=ellipse(x,y,1,1,"#94a85a")
    elif kind=="banana":
        s += path("M42,47 C57,101 116,120 161,63 L151,46 C121,87 79,83 55,37 Z","url(#yellow)","#c69b39",1.5)
        s += path("M53,49 Q91,105 151,61",stroke="#ffe795",width=4)
        s += path("M46,45 L40,32 L48,29 L56,39", "#8d7042")+path("M151,47 L161,44 L165,54 L160,63","#8d7042")
    elif kind in ("berries","grapes"):
        if kind=="berries":
            for x,y,scale in ((65,78,1),(112,81,1.05),(95,44,.8)):
                s += f'<g transform="translate({x},{y}) scale({scale})">'+path("M-23,-16 C-43,0 -15,36 0,39 C15,31 38,2 23,-16 C11,-30 -7,-29 -23,-16","url(#red)","#b04439",1)
                s += path("M0,-24 L-23,-28 L-9,-17 L-16,-9 L1,-16 L17,-10 L12,-21 L26,-27 Z","#54854e")
                for xx,yy in ((-14,-4),(2,0),(14,-2),(-8,11),(7,15),(0,26)): s+=ellipse(xx,yy,1.2,2,"#f7d28a")
                s += "</g>"
        else:
            for x,y in ((72,52),(101,45),(126,61),(63,78),(92,74),(120,88),(86,103)):
                s += ellipse(x,y,17,18,"url(#purple)","#6c4d86",1)+ellipse(x-5,y-6,4,3,"#c4a9d6",opacity=".7")
            s += path("M96,38 Q100,23 113,15 M100,28 L75,39",stroke="#6e8551",width=4)+leaf(106,27)
    elif kind=="watermelon":
        s += path("M36,48 Q99,157 166,48 Z","#568d55","#396d40",2)
        s += path("M43,49 Q99,140 159,49 Z","#dbe7ae")+path("M49,50 Q99,128 153,50 Z","url(#red)")
        for x,y in ((70,65),(94,77),(117,80),(135,63),(104,99)): s+=ellipse(x,y,2,4,"#613b2b")
    elif kind=="pineapple":
        s+=path("M98,44 L66,12 L88,27 L91,7 L106,28 L121,8 L120,31 L143,20 L126,47 Z","#5d934f","#3f743f",1)
        s+=path("M78,44 Q59,56 64,100 Q70,126 103,125 Q139,122 141,96 Q143,54 124,44 Z","url(#yellow)","#b28e3c",2)
        s+='<defs><clipPath id="pineappleBody"><path d="M78,44 Q59,56 64,100 Q70,126 103,125 Q139,122 141,96 Q143,54 124,44 Z"/></clipPath></defs><g clip-path="url(#pineappleBody)">'
        for n in range(5):
            s+=path(f"M{65+n*16},48 L{48+n*16},117 M{67+n*16},119 L{50+n*16},50",stroke="#b59143",width=1.2)
        s+='</g>'
        s+=path("M152,75 L174,109 L143,122 L124,94 Z","#ffd96c","#d5b257",2)
    elif kind in ("oats","rice","brown_rice","quinoa","cereal","beans","pasta","salad","popcorn","bowl"):
        contents=""
        base={"oats":"#d9bd8a","rice":"#f4f2dd","brown_rice":"#bfa273","quinoa":"#dfd2a2","cereal":"#bd8d4e","beans":"#604139","pasta":"#efc56a","salad":"#6e9b56","popcorn":"#f3e6c2","bowl":"#eadcb9"}[kind]
        contents+=ellipse(100,71,60,22,base)
        rng=random.Random(kind)
        for n in range(100):
            x=rng.uniform(46,154); y=rng.uniform(50,92)
            if ((x-100)/56)**2+((y-71)/21)**2 > 1: continue
            if kind=="salad":
                contents+=ellipse(x,y,8,5,("#8aac64","#4f7f43","#b4c982")[n%3])
                if n%4==0: contents+=ellipse(x,y,5,4,"#d77b57")
            elif kind=="pasta":
                contents+=path(f"M{x-4},{y-3} Q{x+5},{y+8} {x+10},{y-1}",stroke="#ffe09b",width=4)
            elif kind=="beans": contents+=ellipse(x,y,6,4,("#775648","#4f3830","#89604e")[n%3])+path(f"M{x},{y-2} L{x-1},{y+2}",stroke="#a57d65",width=.7)
            elif kind=="popcorn": contents+=ellipse(x,y,6,5,"#fff4d1", "#e2d2a2",.5)+ellipse(x+3,y-3,4,4,"#fff8df")
            elif kind=="cereal": contents+=ellipse(x,y,5,3,"#e0b96d","#a67b40",.8)+ellipse(x,y,2,1.5,"#f5ead0")
            else: contents+=ellipse(x,y,3.5 if kind!="quinoa" else 2,1.6,"#fff6dc" if kind!="brown_rice" else "#dfc395", "#b5a47b", .3)
        if kind=="bowl":
            contents+=path("M64,52 L96,57 L89,79 L61,70 Z","#ce9862","#ac794b",1)+path("M72,54 L70,72 M82,55 L79,76",stroke="#92643a",width=2)
            for x,y in ((121,61),(135,66),(116,76)):contents+=ellipse(x,y,10,7,"#60915c")
            contents+=ellipse(101,58,7,5,"#d66e54")
        s+=bowl(contents)
        if kind in ("oats","cereal"): s+=path("M143,64 L174,28",stroke="#9cafa3",width=5)+ellipse(142,66,8,4,"#c8d6c7")
    elif kind=="eggs":
        s+=plate()
        for x,y in ((75,80),(124,83)):
            s+=path(f"M{x-27},{y-4} C{x-25},{y-28} {x+18},{y-30} {x+29},{y-6} C{x+44},{y+20} {x-36},{y+27} {x-27},{y-4}","#fffdf2","#e3e2cc",1)
            s+=ellipse(x+2,y,14,13,"url(#orange)","#e4ac34",1)+ellipse(x-2,y-4,5,3,"#ffeaa0")
        s+=leaf(144,104,-10)
    elif kind in ("toast","sandwich"):
        s+=plate()
        if kind=="toast":
            for dx,dy in ((-18,-9),(19,8)):
                s+=f'<g transform="translate({dx},{dy}) rotate(-8 100 85)">'+path("M68,67 C58,43 77,32 92,39 C105,30 129,44 120,65 L122,111 L69,111 Z","#b88751","#946838",2)+path("M74,65 C68,49 80,43 93,48 C107,40 120,49 114,65 L116,104 L75,104 Z","#ecd1a0")
                for x,y in ((84,69),(99,79),(88,93),(106,96)):s+=ellipse(x,y,1.3,1.2,"#c7a974")
                s+='</g>'
        else:
            s+=path("M47,84 L111,40 L161,86 L101,123 Z","#bb8953","#966b3c",1.5)+path("M48,76 L109,33 L162,78 L103,116 Z","#f0dfb3","#b88955",3)
            s+=path("M48,83 L102,117 L163,84",stroke="#568b4c",width=8)+path("M51,89 L102,123 L159,90",stroke="#d29e8d",width=5)
            for n in range(9): s+=ellipse(80+n*6,65+(n*11%25),1,1.7,"#d3bb88")
    elif kind=="bagel":
        s+=plate()+ellipse(100,84,55,30,"#b57e42")+ellipse(100,74,55,32,"url(#bread)","#a8773d",1)+ellipse(100,73,15,11,"#8b673c")+ellipse(100,77,12,7,"#f0ebd7")
        for n in range(33):
            a=n*.9;x=100+39*math.cos(a);y=73+20*math.sin(a)
            s+=ellipse(x,y,1,2,"#fff0bc")
    elif kind=="pancakes":
        s+=plate()
        for y in (95,84,73):s+=ellipse(100,y,53,22,"#b88347","#a2733e",1)+ellipse(100,y-4,53,20,"url(#bread)")
        s+=path("M74,60 Q108,45 129,67 Q140,77 130,88 Q125,100 119,78 Q111,72 94,79 Q80,80 74,60","#bd8a48",opacity=".8")+path("M88,52 L110,48 L121,60 L98,66 Z","#f7dd80","#d1b65c",1)
    elif kind in ("chicken","salmon","tuna","tofu","cheese","bar"):
        s+=plate()
        if kind=="chicken":
            s+=path("M49,92 C48,69 80,40 113,48 C140,55 165,80 147,100 C133,121 72,113 49,92","url(#bread)","#af7b48",2)
            for n in range(5):s+=path(f"M{66+n*15},68 L{82+n*13},100",stroke="#926039",width=3)
            s+=leaf(147,104,20)
        elif kind=="salmon":
            s+=path("M48,78 L121,43 L159,80 L91,117 Z","#9a7460","#89624e",1)+path("M48,72 L121,37 L159,74 L91,109 Z","#ed9c7e","#d37e60",1.5)
            for n in range(6):s+=path(f"M{61+n*13},{72-n*6} Q{88+n*10},72 {88+n*10},{98-n*6}",stroke="#fbd9bb",width=2)
            s+=ellipse(148,100,15,13,"#f5df83","#ddc05e",2)+leaf(51,103)
        elif kind=="tuna":
            s+=path("M57,62 L57,100 Q100,124 144,100 L144,62 Z","#c1d0c6","#8da795",2)+ellipse(101,62,44,19,"#e3ccb5","#8ca390",3)
            for n in range(21):s+=path(f"M{69+n*13%64},{54+n*7%17} l10,4 l-6,4 Z",("#c99f8b","#e1bda4","#b99483")[n%3])
            s+=ellipse(156,47,26,18,"#e2e9e0","#96b09e",2)+ellipse(156,47,10,6,"none","#96b09e",2)
        elif kind=="tofu":
            for x,y in ((62,71),(99,61),(115,91)):
                s+=path(f"M{x-18},{y-12} l26,-10 l22,15 l-26,11 Z","#fff4d7","#d4c9ab",1)+path(f"M{x-18},{y-12} l22,16 v24 l-22,-15 Z","#e2d3ad")+path(f"M{x+4},{y+4} l26,-11 v22 l-26,13 Z","#efe3c4")
                for j in range(3):s+=ellipse(x+j*4,y+8,1,1,"#bfb28d")
        elif kind=="cheese":
            s+=path("M47,88 L135,46 L158,96 L71,121 Z","#d8aa42","#b58d35",1.5)+path("M47,66 L135,31 L158,74 L71,102 Z","#f0ce65","#c5a04a",1.5)+path("M47,66 L71,102 L71,121 L47,88 Z","#dfb34b")
            for x,y,r in ((88,67,7),(127,64,6),(115,89,4),(145,89,5)):s+=ellipse(x,y,r,r*.7,"#c99a36")
        else:
            s+=path("M44,72 L134,45 L160,80 L69,112 Z","#aa7e4f","#8b643f",2)+path("M44,63 L134,36 L160,70 L69,102 Z","#d4b67e","#ac8b56",1.5)
            for n in range(40):s+=ellipse(58+n*23%86,56+n*17%29,2.5,1.6,("#eed69c","#976d45","#c39b62")[n%3])
    elif kind=="potato":
        s+=plate()+ellipse(100,84,58,34,"#aa7e4e","#8c683f",1.5)+path("M53,80 Q99,45 151,79 Q106,120 53,80","#f2deb0","#c5ac74",1.5)
        s+=path("M64,82 Q100,64 139,81 Q99,99 64,82","#fff0c7")+rect(92,74,20,12,"#f2d471",1)
        for x,y in ((66,78),(127,83),(91,92),(118,74)):s+=path(f"M{x},{y} l6,-2",stroke="#7e9c55",width=2)
    elif kind=="broccoli":
        s+=path("M88,70 L111,69 L120,119 L81,119 Z","#88aa63","#658d51",1.5)+path("M97,99 L70,67 M103,94 L130,67",stroke="#88aa63",width=12)
        for x,y,r in ((60,62,20),(82,45,23),(107,37,23),(131,54,24),(102,64,22)):
            s+=ellipse(x,y,r,r*.86,"#548953","#427548",1)
            for dx,dy in ((-8,-4),(2,-9),(10,1),(-2,7)):s+=ellipse(x+dx,y+dy,4,3,"#78a366")
    elif kind=="carrots":
        for x,y,a in ((76,32,-12),(109,39,19),(138,48,41)):
            s+=f'<g transform="translate({x},{y}) rotate({a})">'+path("M-13,0 Q-17,18 0,91 Q19,20 14,0 Z","url(#orange)","#c27c31",1.5)
            s+=path("M-5,0 Q-26,-20 -10,-27 M1,0 Q-3,-27 6,-30 M6,0 Q29,-21 23,-27",stroke="#648d4d",width=5)
            s+=path("M-9,20 L0,24 M6,36 L12,34 M-4,55 L4,57",stroke="#be7735",width=1.7)+"</g>"
    elif kind=="almonds":
        s+=ellipse(100,112,64,13,"#d9dfcf")
        for n in range(14):
            x=53+n*31%92;y=64+n*17%45
            s+=f'<g transform="rotate({n*31%70-35} {x} {y})">'+path(f"M{x},{y-14} Q{x+19},{y} {x},{y+15} Q{x-19},{y} {x},{y-14}","#ba8b5d","#977146",1)+path(f"M{x},{y-9} Q{x+4},{y} {x},{y+10}",stroke="#e0b589",width=1.2)+"</g>"
    elif kind in ("milk","juice","shake","yogurt","coffee","pb"):
        if kind=="milk":
            s+=path("M68,47 L75,25 L122,25 L135,47 L135,122 L68,122 Z","#fcfbef","#b3c9bd",2)+path("M75,25 L86,13 L131,13 L122,25 Z","#aac9b6")+path("M122,25 L131,13 L143,39 L135,47 Z","#739d84")
            s+=rect(79,60,46,36,"#83aa92",2)+path("M102,65 C84,86 119,87 102,65","#f5fbf4")+rect(86,102,30,3,"#adc9b3",1)
        elif kind=="juice":
            s+=path("M70,30 L131,30 L125,121 L77,121 Z","#fff4cf","#b8c5ae",2)+path("M73,53 L128,53 L123,116 L79,116 Z","url(#orange)")
            s+=path("M113,64 L123,11",stroke="#7a9d72",width=5)+ellipse(139,94,22,22,"#f7c75f","#e2a546",2)
            for a in range(0,360,60):s+=path(f"M139,94 l{19*math.cos(math.radians(a))},{19*math.sin(math.radians(a))}",stroke="#fff0bb",width=1.4)
        elif kind=="shake":
            s+=path("M73,38 L127,38 L125,107 Q121,123 100,123 Q78,122 75,107 Z","#d6e6dd","#8aab98",2)+path("M76,69 L125,69 L123,107 Q118,119 100,119 Q82,117 78,107 Z","#c9ab8d")
            s+=path("M71,28 L130,28 L128,40 L73,40 Z","#5e8f75")+rect(81,17,39,13,"#315e49",4)+path("M126,46 Q150,48 143,70 L127,80",stroke="#709780",width=7)+path("M91,50 L91,93",stroke="#f0f6ef",width=3)
        elif kind=="yogurt":
            s+=path("M64,55 L138,55 L129,119 L75,119 Z","#fcfcf4","#a6c4af",2)+ellipse(101,55,37,14,"#cfe2d0","#a6c4af",2)+ellipse(101,54,31,10,"#fffdf1")+rect(76,79,52,22,"#8eaf88",3)
            s+=path("M132,51 L159,20",stroke="#96aaa2",width=4)+ellipse(159,20,8,11,"#d4e0d4")
        elif kind=="coffee":
            s+=ellipse(101,119,60,11,"#d4e0d0")+path("M65,56 L65,91 Q68,121 101,121 Q133,121 137,91 L137,56 Z","#fafaf1","#a9c1ae",2)
            s+=path("M137,66 Q167,57 162,81 Q160,99 136,96",stroke="#a9c1ae",width=7)+ellipse(101,55,36,13,"#7c5941","#adc3b0",3)+ellipse(101,53,28,8,"#996f4d")
            s+=path("M86,37 C77,26 97,26 91,13 M108,35 C100,23 121,22 114,8",stroke="#adbfac",width=2.5)
        else:
            s+=rect(67,39,70,81,"#cb9c62",10,"#a47c4b",2)+ellipse(102,46,34,10,"#d7b17d")+rect(65,27,74,19,"#527c57",4)+rect(74,64,56,35,"#f3e6c7",2)
            s+=ellipse(101,80,15,9,"#b1824f","#98703f",1)+path("M88,80 L114,80",stroke="#e0bf8a",width=1)
    elif kind=="pizza":
        s+=plate()+path("M45,47 L158,47 L99,122 Z","#b78548","#a0733a",2)+path("M48,52 L154,52 L99,115 Z","#d9794f")+path("M54,58 L147,58 L99,108 Z","#f0ce75")
        s+=path("M44,47 Q100,32 158,47",stroke="#d4ad71",width=12)
        for x,y in ((75,67),(123,68),(100,87)):s+=ellipse(x,y,7,5,"#fff1c6","#d4b25c",.7)
        for x,y in ((99,68),(89,89),(120,82)):s+=leaf(x,y,25)
    return s


def dumbbell(x,y,vertical=False):
    inner=line([(x-12,y),(x+12,y)],"#70867a",3)+rect(x-13,y-8,5,16,"#314d3c",1)+rect(x+8,y-8,5,16,"#314d3c",1)+rect(x-14,y-5,3,10,"#7b9482",1)+rect(x+11,y-5,3,10,"#7b9482",1)
    return f'<g transform="rotate(90 {x} {y})">{inner}</g>' if vertical else inner


def barbell(x1,x2,y):
    return line([(x1-8,y),(x2+8,y)],"#7c8e81",3)+rect(x1,y-13,8,26,"#3a5942",2)+rect(x2-8,y-13,8,26,"#3a5942",2)+rect(x1-3,y-9,4,18,"#91a48b",1)+rect(x2-1,y-9,4,18,"#91a48b",1)


def person(head, shoulder, hip, arms, legs, face=1):
    """Joint-based filled limbs, clothing, hair and shoes; no stick-figure bodies."""
    s=""
    for index,(knee,ankle) in enumerate(legs):
        s+=line([hip,knee],"#3f5e4b" if index==0 else PANTS,13)+line([knee,ankle],"#c69875" if index==0 else SKIN,9)
        s+=line([ankle,(ankle[0]+9,ankle[1]+1)],"#e4e7dc",9)+line([(ankle[0]-3,ankle[1]+5),(ankle[0]+12,ankle[1]+5)],"#56715d",2)
    s+=line([shoulder,hip],SHIRT,18)+line([(shoulder[0]-3,shoulder[1]+3),(hip[0]-3,hip[1]-3)],"#548d6c",3)
    for index,(elbow,hand) in enumerate(arms):
        offset=-3 if index==0 else 3
        origin=(shoulder[0]+offset,shoulder[1]+1)
        mid=((origin[0]+elbow[0])*.5,(origin[1]+elbow[1])*.5)
        s+=line([origin,elbow],SKIN,8)+line([origin,mid],SHIRT,11)+line([elbow,hand],SKIN,8)+ellipse(hand[0],hand[1],4.1,4.1,SKIN)
    hx,hy=head
    s+=line([shoulder,(hx,hy+6)],SKIN,7)+ellipse(hx,hy,8,9,SKIN)
    s+=path(f"M{hx-8},{hy-1} C{hx-10},{hy-13} {hx+10},{hy-13} {hx+8},{hy-2} L{hx+2},{hy-7} L{hx-4},{hy-5} Z","#3b3a2e")
    s+=ellipse(hx+face*4,hy,1,1,"#594b39")
    return s


def exercise(n):
    s=line([(20,132),(183,132)],"#adc5b1",1.5)
    if n==101:
        s+=rect(39,96,91,8,"#8ca78c",3)+line([(50,104),(44,128)],G,4)+line([(118,104),(125,128)],G,4)
        s+=person((46,85),(62,90),(108,90),(((72,64),(73,40)),((91,65),(94,40))),(((130,108),(130,125)),((117,108),(116,124))))+barbell(55,113,40)
    elif n in (102,104):
        s+=rect(79,92,45,7,"#91ab91",2)+line([(83,97),(76,128)],G,4)+line([(117,97),(125,128)],G,4)
        if n==102:
            s+=person((101,34),(101,49),(101,90),(((76,55),(76,27)),((127,55),(127,27))),(((80,108),(70,126)),((124,105),(126,126))))+dumbbell(76,25)+dumbbell(127,25)
        else:
            s+=person((101,43),(101,57),(101,91),(((84,28),(106,20)),((127,28),(110,20))),(((80,109),(70,126)),((124,106),(126,126))))+dumbbell(108,16,True)
    elif n in (103,108,113):
        arms=(((78,73),(65,52)),((123,73),(136,52))) if n==103 else (((65,49),(36,49)),((137,49),(165,49))) if n==108 else (((83,68),(83,88)),((118,68),(118,88)))
        legs=(((88,103),(84,125)),((111,103),(116,125))) if n!=113 else (((92,99),(90,116)),((110,99),(114,116)))
        s+=person((100,25),(100,41),(100,81),arms,legs)
        for _,hand in arms:s+=dumbbell(hand[0],hand[1],n==113)
        if n==113:s+=rect(73,125,63,9,"#9bb199",2)+path("M150,119 L150,100 M144,107 L150,100 L156,107",stroke="#6b946c",width=2)
    elif n in (105,111):
        if n==105:
            s+=person((72,48),(82,61),(117,83),(((76,82),(76,106)),((103,86),(102,106))),(((111,105),(98,126)),((136,105),(144,126))))+barbell(57,122,106)
        else:
            s+=person((88,46),(96,61),(121,85),(((90,82),(86,107)),((111,85),(111,107))),(((103,105),(98,126)),((139,105),(148,126))))+barbell(49,157,107)
    elif n==106:
        s+=line([(46,129),(46,16),(165,16),(165,129)],"#91a98f",5)+ellipse(108,18,7,7,"#7c927b")+line([(108,18),(108,39)],"#9bafa0",1.6)+rect(82,102,52,7,"#8ba487",2)
        s+=person((108,54),(108,69),(108,99),(((83,54),(73,41)),((135,54),(144,41))),(((89,113),(76,126)),((130,113),(142,126))))+line([(68,41),(149,41)],G,4)
    elif n in (107,121):
        if n==107:
            s+=rect(164,24,17,105,"#a1b69b",2)+line([(165,28),(165,76),(123,76)],"#617d69",2)
        else:
            s+=ellipse(169,108,18,20,"#9eb69e",G,2)+ellipse(169,108,11,13,"#d9e6d7",G,1)+line([(171,93),(122,76)],"#819782",2)
            for a in range(0,360,60):s+=path(f"M169,108 l{9*math.cos(math.radians(a))},{11*math.sin(math.radians(a))}",stroke="#78917a",width=1)
        s+=line([(39,122),(167,122)],G,4)+rect(72,104,35,7,"#8ba58b",2)+path("M142,100 L148,116",stroke=G,width=5)
        s+=person((77,52),(81,67),(93,104),(((101,75),(122,76)),((103,78),(122,79))),(((118,87),(142,108)),((122,94),(143,112))))+line([(120,70),(124,83)],G,4)
    elif n==109:
        s+=person((104,30),(104,44),(115,77),(((81,63),(76,47)),((135,62),(139,47))),(((83,100),(89,126)),((140,103),(147,126))))+barbell(64,149,47)
    elif n==110:
        s+=line([(36,126),(169,126),(127,27)],"#819a84",5)+path("M128,32 L159,84",stroke=G,width=8)+path("M34,77 L71,104 L92,111",stroke="#729071",width=11)
        s+=person((48,76),(62,90),(91,109),(((68,106),(83,112)),((76,100),(90,106))),(((112,81),(143,64)),((120,93),(151,78))))
    elif n==112:
        s+=person((90,26),(90,42),(91,77),(((76,65),(80,86)),((106,66),(110,86))),(((122,97),(122,126)),((65,116),(46,117))))
    elif n==114:
        s+=rect(30,125,151,5,"#91b195",2)+person((43,112),(60,113),(102,80),(((76,117),(102,120)),((79,121),(106,123))),(((139,82),(157,123)),((130,89),(149,124))))
    elif n==115:
        s+=person((45,54),(63,64),(112,79),(((76,84),(78,122)),((87,86),(91,122))),(((141,91),(166,109)),((139,97),(162,116))))
    elif n==116:
        s+=rect(32,126,146,4,"#91b195",2)+person((67,55),(78,70),(112,114),(((54,75),(63,58)),((81,84),(75,61))),(((140,84),(165,122)),((132,91),(155,122))))
    elif n==117:
        s+=rect(30,126,150,4,"#91b195",2)+person((45,58),(65,70),(112,84),(((72,119),(99,121)),((75,114),(103,116))),(((140,96),(168,115)),((138,101),(162,121))))
    elif n==118:
        s+=person((100,38),(100,53),(100,89),(((75,33),(56,14)),((125,33),(145,14))),(((82,107),(67,126)),((117,107),(134,126))))
    elif n==119:
        s+=person((67,54),(79,68),(114,79),(((65,91),(53,124)),((82,98),(84,124))),(((103,103),(130,123)),((124,103),(154,123))))
    elif n==120:
        s+=ellipse(154,115,18,16,"#a1bba3",G,2)+line([(39,130),(178,130)],G,4)+line([(145,29),(157,115)],"#6f8e73",5)+line([(143,33),(129,49)],G,4)+ellipse(74,120,25,4,"#879f83")+ellipse(127,113,23,4,"#879f83")
        s+=person((100,27),(101,42),(102,78),(((115,62),(130,49)),((114,59),(128,46))),(((82,99),(74,117)),((127,90),(127,109))))
    elif n==122:
        s+=path("M66,72 C14,103 23,9 99,7 C180,5 186,103 135,72 M66,72 C48,130 146,144 135,72",stroke="#b89a56",width=2)
        s+=person((100,28),(100,43),(100,80),(((77,60),(65,72)),((124,60),(136,72))),(((92,102),(88,120)),((110,102),(115,120))))+line([(62,68),(68,78)],G,4)+line([(133,68),(139,78)],G,4)
    elif n==123:
        s+=person((119,29),(115,45),(100,82),(((87,23),(94,12)),((125,21),(104,12))),(((91,103),(80,126)),((111,104),(121,126))))
    elif n==124:
        s+=rect(66,130,72,4,"#91b195",2)+person((100,22),(100,37),(100,77),(((81,53),(99,46)),((119,53),(101,46))),(((98,102),(98,126)),((122,92),(104,105))))
    return s


DEFS='''<defs>
<linearGradient id="red" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ee9875"/><stop offset="1" stop-color="#c14d43"/></linearGradient>
<linearGradient id="orange" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#facb65"/><stop offset="1" stop-color="#e3943f"/></linearGradient>
<linearGradient id="yellow" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ffe490"/><stop offset="1" stop-color="#e0b849"/></linearGradient>
<linearGradient id="pear" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#d5df8b"/><stop offset="1" stop-color="#a9ba60"/></linearGradient>
<linearGradient id="purple" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ae92be"/><stop offset="1" stop-color="#7a5c91"/></linearGradient>
<linearGradient id="bread" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#e7c48a"/><stop offset="1" stop-color="#cda063"/></linearGradient>
</defs>'''


def build():
    import sys
    sys.path.insert(0,str(ROOT))
    from preset_catalog import FOODS, EXERCISES
    SOURCE.mkdir(parents=True,exist_ok=True)
    for size in ("large","medium","small"):(OUT/size).mkdir(parents=True,exist_ok=True)
    tiles=[]
    for group, records in (("food",FOODS),("exercise",EXERCISES)):
        for item in records:
            content=food(item.id) if group=="food" else exercise(item.id)
            svg='<svg xmlns="http://www.w3.org/2000/svg" width="200" height="140" viewBox="0 0 200 140">'+DEFS+ellipse(101,73,88,64,"#edf3e9")+ellipse(101,122,68,8,"#d4e1ce",opacity=".5")+content+'</svg>'
            name=f"{group}_{item.id}"
            source=SOURCE/(name+'.svg');source.write_text(svg)
            original=rasterize(svg)
            for size,dimensions in (("large",(160,112)),("medium",(96,67)),("small",(64,45))):
                original.resize(dimensions,Image.Resampling.LANCZOS).save(OUT/size/(name+'.png'))
            preview=Image.new('RGB',(200,170),'white');preview.paste(original.resize((200,140)),(0,0),original.resize((200,140)).getchannel('A'))
            d=ImageDraw.Draw(preview);d.text((7,145),item.name,fill='#244c3b')
            tiles.append(preview)
    sheet=Image.new('RGB',(1600,math.ceil(len(tiles)/8)*170),'#f6f8f4')
    for index,tile in enumerate(tiles):sheet.paste(tile,((index%8)*200,(index//8)*170))
    sheet.save(ROOT.parent/'ARTWORK_REVIEW.png')
    print(f"Built {len(tiles)} original illustrations, 3 sizes each.")


if __name__=='__main__':build()
