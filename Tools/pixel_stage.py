"""Build the street out of pixel-art cards and flat ground decals."""
from PIL import Image, ImageDraw
import random


def build(Model, art):
    rng = random.Random(3904)
    street = Image.open(art / "street.png").convert("RGBA")
    stage = Model()
    buildings = (
        (0, 78, 74, -4.65), (74, 230, 44, -4.20), (218, 385, 103, -3.37),
        (380, 522, 68, -3.64), (521, 689, 106, -4.05), (683, 850, 45, -4.38),
        (847, 1006, 86, -3.76), (1001, 1171, 52, -4.10)
    )
    for left, right, top, z in buildings:
        tile = street.crop((left, top, right, 215))
        card = stage.mat("pixel storefront", image=tile, alpha="MASK", unlit=True)
        stage.front(card, left/25, .10, z, tile.width/25, tile.height/25)
        if left == 0:
            for offset in (-2, -1):
                stage.front(card, offset*tile.width/25, .10, z, tile.width/25, tile.height/25)
    tile = street.crop((1245, 82, 1500, 215))
    ferry = stage.mat("pixel ferry", image=tile, alpha="MASK", unlit=True)
    stage.front(ferry, 49.65, -.14, -4.42, 10.20, 5.32)
    dock_tile = street.crop((1165, 155, 1245, 214))
    dock = stage.mat("dock sign", image=dock_tile, alpha="MASK", unlit=True)
    stage.front(dock, 46.2, .10, -2.98, 3.2, 2.36)
    stage.write("pixel-frontages.glb")

    ground = Model()
    paving = Image.new("RGB", (128, 96), (43, 49, 68))
    draw = ImageDraw.Draw(paving)
    for row in range(0, 96, 12):
        for col in range(-20, 128, 24):
            x = col + (row//12 % 2)*12
            tone = rng.randrange(33, 52)
            draw.rectangle((x, row, x+22, row+10), (tone-3, tone, tone+15))
            draw.line((x+2, row+1, x+20, row+1), (tone+4, tone+7, tone+20))
    for _ in range(320):
        x, y = rng.randrange(128), rng.randrange(96)
        draw.line((x, y, x+rng.randint(1, 6), y), fill=rng.choice(
            [(59, 68, 88), (30, 37, 53), (51, 58, 77)]))
    road = ground.mat("wet pixel paving", image=paving, rough=.64, metal=.22, sampler=2,
                      emissive=[.012, .016, .03])
    side = ground.mat("slate pavement", image=paving, rgb=(117, 148, 157), rough=.80, sampler=2,
                      emissive=[.015, .024, .033])
    rail = ground.mat("curb line", rgb=(90, 121, 141), unlit=True)
    paint = ground.mat("faded brass markings", rgb=(111, 95, 81), unlit=True)
    water = ground.mat("dark harbor", image=paving, rgb=(44, 82, 116), sampler=2, unlit=True)
    ground.floor(water, 45, -.16, -17, 21, 13, (4, 13))
    ground.floor(road, -5, 0, -4, 68, 8.25, (24, 4))
    ground.floor(side, -5, .006, -4, 68, 1.51, (24, 1))
    ground.floor(side, -5, .006, 3.86, 68, 1.64, (24, 1))
    for z in (-2.50, 3.85):
        ground.floor(rail, -5, .012, z, 68, .045)
    for x in range(-3, 62, 2):
        ground.floor(paint, x, .012, .68, .60, .032)
    for x, z, span in ((438, -38, 50), (914, 62, -50), (1362, -32, 45)):
        for j in range(5):
            xx, zz = x/25, (z + span*j/5)/25
            ground.floor(paint, xx-.39, .015, zz, .78, .075)
    ground.write("pixel-paving.glb")

    def sprite(name, image):
        card = Model()
        mat = card.mat(name, image=image, alpha="MASK", unlit=True)
        card.front(mat, -.5, 0, 0, 1, 1)
        card.write("pixel-" + name + ".glb")

    cargo = Image.new("RGBA", (40, 23))
    draw = ImageDraw.Draw(cargo)
    draw.polygon([(0, 5), (6, 0), (36, 0), (39, 5), (39, 22), (0, 22)], fill="#151f2e")
    draw.polygon([(2, 5), (7, 1), (35, 1), (38, 5)], fill="#586376")
    draw.rectangle((2, 6, 37, 20), fill="#384a5b", outline="#647588")
    for y in (9, 12, 15):
        draw.line((4, y, 35, y), fill="#273746")
    for x in (7, 30):
        draw.rectangle((x, 4, x+2, 21), fill="#839298")
    draw.rectangle((14, 8, 25, 13), fill="#a18c6b")
    sprite("cargo", cargo)

    barricade = Image.new("RGBA", (34, 18))
    draw = ImageDraw.Draw(barricade)
    for x in (3, 28):
        draw.rectangle((x, 7, x+2, 16), fill="#32404a")
        draw.rectangle((x-2, 16, x+4, 17), fill="#617077")
    draw.rectangle((0, 2, 33, 10), fill="#503e31", outline="#cfaa6e")
    for x in (3, 11, 19, 27):
        draw.polygon([(x+3, 3), (x+6, 3), (x+3, 9), (x, 9)], fill="#d4a457")
    sprite("barricade", barricade)

    for name, lit in (("relay", False), ("relay-on", True), ("hatch", False), ("hatch-on", True)):
        is_hatch = name.startswith("hatch")
        w, h = (30, 41) if is_hatch else (22, 32)
        image = Image.new("RGBA", (w, h))
        draw = ImageDraw.Draw(image)
        draw.rectangle((1, 2, w-2, h-1), fill="#2a394d", outline="#7e929c")
        draw.rectangle((3, 4, w-4, h-3), fill="#172632")
        glow = "#87f5d2" if lit else "#ed9c59"
        draw.rectangle((4, 6, w-5, 11 if is_hatch else 15), fill=glow)
        for x in range(6, w-5, 4):
            draw.point((x, 8), fill="#31434d")
        if is_hatch:
            draw.line((w//2, 14, w//2, h-4), fill="#637787")
        else:
            draw.line((6, h-7, w-7, h-7), fill="#668390")
        sprite(name, image)

    lamp = Image.new("RGBA", (19, 63))
    draw = ImageDraw.Draw(lamp)
    draw.rectangle((13, 8, 15, 62), fill="#637385")
    draw.rectangle((6, 7, 15, 8), fill="#637385")
    draw.rectangle((2, 6, 9, 9), fill="#444a52")
    draw.line((3, 9, 8, 9), fill="#ffcf8b", width=2)
    draw.rectangle((11, 59, 17, 62), fill="#414c5b")
    sprite("lamp", lamp)

    drone = Image.new("RGBA", (42, 15))
    draw = ImageDraw.Draw(drone)
    draw.line((1, 5, 40, 5), fill="#8693a5", width=2)
    draw.rounded_rectangle((10, 2, 31, 10), radius=3, fill="#647287", outline="#374351")
    draw.rectangle((17, 9, 24, 13), fill="#ffbb76")
    sprite("drone", drone)

    scanner = Model()
    gradient = Image.new("RGBA", (80, 96))
    pixels = gradient.load()
    for y in range(96):
        for x in range(80):
            edge = min(x, 79-x, y, 95-y)
            pixels[x, y] = (255, 163, 78, 53 if edge < 1 else (20 if y%8 == 0 else 13))
    mat = scanner.mat("sweep footprint", image=gradient, alpha="BLEND", unlit=True)
    scanner.floor(mat, -.5, 0, -.5, 1, 1)
    scanner.write("pixel-sweep.glb")
