"""Build local glTF meshes from pixel-art sheets and procedural stage geometry."""
from collections import defaultdict
from io import BytesIO
from pathlib import Path
import json
import random
import struct
import sys

from cinematic_art import build as build_cinematic

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "Tools" / "Art"
OUT = ROOT / "Assets" / "World"
R = random.Random(1126)
U = 25


def palette(rgb):
    return [((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3294.6 for c in rgb]


class Model:
    def __init__(self):
        self.blob = bytearray()
        self.doc = {
            "asset": {"version": "2.0", "generator": "Last Signal stage builder"},
            "extensionsUsed": ["KHR_materials_unlit"],
            "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0}], "meshes": [{"primitives": []}],
            "bufferViews": [], "accessors": [], "materials": [],
            "images": [], "textures": [],
            "samplers": [
                {"magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071},
                {"magFilter": 9729, "minFilter": 9729, "wrapS": 33071, "wrapT": 33071},
                {"magFilter": 9728, "minFilter": 9728, "wrapS": 10497, "wrapT": 10497},
                {"magFilter": 9729, "minFilter": 9729, "wrapS": 10497, "wrapT": 10497},
            ],
        }
        self.faces = defaultdict(list)

    def add(self, key, obj):
        self.doc[key].append(obj)
        return len(self.doc[key]) - 1

    def data(self, blob, target=None):
        offset = len(self.blob)
        self.blob.extend(blob)
        self.blob.extend(bytes(-len(self.blob) % 4))
        view = {"buffer": 0, "byteOffset": offset, "byteLength": len(blob)}
        if target:
            view["target"] = target
        return self.add("bufferViews", view)

    def texture(self, image, sampler=0):
        if image is None:
            return None
        png = BytesIO()
        image.save(png, format="PNG", optimize=True)
        source = self.add("images", {"bufferView": self.data(png.getvalue()), "mimeType": "image/png"})
        return {"index": self.add("textures", {"source": source, "sampler": sampler})}

    def mat(self, name, rgb=(255, 255, 255), image=None, glow=None, emissive=None,
            rough=.75, metal=.0, alpha="OPAQUE", opacity=1., unlit=False, sampler=0, orm=None, normal=None):
        base = {"baseColorFactor": palette(rgb) + [opacity],
                "roughnessFactor": rough, "metallicFactor": metal}
        if image is not None:
            base["baseColorTexture"] = self.texture(image, sampler)
        if orm is not None:
            base["metallicRoughnessTexture"] = self.texture(orm, 3)
        mat = {"name": name, "pbrMetallicRoughness": base, "alphaMode": alpha,
               "alphaCutoff": .48, "doubleSided": True}
        if unlit:
            mat["extensions"] = {"KHR_materials_unlit": {}}
        if glow is not None:
            mat["emissiveTexture"] = self.texture(glow, sampler)
        if normal is not None:
            mat["normalTexture"] = {**self.texture(normal, 3), "scale": .34}
        if emissive is not None:
            mat["emissiveFactor"] = emissive
        return self.add("materials", mat)

    def quad(self, mat, a, b, c, d, repeat=(1, 1)):
        self.faces[mat].append((a, b, c, d, repeat))

    def front(self, mat, x, y, z, w, h):
        self.quad(mat, (x, y+h, z), (x, y, z), (x+w, y, z), (x+w, y+h, z))

    def floor(self, mat, x, y, z, w, depth, repeat=(1, 1)):
        self.quad(mat, (x,y,z), (x,y,z+depth), (x+w,y,z+depth), (x+w,y,z), repeat)

    def box(self, mat, x, y, z, w, h, depth, sides=None, top=None):
        side = mat if sides is None else sides
        roof = side if top is None else top
        self.front(mat, x,y,z+depth,w,h)
        self.front(side, x+w,y,z,-w,h)
        self.quad(side,(x,y+h,z),(x,y,z),(x,y,z+depth),(x,y+h,z+depth))
        self.quad(side,(x+w,y+h,z+depth),(x+w,y,z+depth),(x+w,y,z),(x+w,y+h,z))
        self.floor(roof,x,y+h,z,w,depth)
        self.floor(side,x+w,y,z,-w,depth)

    def accessor(self, data, kind, target, component, bounds=False):
        item = {"bufferView": self.data(data.tobytes(), target), "componentType": component,
                "count": len(data), "type": kind}
        if bounds:
            item.update(min=data.min(axis=0).tolist(), max=data.max(axis=0).tolist())
        return self.add("accessors", item)

    def write(self, filename):
        for material, faces in self.faces.items():
            verts, normals, uv, indices = [], [], [], []
            for a,b,c,d,(rx, ry) in faces:
                i = len(verts)
                p = np.cross(np.subtract(b,a), np.subtract(c,a))
                normals.extend([p/np.linalg.norm(p)] * 4)
                verts.extend((a,b,c,d))
                uv.extend(((0,0),(0,ry),(rx,ry),(rx,0)))
                indices.extend((i,i+1,i+2,i,i+2,i+3))
            self.doc["meshes"][0]["primitives"].append({
                "material": material, "indices": self.accessor(np.array(indices,dtype="<u2"),"SCALAR",34963,5123),
                "attributes": {
                    "POSITION": self.accessor(np.array(verts,dtype="<f4"),"VEC3",34962,5126,True),
                    "NORMAL": self.accessor(np.array(normals,dtype="<f4"),"VEC3",34962,5126),
                    "TEXCOORD_0": self.accessor(np.array(uv,dtype="<f4"),"VEC2",34962,5126),
                },
            })
        self.doc["buffers"] = [{"byteLength": len(self.blob)}]
        meta = json.dumps(self.doc, separators=(",",":")).encode("utf-8")
        meta += b" " * (-len(meta) % 4)
        data = struct.pack("<4sII",b"glTF",2,28+len(meta)+len(self.blob))
        data += struct.pack("<I4s",len(meta),b"JSON") + meta
        data += struct.pack("<I4s",len(self.blob),b"BIN\0") + self.blob
        (OUT/filename).write_bytes(data)


def lit_pixel_image(image, gain=.67):
    data = np.array(image.convert("RGBA"))
    rgb = data[:,:,:3].astype(float)/255
    data[:,:,:3] = np.clip(255*(rgb**gain),0,255).astype(np.uint8)
    return Image.fromarray(data)


def emission(image):
    rgb = np.asarray(image.convert("RGB"),dtype=float)
    peak = rgb.max(axis=2)
    chroma = peak-rgb.min(axis=2)
    strength = np.clip((peak-65)/95,0,1)*np.clip((chroma-12)/65,0,1)
    return Image.fromarray((rgb*strength[:,:,None]*.96).astype(np.uint8))


def brick():
    im = Image.new("RGB", (64,64), (64,72,86))
    d = ImageDraw.Draw(im)
    for y in range(0,64,6):
        for x in range(-(y//6%2)*8,64,16):
            c = R.randint(70,99)
            d.rectangle((x,y,x+14,y+4),fill=(c,c-3,c+8))
            d.line((x,y,x+14,y),fill=(c+10,c+6,c+14))
    return im


if "--pixel-stage" in sys.argv:
    from pixel_stage import build

    build(Model, ART)
    sys.exit(0)

sheet = Image.open(ART/"street.png").convert("RGBA")
facades = [
    (-34,74,126,-5.2), (78,44,124,-3.6), (218,103,153,-2.65),
    (384,69,116,-4.0), (531,107,148,-3.0), (687,45,134,-4.6),
    (846,86,144,-3.2), (1005,52,139,-3.0),
]
for i,(x, top, span, z) in enumerate(facades):
    m = Model()
    crop = sheet.crop((max(x,0),top,x+span+1,215)).convert("RGB")
    if i == 1:
        # The projecting sign is its own mesh. Repaint the old sign area as dark masonry.
        brush = ImageDraw.Draw(crop)
        brush.rectangle((20,38,109,71),fill=(38,33,55))
        for y in (43,54,65):
            brush.line((20,y,109,y),fill=(34,30,50))
            for x in (31+y%5,70+y%5,97+y%4):
                brush.line((x,y,x,y+9),fill=(33,29,48))
        for x in (32,59,85):
            brush.rectangle((x,46,x+12,65),fill=(18,21,34))
            brush.rectangle((x+1,47,x+11,64),fill=(49,39,66))
            brush.line((x+6,47,x+6,64),fill=(21,21,32))
    wall = m.mat("pixel facade", image=lit_pixel_image(crop), glow=emission(crop),
                 emissive=[.62,.62,.62], rough=.81)
    sides = m.mat("masonry", image=brick(), rough=.91, sampler=2)
    roof = m.mat("wet roof", rgb=(57,62,78), rough=.42, metal=.21)
    trim = m.mat("steel fittings",rgb=(89,98,120),rough=.42,metal=.5)
    xx,w,h=max(0,x)/U,crop.width/U,crop.height/U
    depth = 2.5+(i%3)*.4
    m.box(wall,xx,0,z-depth,w,h,depth,sides,roof)
    m.box(trim,xx-.12,h-.08,z-depth-.12,w+.24,.18,depth+.28,sides,roof)
    m.box(trim,xx-.04,.05,z-.08,w+.08,.21,.19)
    # Eaves project beyond the pixel-art storefronts and cast onto the sidewalk.
    if i in (1,2,4,7):
        cloth = Image.new("RGB",(48,16))
        d = ImageDraw.Draw(cloth)
        cloth_color = (138,49,91) if i != 2 else (160,89,55)
        for stripe in range(0,48,8):
            d.rectangle((stripe,0,stripe+7,15),
                        fill=tuple(int(c*(1 if stripe%16 else .7)) for c in cloth_color))
        awning = m.mat("woven awning",image=cloth,rough=.85)
        left, span, ay = {1:(98,96,1.23),2:(236,116,1.67),4:(551,120,1.07),7:(1018,120,1.59)}[i]
        ax, aw = left/U, span/U
        m.quad(awning,(ax,ay+.3,z+.04),(ax,ay,z+1.06),
               (ax+aw,ay,z+1.06),(ax+aw,ay+.3,z+.04))
        m.box(awning,ax,ay-.17,z+1.04,aw,.17,.09)
        for off in (0,aw):
            m.box(trim,ax+off-.035,ay-.19,z,.07,.08,1.1)
    # Rooftop silhouette and metal ducting.
    m.box(sides,xx+w*.17,h,z-depth+.28,w*(.28+.14*(i%3)),.34+(i%4)*.25,1.12)
    m.box(trim,xx+w*.82,h,z-.82,.09,1.25,.09)
    m.box(trim,xx+w*.72,h+1.03,z-.81,w*.22,.045,.055)
    if i in (0, 1, 5, 7):
        # Narrow annexes and stepped rooflines are modeled separately from the frontage.
        ext_x = xx+w*.05
        ext_h = h + (.44 if i == 0 else .85 + .20*(i%3))
        m.box(sides,ext_x,h-.09,z-depth+.46,w*.31,ext_h-h+.09,depth*.57,sides,roof)
        m.box(trim,ext_x-.08,ext_h-.05,z-depth+.41,w*.31+.16,.10,depth*.57+.13,sides,roof)
        vents = {0:((.25,.48),(.63,.63)),1:((.26,.34),(.73,.53)),
                 5:((.19,.33),(.80,.55)),7:((.12,.43),(.86,.34))}
        for fx,fy in vents[i]:
            ac_x=xx+w*fx
            ac_y=h*fy
            m.box(trim,ac_x,ac_y,z+.016,.45,.26,.31,sides,roof)
            for n in range(3):
                m.box(roof,ac_x+.05,ac_y+.065+n*.052,z+.329,.34,.023,.014)
    m.write(f"block-{i}.glb")

# Perspective street and sidewalks, with tiled wet asphalt and roughness/normal detail.
m = Model()
n = 128
ground = Image.new("RGB",(n,n),(49,54,73))
p = ImageDraw.Draw(ground)
for i in range(2300):
    x,y=R.randrange(n),R.randrange(n)
    base=R.randrange(38,66)
    p.line((x,y,x+R.randrange(1,6),y),fill=(base-3,base,base+11))
for y in (0,32,64,96,127):
    p.line((0,y,127,y),fill=(32,39,50))
    p.line((0,y+1,127,y+1),fill=(58,63,73))
for i in range(0,128,32):
    for j in range(0,128,32):
        x=(i+(j//32%2)*16)%128
        p.line((x,j,x,j+31),fill=(29,34,48))
yy,xx=np.mgrid[0:n,0:n]
patch=np.sin(xx*.12+np.sin(yy*.22))*.5+np.cos(yy*.19+np.sin(xx*.13))*.5
rough=(36+95*np.clip((.46-patch)*1.45,0,1)).astype(np.uint8)
orm=np.stack((np.full_like(rough,255),rough,np.full_like(rough,125)),axis=2)
normal=np.stack((128+np.sin(xx*.19+yy*.13)*6,128+np.cos(yy*.18)*7,np.full_like(xx,251)),axis=2)
road=m.mat("wet paving",image=ground,orm=Image.fromarray(orm),normal=Image.fromarray(normal.astype(np.uint8)),
           rough=.88,metal=.46,sampler=2)
curb=m.mat("curb concrete",rgb=(180,184,186),image=brick(),rough=.64,sampler=2)
dark=m.mat("cast iron",rgb=(48,58,77),metal=.55,rough=.47)
paint=m.mat("weathered markings",rgb=(131,126,119),rough=.74)
m.floor(road,-6,0,-4,72,12,(28,5))
m.box(curb,-6,-.05,-6.5,52,.20,3.5)
m.box(curb,-6,-.06,4.1,72,.16,1.1)
m.floor(curb,-6,.151,-6.5,52,3.5,(22,2))
m.floor(curb,-6,.101,4.1,72,1.1,(30,1))
for x in range(-5,64,2):
    m.floor(paint,x,.006,3.05,.65,.07)
    if x%6 == 1:
        m.box(dark,x,-.004,-2.94,.38,.014,.8)
        for s in range(5):
            m.floor(paint,x+s*.069,.013,-2.87,.018,.66)
m.write("road.glb")

# Piers, actual water plane and a ship built from textured planes and hull geometry.
m = Model()
water = Image.new("RGB",(96,64),(33,55,80))
draw = ImageDraw.Draw(water)
for i in range(900):
    x,y=R.randrange(96),R.randrange(64)
    c=R.randint(30,66)
    draw.line((x,y,x+R.randrange(2,21),y),fill=(c-7,c+9,c+21))
watermat=m.mat("harbor water",image=water,rough=.18,metal=.31,sampler=2)
m.floor(watermat,45.8,-.52,-25,39,22,(9,5))
hull=m.mat("painted ferry hull",image=lit_pixel_image(sheet.crop((1248,153,1500,215)).convert("RGB")),
           rough=.36,metal=.36)
top=m.mat("marine steel",rgb=(47,85,97),rough=.41,metal=.45)
dark=m.mat("pier steel",rgb=(59,70,86),rough=.46,metal=.36)
amber=m.mat("mast light",rgb=(255,133,72),emissive=[1.0,.16,.036])
cabin=m.mat("cabin",image=lit_pixel_image(sheet.crop((1322,105,1420,139)).convert("RGB")),rough=.27)
sign=m.mat("dock marker",image=sheet.crop((1318,142,1418,158)).convert("RGB"),
           glow=emission(sheet.crop((1318,142,1418,158))),emissive=[1.0,1.0,1.0])
m.box(hull,49.55,-.12,-6.8,11.6,2.48,4.75,top)
m.quad(top,(47.8,.12,-4.8),(49.55,.03,-2.06),(49.55,2.35,-2.06),(47.8,1.86,-4.8))
m.quad(top,(49.55,.03,-6.8),(47.8,.12,-4.8),(47.8,1.86,-4.8),(49.55,2.35,-6.8))
m.box(cabin,53.1,2.35,-5.66,3.8,1.31,2.7,top)
m.box(top,53.02,3.65,-5.76,3.96,.16,2.9)
m.box(dark,55,3.72,-4.9,.082,1.23,.082)
m.box(amber,54.94,4.88,-4.96,.20,.13,.20)
m.front(sign,52.9,2.36,-1.99,3.65,.57)
for x in (46.8,48.2,50.1,56.9,59.6):
    m.box(dark,x,-.38,-1.56,.15,1.47,.16)
    m.box(dark,x-.09,1.06,-1.64,.32,.06,.32)
m.box(dark,46.8,.81,-1.47,5.78,.085,.10)
m.box(dark,56.9,.81,-1.47,3.1,.085,.10)
m.write("ferry.glb")

# Repeatable foreground props and interactive objects.
m=Model()
metal=m.mat("traffic barrier",rgb=(72,77,88),rough=.44,metal=.43)
stripe=m.mat("safety markings",rgb=(237,178,82),emissive=[.09,.036,.002])
m.box(metal,-.52,0,-.39,1.04,.68,.78)
m.box(metal,-.57,.59,-.42,1.14,.095,.84)
for x in (-.41,-.14,.13):
    m.quad(stripe,(x,.48,.392),(x+.10,.28,.392),(x+.23,.28,.392),(x+.13,.48,.392))
m.write("barrier.glb")

m=Model()
metal=m.mat("relay body",rgb=(93,109,132),rough=.39,metal=.57)
screen=m.mat("relay indicator",rgb=(255,166,80),emissive=[.65,.14,.03])
m.box(metal,-.32,0,-.23,.64,1.19,.47)
m.box(metal,-.35,1.18,-.25,.70,.10,.51)
m.front(screen,-.19,.81,.244,.38,.22)
m.front(screen,-.16,.32,.244,.32,.045)
m.write("relay.glb")

m=Model()
metal=m.mat("door frame",rgb=(98,123,133),rough=.42,metal=.6)
door=m.mat("hatch",rgb=(50,68,82),rough=.31,metal=.45)
signal=m.mat("dock status",rgb=(191,84,70),emissive=[.39,.02,.02])
m.box(metal,-.79,0,-.12,1.58,2.09,.26)
m.box(door,-.66,.06,.14,.65,1.86,.08)
m.box(door,.01,.06,.14,.65,1.86,.08)
m.front(signal,-.64,1.96,.22,1.28,.10)
m.write("hatch.glb")

m=Model()
metal=m.mat("lamp housing",rgb=(65,79,101),rough=.41,metal=.55)
bulb=m.mat("warm sodium lamp",rgb=(255,184,107),emissive=[1.,.43,.11])
m.box(metal,-.065,0,-.065,.13,3.56,.13)
m.box(metal,-.14,0,-.14,.28,.16,.28)
m.box(metal,-.052,3.45,-1.48,.104,.11,1.49)
m.box(metal,-.22,3.39,-1.48,.44,.16,.49)
m.floor(bulb,-.19,3.378,-1.45,.38,.39)
m.write("lamp.glb")

m=Model()
metal=m.mat("drone shell",rgb=(56,69,87),rough=.34,metal=.54)
bulb=m.mat("scanner emitter",rgb=(255,186,117),emissive=[.8,.39,.08])
m.box(metal,-.38,-.07,-.29,.76,.29,.58)
m.box(metal,-.68,.03,-.045,1.36,.11,.09)
for x in (-.71,.46):
    m.box(metal,x,.05,-.15,.25,.11,.30)
m.box(bulb,-.17,-.12,-.20,.34,.09,.4)
m.write("drone.glb")

# A flat, alpha-tested pixel character, physically lit as an ordinary mesh.
# GLB material supplies nearest-neighbor sampling. Frames are swapped by the game.
m=Model()
player=Image.open(ROOT/"Assets/runner0.png")
material=m.mat("runner pixels",image=player,alpha="MASK",rough=.85,emissive=[.024,.010,.009])
m.front(material,-.56,0,0,1.12,1.72)
m.write("runner.glb")

m=Model()
source=Image.open(ART/"halo.png")
gold=Image.new("RGBA",source.size,(255,165,94,0))
gold.putalpha(source.getchannel("A").point(lambda v:int(v*.57)))
mat=m.mat("volumetric light card",image=gold,alpha="BLEND",unlit=True,sampler=1)
m.front(mat,-.5,-.5,0,1,1)
m.write("glow.glb")

m=Model()
cone=Image.new("RGBA",(128,128))
pixels=cone.load()
for y in range(128):
    for x in range(128):
        spread = .06+y/127*.86
        n = abs(x/63.5-1)
        alpha = max(0,1-n/spread)**1.6
        pixels[x,y]=(251,172,106,int(alpha*(58-29*y/127)))
mat=m.mat("scatter cone",image=cone,alpha="BLEND",unlit=True,sampler=1)
m.front(mat,-.5,-1,0,1,1)
m.write("beam.glb")

m=Model()
rain=m.mat("rain in world space",rgb=(139,186,221),opacity=.24,alpha="BLEND",unlit=True)
for i in range(510):
    x,y,z=R.uniform(-15,15),R.uniform(0,10),R.uniform(-7,8)
    length=R.uniform(.12,.34)
    m.quad(rain,(x,y,z),(x+.065,y-length,z),(x+.082,y-length,z),(x+.017,y,z))
m.write("rain.glb")

for name,z in (("distance",-31),("towers",-17)):
    art=Image.open(ART/(name+".png")).crop((0,56,Image.open(ART/(name+".png")).width,216))
    m=Model()
    pixels = np.array(art.convert("RGBA"))
    gain = np.array([.53,.69,.72]) if name == "distance" else np.array([.60,.69,.74])
    pixels[:,:,:3] = np.uint8(np.clip(pixels[:,:,:3]*gain + np.array([6,12,18]),0,255))
    city=m.mat("distant pixel towers",image=Image.fromarray(pixels),alpha="MASK",unlit=True)
    width=90 if name=="distance" else 74
    m.front(city,-17,-.4,z,width,12 if name=="distance" else 9.2)
    m.write(name+".glb")

m=Model()
sky=Image.open(ART/"sky.png").convert("RGB")
sky=np.array(sky.crop((0,0,720,194)),dtype=float)
sky[:,:,0]*=.46
sky[:,:,1]*=.80
sky[:,:,2]*=.93
sky=Image.fromarray(sky.astype(np.uint8))
mat=m.mat("painted sky backdrop",image=sky,unlit=True,sampler=1)
m.front(mat,-185,-22,-104,464,145)
m.write("sky.glb")

build_cinematic(Model, ROOT)
