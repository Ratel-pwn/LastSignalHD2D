"""Scenery and atmosphere meshes for the three playable compositions."""
from math import cos, pi, sin
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def cylinder(model, mat, a, b, radius, sides=6):
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    axis = b - a
    axis /= np.linalg.norm(axis)
    basis = np.array([0., 1., 0.]) if abs(axis[1]) < .94 else np.array([1., 0., 0.])
    right = np.cross(axis, basis)
    right /= np.linalg.norm(right)
    up = np.cross(right, axis)
    rim = [radius * (right*cos(i*2*pi/sides) + up*sin(i*2*pi/sides)) for i in range(sides)]
    for i in range(sides):
        j = (i+1)%sides
        model.quad(mat, tuple(a+rim[i]), tuple(b+rim[i]), tuple(b+rim[j]), tuple(a+rim[j]))


def cable(model, mat, a, b, sag, radius=.022):
    prev = a
    for i in range(1, 13):
        t = i/12
        point = tuple((1-t)*a[j] + t*b[j] - (4*sag*t*(1-t) if j==1 else 0) for j in range(3))
        cylinder(model, mat, prev, point, radius, 5)
        prev = point


def sign_image(root, title, subtitle, rgb, vertical=False):
    w,h = (31,94) if vertical else (94,31)
    im = Image.new("RGB",(w,h),(13,18,26))
    d = ImageDraw.Draw(im)
    dark = tuple(c//3 for c in rgb)
    pale = tuple(int(c*.64+91) for c in rgb)
    d.rectangle((1,1,w-2,h-2),outline=dark)
    d.line((3,2,w-4,2),fill=rgb)
    d.line((3,h-3,w-4,h-3),fill=dark)
    font_path = root/"Assets/sarasa-mono-sc-regular.ttf"
    title_font = ImageFont.truetype(str(font_path), 21 if vertical else 14)
    sub_font = ImageFont.truetype(str(font_path), 8)
    if vertical:
        for i,char in enumerate(title):
            d.text((w/2, 16+i*21),char, font=title_font, fill=pale, anchor="mm")
        d.text((w/2,h-10),subtitle,font=sub_font,fill=rgb,anchor="mm")
    else:
        d.text((w/2,10),title,font=title_font,fill=pale,anchor="mm")
        d.text((w/2,23),subtitle,font=sub_font,fill=rgb,anchor="mm")
    return im


def sign(model, root, title, subtitle, rgb, position, width, height, vertical=False):
    tex = sign_image(root,title,subtitle,rgb,vertical)
    pixels = np.asarray(tex,dtype=float)
    peak = pixels.max(axis=2)
    glow = Image.fromarray(np.uint8(pixels * np.clip((peak-45)/180,0,1)[:,:,None]))
    material = model.mat(title, image=tex, glow=glow, emissive=[1.5,1.5,1.5], rough=.64)
    x,y,z = position
    model.front(material,x,y,z,width,height)


def scenery(model_type, root):
    def fittings(m):
        cast = m.mat("weathered structural iron",rgb=(39,47,56),rough=.61,metal=.44)
        steel = m.mat("worn galvanized trim",rgb=(94,107,112),rough=.47,metal=.57)
        rubber = m.mat("cable insulation",rgb=(17,22,28),rough=.91)
        grate = m.mat("painted sheet metal",rgb=(48,67,69),rough=.57,metal=.35)
        brass = m.mat("sodium fixtures",rgb=(255,177,93),emissive=[1.2,.46,.07])
        mint = m.mat("signal glass",rgb=(91,245,218),emissive=[.15,.88,.67])
        return cast,steel,rubber,grate,brass,mint

    # The near awning and hanging cables leave the running lane visible below.
    m = model_type()
    cast,steel,rubber,grate,brass,mint = fittings(m)
    m.quad(cast,(-5,4.90,2.55),(-5,3.95,6.0),(3.05,3.95,6.0),(3.05,4.90,2.55))
    m.box(cast,-5,3.83,5.9,8.05,.25,.24)
    m.box(steel,-5,3.91,6.13,8.05,.04,.055)
    for x in (-4.7,-1.7,2.94):
        m.box(cast,x-.09,0,5.9,.18,4.04,.19)
        m.box(cast,x-.15,0,5.84,.30,.36,.30)
        cylinder(m,steel,(x,3.43,5.97),(x,4.15,5.05),.048)
    for x in (0.65,2.42):
        m.box(brass,x,3.71,5.92,.44,.11,.14)
    for i in range(5):
        x = -4.8+i*1.50
        cable(m,rubber,(x,4.12,5.83),(x+3.22,5.63,2.2),.37,.023)
    cable(m,rubber,(2.95,4.41,5.95),(13.1,6.1,-2.49),.79,.038)
    cable(m,rubber,(2.95,4.16,5.95),(13.1,5.69,-2.49),.84,.023)
    # Shop's vertical lantern sign and electrical conduit break its square profile.
    m.box(cast,3.56,2.58,-2.74,.98,3.01,.28)
    sign(m,root,"夜行旅社","24 H",(250,111,108),(3.59,2.64,-2.443),.91,2.88,True)
    for y in (2.85,5.30):
        m.box(steel,3.68,y,-3.45,.12,.13,.84)
    for x in (8.75,9.03,14.34):
        cylinder(m,cast,(x,.15,-2.34),(x,4.05,-2.34),.063)
        cylinder(m,cast,(x,4.05,-2.34),(x-.73,4.05,-2.34),.063)
        for y in (.48,1.27,3.77):
            m.box(steel,x-.11,y,-2.43,.21,.047,.2)
    for x,z in ((1.80,-2.48),(8.7,-2.15),(14.5,-1.94),(15.13,-2.03)):
        m.box(grate,x,.16,z,.58,.48,.42)
        for i in range(3):
            m.box(steel,x+.06,.25+i*.093,z+.422,.44,.022,.024)
    for x in (9.0,10.38,12.55):
        cylinder(m,cast,(x,.11,-1.58),(x,.69,-1.58),.043)
    cylinder(m,cast,(8.75,.67,-1.58),(13.17,.67,-1.58),.035)
    for x in (6.1,7.0,7.8):
        m.box(cast,x,3.3,-3.57,.75,.13,.52)
        for j in range(3):
            m.box(steel,x+.12+j*.22,3.41,-3.09,.027,.62,.028)
        m.box(steel,x,3.96,-3.09,.74,.055,.035)
    # Narrow fabric pennants and repair lamps sit between the vertical signs.
    for x,y,z in ((6.72,2.55,-2.44),(7.34,2.67,-2.52),(7.96,2.69,-2.62)):
        cylinder(m,steel,(x,y+.57,z),(x,y+.96,z),.018)
        cylinder(m,brass,(x,y+.07,z),(x,y+.52,z),.105,8)
        cylinder(m,cast,(x,y+.51,z),(x,y+.56,z),.113,8)
        cylinder(m,cast,(x,y+.02,z),(x,y+.07,z),.104,8)
    m.box(cast,10.03,3.63,-1.69,.40,.16,.36)
    m.front(brass,10.08,3.66,-1.318,.28,.095)
    m.write("market-dressing.glb")

    # Elevated service bridge, open treads, vent pipes and staggered warning fixtures.
    m = model_type()
    cast,steel,rubber,grate,brass,mint = fittings(m)
    x0,x1,z0,z1,y = 24.5,36.3,-4.18,-1.13,4.25
    for z in (z0,z1):
        m.box(cast,x0,y-.25,z,x1-x0,.24,.15)
        m.box(cast,x0,y+.76,z,x1-x0,.060,.061)
        for j in range(14):
            x = x0+j*(x1-x0)/13
            m.box(steel,x-.018,y,z,.043,.79,.049)
            if j<13:
                cylinder(m,cast,(x,y-.22,z),(x+.91,y+.72,z),.033)
    for j in range(46):
        m.box(grate,x0+j*.255,y-.035,z0,.172,.052,z1-z0+.14)
    for x in (24.64,36.14):
        m.box(cast,x-.12,.13,-2.84,.23,4.10,.26)
        cylinder(m,steel,(x,3.11,-2.71),(x+.74,4.18,-1.28),.069)
    for j in range(16):
        x=36.15+j*.235
        sy=4.22-j*.16
        m.box(cast,x,sy,-2.20,.24,.065,1.05)
        if j%3==0:
            m.box(steel,x+.02,sy,-1.15,.045,.75,.047)
    cylinder(m,cast,(36.15,4.95,-1.13),(39.72,2.55,-1.13),.048)
    for x in (25.5,28.35,31.2,34.05):
        m.box(mint,x,4.10,-1.03,.54,.045,.075)
    for offset in (0,.22,.45):
        cable(m,rubber,(18.25,5.87+offset,-1.96),(33.5,6.80+offset,-.2),.65,.026)
        cable(m,rubber,(28.7,6.93+offset,-3.75),(43.2,5.73+offset,.85),.56,.026)
    m.box(cast,28.90,4.48,-.945,3.76,.93,.11)
    sign(m,root,"巡檢通道","MAINTENANCE DECK",(93,207,212),(29.0,4.54,-.826),3.56,.78)
    for x,z in ((21.2,-2.12),(32.5,-2.10),(40.6,-1.94)):
        m.box(grate,x,.13,z,.63,.81,.51)
        m.box(steel,x-.04,.90,z-.03,.70,.07,.60)
        cylinder(m,cast,(x+.52,.91,z+.08),(x+.52,2.69,z+.08),.055)
        cylinder(m,cast,(x+.52,2.69,z+.08),(x+.14,2.69,z+.08),.055)
    m.write("service-dressing.glb")

    # At the dock, cranes and staggered railings leave an open bay above the gangway.
    m = model_type()
    cast,steel,rubber,grate,brass,mint = fittings(m)
    for x,y,z in ((47.2,7.35,-7.2),(60.4,9.25,-12.5)):
        m.box(cast,x-.29,-.62,z-.25,.58,y,.52)
        m.box(steel,x-.68,1.20,z-.55,1.36,.17,1.1)
        m.box(cast,x-.30,y-.98,z-.23,5.60,.22,.47)
        cylinder(m,cast,(x,y-2.69,z),(x+3.7,y-.76,z),.105)
        cylinder(m,steel,(x+4.77,y-.80,z),(x+4.77,y-4.05,z),.035)
        cable(m,rubber,(x,y-.64,z),(x+5.1,y-.70,z),.82,.028)
        m.box(brass,x+4.67,y-4.15,z-.09,.20,.17,.18)
    # Deck windows with alternating intensity and a long luminous gunwale.
    m.box(cast,51.15,2.43,-5.88,7.76,.70,1.2)
    for i in range(11):
        x = 51.33 + i*.67
        m.front(mint if i in (1,3,6,7,10) else grate,x,2.61,-4.672,.40,.31)
    for x in (49.25,56.9,59.95):
        m.box(cast,x,.03,-1.26,.16,1.03,.16)
        m.box(steel,x-.06,.97,-1.33,.29,.064,.3)
    for x,w in ((46.2,5.48),(55.89,5.2)):
        m.box(cast,x,.69,-1.23,w,.067,.093)
    for i in range(12):
        x = 50.07+i*.78
        m.box(steel,x,2.37,-2.07,.038,.48,.042)
    m.box(steel,49.84,2.80,-2.07,8.94,.046,.061)
    m.box(mint,53.18,2.11,-1.963,2.46,.053,.045)
    m.box(cast,52.33,2.50,-1.67,3.42,.10,.90)
    for x in (52.45,55.46):
        m.box(brass,x,2.43,-1.00,.19,.052,.10)
    m.write("quay-dressing.glb")


def noise_field(size, seed):
    rng = np.random.default_rng(seed)
    result = np.zeros((size[1],size[0]))
    for gw,gh,weight in ((9,4,.56),(22,7,.27),(52,15,.12),(111,31,.05)):
        raw = rng.uniform(0,255,(gh,gw)).astype(np.uint8)
        field = Image.fromarray(raw).resize(size,Image.Resampling.BICUBIC)
        result += weight*np.asarray(field)/255
    return result


def atmosphere(model_type):
    colors = {
        "haze": ((65,116,146), .42),
        "steam": ((111,174,183), .47),
        "harbor-fog": ((71,145,166), .55),
    }
    size = (384,96)
    xx,yy = np.meshgrid(np.linspace(-1,1,size[0]),np.linspace(-1,1,size[1]))
    for i,(name,(rgb,strength)) in enumerate(colors.items()):
        field = noise_field(size, 238+23*i)
        envelope = np.maximum(0,1-xx**2)**1.9*np.maximum(0,1-(yy+.12*np.sin(xx*10))**2)**2.1
        alpha = envelope*np.clip((field-.20)*1.55,0,1)*strength
        pixels = np.zeros((size[1],size[0],4),dtype=np.uint8)
        pixels[:,:,:3],pixels[:,:,3] = rgb, np.uint8(np.clip(alpha*255,0,255))
        m = model_type()
        mat = m.mat(name,image=Image.fromarray(pixels),alpha="BLEND",unlit=True,sampler=1)
        m.front(mat,-.5,-.5,0,1,1)
        m.write(name+".glb")

    size = (160,160)
    xx,yy = np.meshgrid(np.linspace(-1,1,size[0]),np.linspace(-1,1,size[1]))
    radial = np.exp(-(xx**2+yy**2)*8.6) * np.maximum(0,1-xx**2-yy**2)**2
    for name,rgb in (("rose-bloom",(253,54,107)),("sodium-bloom",(255,171,83)),("cyan-bloom",(79,229,243))):
        pixels = np.zeros((size[1],size[0],4),dtype=np.uint8)
        pixels[:,:,:3],pixels[:,:,3] = rgb,np.uint8(radial*151)
        m=model_type()
        mat=m.mat(name,image=Image.fromarray(pixels),alpha="BLEND",unlit=True,sampler=1)
        m.front(mat,-.5,-.5,0,1,1)
        m.write(name+".glb")

    # Soft-edged shafts make practical lights legible through the rain and mist.
    size=(144,192)
    xx,yy=np.meshgrid(np.linspace(-1,1,size[0]),np.linspace(0,1,size[1]))
    spread=.082+.86*yy
    density=np.maximum(0,1-np.abs(xx)/spread)**1.55
    falloff=(1-yy)**.61
    noise=.66+.61*noise_field(size,885)
    for name,rgb,strength in (("sodium-shaft",(255,184,103),.35),("cyan-shaft",(135,223,242),.31)):
        pixels=np.zeros((size[1],size[0],4),dtype=np.uint8)
        pixels[:,:,:3]=rgb
        pixels[:,:,3]=np.uint8(np.clip(density*falloff*noise*strength*255,0,255))
        m=model_type()
        mat=m.mat(name,image=Image.fromarray(pixels),alpha="BLEND",unlit=True,sampler=1)
        m.front(mat,-.5,-1,0,1,1)
        m.write(name+".glb")

    # Long soft strokes for near rain. All streaks are world-space quads.
    m=model_type()
    near=m.mat("foreground drops",rgb=(144,187,214),opacity=.25,alpha="BLEND",unlit=True)
    rnd=Random(448)
    for _ in range(128):
        x,y,z=rnd.uniform(-14,14),rnd.uniform(0,8),rnd.uniform(5.6,9.4)
        length=rnd.uniform(.18,.45)
        dx=length*.27
        m.quad(near,(x,y,z),(x+dx,y-length,z),(x+dx+.014,y-length,z),(x+.014,y,z))
    m.write("near-rain.glb")

    # Fragmented colored reflections on 3D road planes under their sign or lamp.
    for name,rgb in (("rose-reflection",(224,65,108)),("sodium-reflection",(250,146,59)),("cyan-reflection",(72,200,220))):
        rnd=Random(1240)
        image=Image.new("RGBA",(112,190))
        draw=ImageDraw.Draw(image)
        for y in range(190):
            t=y/189
            offset=4*sin(y*.16)+5*sin(y*.038)
            weight=sin(pi*t)**.76
            for _ in range(9):
                x=56+offset+rnd.gauss(0,5+18*t)
                length=rnd.randrange(1,13)
                a=int(rnd.uniform(8,64)*weight)
                draw.line((x-length/2,y,x+length/2,y),fill=rgb+(a,))
        image=image.filter(ImageFilter.GaussianBlur(.54))
        m=model_type()
        mat=m.mat(name,image=image,alpha="BLEND",unlit=True,sampler=1)
        m.floor(mat,-.5,0,-.5,1,1)
        m.write(name+".glb")


def build(model_type, root):
    scenery(model_type, root)
    atmosphere(model_type)
