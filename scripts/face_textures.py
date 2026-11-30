"""Generate high-resolution supersampled anime face textures (RGB + Eye/Teeth glow mask) for Sukuna and Gojo."""
import math
import os
from PIL import Image, ImageDraw

OUT_DIR = "/Users/chinmaybhatt/blend/textures"
SIZE = 1024
SS = 2048  # 2x supersampling for razor-sharp anti-aliased anime lineart


def uv_to_px(u, v, scale=SS):
    return (u * scale, (1.0 - v) * scale)


def draw_thick_curve(draw, pts_uv, widths_px, fill, scale=SS):
    """Draw a smooth variable-width tapered polyline in UV space."""
    pts = [uv_to_px(u, v, scale) for u, v in pts_uv]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        w0 = widths_px[i]
        w1 = widths_px[i + 1]
        steps = max(4, int(math.hypot(x1 - x0, y1 - y0) / 2))
        for s in range(steps + 1):
            t = s / steps
            x = x0 * (1 - t) + x1 * t
            y = y0 * (1 - t) + y1 * t
            r = (w0 * (1 - t) + w1 * t) * 0.5
            draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def draw_poly_uv(draw, pts_uv, fill, outline=None, width=0, scale=SS):
    pts = [uv_to_px(u, v, scale) for u, v in pts_uv]
    draw.polygon(pts, fill=fill)
    if outline and width > 0:
        draw.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def build_sukuna_texture():
    os.makedirs(OUT_DIR, exist_ok=True)
    # Warm anime skin base (opaque RGB) + separate glow mask (black=shaded, white=unshaded/glowing eyes)
    skin_rgb = (242, 200, 168)
    img = Image.new("RGB", (SS, SS), skin_rgb)
    glow = Image.new("L", (SS, SS), 0)
    d = ImageDraw.Draw(img)
    dg = ImageDraw.Draw(glow)

    ink = (32, 26, 30)
    tattoo = (72, 74, 82)
    shadow_skin = (205, 160, 134)
    eye_white = (250, 248, 248)
    eye_red = (210, 38, 44)
    pupil = (20, 12, 16)
    catchlight = (255, 255, 255)

    # Subtle upper-lid crease shadow & lower-lip shadow
    for sx in (-1, 1):
        cx = 0.5 + sx * 0.165
        # Eye socket subtle shading
        draw_poly_uv(d, [
            (cx - 0.075 * sx, 0.452),
            (cx + 0.065 * sx, 0.448),
            (cx + 0.055 * sx, 0.470),
            (cx - 0.065 * sx, 0.472),
        ], fill=shadow_skin)

        # Almond eye sclera (slightly narrow, sharp predatory Meguna shape from Image 1)
        eye_poly = [
            (cx - 0.065 * sx, 0.432),
            (cx - 0.015 * sx, 0.448),
            (cx + 0.055 * sx, 0.445),
            (cx + 0.075 * sx, 0.434),
            (cx + 0.048 * sx, 0.418),
            (cx - 0.020 * sx, 0.418),
        ]
        draw_poly_uv(d, eye_poly, fill=eye_white)
        draw_poly_uv(dg, eye_poly, fill=255)

        # Crimson iris + dark pupil + crisp white highlight
        ix, iy = uv_to_px(cx + 0.002 * sx, 0.433)
        rx, ry = 0.022 * SS, 0.014 * SS
        d.ellipse((ix - rx, iy - ry, ix + rx, iy + ry), fill=eye_red, outline=ink, width=4)
        pr = 0.007 * SS
        d.ellipse((ix - pr, iy - pr, ix + pr, iy + pr), fill=pupil)
        hx, hy = ix - 0.009 * SS, iy - 0.006 * SS
        d.ellipse((hx - 5, hy - 5, hx + 5, hy + 5), fill=catchlight)

        # Sharp dark upper & lower eyelashes
        draw_thick_curve(d, [
            (cx - 0.072 * sx, 0.430),
            (cx - 0.018 * sx, 0.451),
            (cx + 0.056 * sx, 0.448),
            (cx + 0.082 * sx, 0.438),
        ], [5, 11, 10, 5], fill=ink)
        draw_thick_curve(d, [
            (cx - 0.055 * sx, 0.422),
            (cx + 0.005 * sx, 0.415),
            (cx + 0.064 * sx, 0.426),
        ], [3, 5, 3], fill=ink)

        # Eyelid crease line
        draw_thick_curve(d, [
            (cx - 0.058 * sx, 0.454),
            (cx + 0.005 * sx, 0.463),
            (cx + 0.062 * sx, 0.456),
        ], [3, 3, 2], fill=ink)

        # Sukuna's iconic small second eye slit tucked under the outer corner!
        sx2 = cx + 0.060 * sx
        s2_poly = [
            (sx2 - 0.022 * sx, 0.405),
            (sx2 + 0.018 * sx, 0.408),
            (sx2 + 0.024 * sx, 0.398),
            (sx2 - 0.016 * sx, 0.396),
        ]
        draw_poly_uv(d, s2_poly, fill=eye_white)
        draw_poly_uv(dg, s2_poly, fill=255)
        ix2, iy2 = uv_to_px(sx2 + 0.002 * sx, 0.402)
        d.ellipse((ix2 - 11, iy2 - 7, ix2 + 11, iy2 + 7), fill=eye_red)
        draw_thick_curve(d, [
            (sx2 - 0.025 * sx, 0.404),
            (sx2 + 0.022 * sx, 0.409),
        ], [6, 4], fill=ink)

        # Sharp angled eyebrows (Image 1)
        draw_thick_curve(d, [
            (cx - 0.078 * sx, 0.482),
            (cx - 0.010 * sx, 0.502),
            (cx + 0.072 * sx, 0.512),
        ], [10, 9, 4], fill=ink)

        # Sweeping cheek curse tattoos (Image 1)
        draw_thick_curve(d, [
            (cx + 0.025 * sx, 0.402),
            (cx + 0.065 * sx, 0.382),
            (cx + 0.110 * sx, 0.342),
            (cx + 0.145 * sx, 0.305),
        ], [8, 13, 10, 4], fill=tattoo)
        draw_thick_curve(d, [
            (cx + 0.032 * sx, 0.385),
            (cx + 0.078 * sx, 0.358),
            (cx + 0.118 * sx, 0.322),
        ], [5, 7, 3], fill=tattoo)

    # Forehead curse emblem (flared trident/horns matching Image 1)
    draw_poly_uv(d, [
        (0.495, 0.562), (0.505, 0.562),
        (0.508, 0.618), (0.500, 0.635), (0.492, 0.618),
    ], fill=tattoo)
    for sx in (-1, 1):
        draw_poly_uv(d, [
            (0.5 + 0.012 * sx, 0.566),
            (0.5 + 0.032 * sx, 0.585),
            (0.5 + 0.048 * sx, 0.625),
            (0.5 + 0.036 * sx, 0.642),
            (0.5 + 0.022 * sx, 0.610),
            (0.5 + 0.010 * sx, 0.582),
        ], fill=tattoo)

    # Nose bridge curved horizontal tattoo stripe (Image 1)
    draw_thick_curve(d, [
        (0.395, 0.355),
        (0.455, 0.372),
        (0.500, 0.377),
        (0.545, 0.372),
        (0.605, 0.355),
    ], [6, 13, 15, 13, 6], fill=tattoo)

    # Subtle nostril / nose-tip shadow lines
    draw_thick_curve(d, [(0.486, 0.304), (0.500, 0.300), (0.514, 0.304)], [4, 5, 4], fill=ink)

    # Confident anime smirk (Image 1)
    draw_thick_curve(d, [
        (0.418, 0.212),
        (0.460, 0.202),
        (0.500, 0.199),
        (0.542, 0.203),
        (0.585, 0.216),
    ], [4, 6, 7, 6, 3], fill=ink)
    draw_thick_curve(d, [(0.478, 0.178), (0.522, 0.178)], [4, 4], fill=shadow_skin)

    # Chin U-strap + 3 vertical chin ticks (Image 1)
    draw_thick_curve(d, [
        (0.365, 0.145),
        (0.420, 0.118),
        (0.500, 0.106),
        (0.580, 0.118),
        (0.635, 0.145),
    ], [7, 11, 13, 11, 7], fill=tattoo)
    for tx in (0.452, 0.500, 0.548):
        draw_thick_curve(d, [(tx, 0.088), (tx, 0.132)], [10, 9], fill=tattoo)

    out_path = os.path.join(OUT_DIR, "sukuna_face.png")
    glow_path = os.path.join(OUT_DIR, "sukuna_glow.png")
    img.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(out_path)
    glow.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(glow_path)
    return out_path


def build_gojo_texture():
    os.makedirs(OUT_DIR, exist_ok=True)
    skin_rgb = (248, 212, 182)
    img = Image.new("RGB", (SS, SS), skin_rgb)
    glow = Image.new("L", (SS, SS), 0)
    d = ImageDraw.Draw(img)
    dg = ImageDraw.Draw(glow)

    ink = (38, 30, 34)
    shadow_skin = (212, 170, 144)
    eye_white = (252, 252, 255)
    six_eye_outer = (105, 208, 224)
    six_eye_inner = (182, 244, 252)
    pupil_ring = (45, 115, 132)
    catchlight = (255, 255, 255)
    teeth_white = (250, 249, 252)

    for sx in (-1, 1):
        cx = 0.5 + sx * 0.165
        eye_poly = [
            (cx - 0.068 * sx, 0.426),
            (cx - 0.025 * sx, 0.464),
            (cx + 0.038 * sx, 0.466),
            (cx + 0.072 * sx, 0.438),
            (cx + 0.052 * sx, 0.405),
            (cx - 0.022 * sx, 0.402),
        ]
        draw_poly_uv(d, eye_poly, fill=eye_white)
        draw_poly_uv(dg, eye_poly, fill=255)

        ix, iy = uv_to_px(cx + 0.004 * sx, 0.435)
        rx, ry = 0.028 * SS, 0.027 * SS
        d.ellipse((ix - rx, iy - ry, ix + rx, iy + ry), fill=six_eye_outer, outline=pupil_ring, width=5)
        d.ellipse((ix - rx * 0.68, iy - ry * 0.68, ix + rx * 0.68, iy + ry * 0.68), fill=six_eye_inner)
        d.ellipse((ix - rx * 0.25, iy - ry * 0.25, ix + rx * 0.25, iy + ry * 0.25), fill=pupil_ring)
        hx, hy = ix - 0.011 * SS, iy - 0.011 * SS
        d.ellipse((hx - 9, hy - 9, hx + 9, hy + 9), fill=catchlight)

        draw_thick_curve(d, [
            (cx - 0.074 * sx, 0.424),
            (cx - 0.024 * sx, 0.468),
            (cx + 0.042 * sx, 0.470),
            (cx + 0.078 * sx, 0.440),
        ], [6, 13, 12, 5], fill=ink)
        draw_thick_curve(d, [
            (cx - 0.045 * sx, 0.402),
            (cx + 0.012 * sx, 0.398),
            (cx + 0.058 * sx, 0.410),
        ], [2, 3, 2], fill=ink)
        draw_thick_curve(d, [
            (cx - 0.052 * sx, 0.476),
            (cx + 0.012 * sx, 0.484),
            (cx + 0.068 * sx, 0.472),
        ], [3, 3, 2], fill=ink)

        draw_thick_curve(d, [
            (cx - 0.072 * sx, 0.496),
            (cx + 0.005 * sx, 0.510),
            (cx + 0.072 * sx, 0.502),
        ], [6, 7, 4], fill=ink)

    draw_thick_curve(d, [(0.488, 0.305), (0.500, 0.301), (0.512, 0.305)], [4, 5, 4], fill=ink)

    grin_poly = [
        (0.412, 0.222),
        (0.455, 0.214),
        (0.500, 0.210),
        (0.548, 0.218),
        (0.592, 0.242),
        (0.576, 0.205),
        (0.535, 0.175),
        (0.485, 0.172),
        (0.440, 0.184),
    ]
    draw_poly_uv(d, grin_poly, fill=teeth_white)
    draw_poly_uv(dg, grin_poly, fill=200)
    draw_thick_curve(d, [
        (0.412, 0.222), (0.455, 0.214), (0.500, 0.210), (0.548, 0.218), (0.592, 0.242),
        (0.576, 0.205), (0.535, 0.175), (0.485, 0.172), (0.440, 0.184), (0.412, 0.222),
    ], [4, 5, 5, 5, 4, 4, 5, 5, 4, 4], fill=ink)
    draw_thick_curve(d, [(0.445, 0.198), (0.505, 0.190), (0.568, 0.205)], [2, 2, 2], fill=(165, 162, 174))
    draw_thick_curve(d, [(0.482, 0.145), (0.522, 0.148)], [5, 5], fill=shadow_skin)

    out_path = os.path.join(OUT_DIR, "gojo_face.png")
    glow_path = os.path.join(OUT_DIR, "gojo_glow.png")
    img.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(out_path)
    glow.resize((SIZE, SIZE), Image.Resampling.LANCZOS).save(glow_path)
    return out_path


if __name__ == "__main__":
    p1 = build_sukuna_texture()
    p2 = build_gojo_texture()
    print("Generated:", p1, p2)
