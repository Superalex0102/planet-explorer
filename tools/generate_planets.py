"""Render original, illustrative planet portraits. Requires numpy and Pillow."""

from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "frontend" / "assets"
SIZE = 760


def lattice_hash(x, y, z):
    n = (x.astype(np.uint32) * np.uint32(374761393)
         + y.astype(np.uint32) * np.uint32(668265263)
         + z.astype(np.uint32) * np.uint32(2246822519))
    n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
    return ((n ^ (n >> np.uint32(16))).astype(np.float64) / 4294967295.0) * 2 - 1


def noise(x, y, z):
    ix, iy, iz = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = (t * t * (3 - 2 * t) for t in (fx, fy, fz))
    result = np.zeros_like(x)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                result += lattice_hash(ix + dx, iy + dy, iz + dz) * (
                    (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz))
    return result


def fractal(x, y, z, scale, octaves=5):
    value = np.zeros_like(x)
    weight, total = 1.0, 0.0
    for i in range(octaves):
        value += weight * noise(x * scale + 17.3 * i, y * scale - 9.1 * i, z * scale + 5.7 * i)
        total += weight
        scale *= 2.08
        weight *= 0.53
    return value / total


def palette(value, stops):
    positions = [s[0] for s in stops]
    return np.stack([np.interp(value, positions, [s[1][c] for s in stops]) for c in range(3)], axis=-1)


def mix(a, b, amount):
    return a * (1 - amount[..., None]) + np.asarray(b) * amount[..., None]


def crater_detail(x, y, seed, count):
    rng = np.random.default_rng(seed)
    detail = np.zeros_like(x)
    for _ in range(count):
        cx, cy = rng.uniform(-0.96, 0.96, 2)
        radius = rng.uniform(0.009, 0.075) ** 1.08
        d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / radius
        rim = np.exp(-((d - 0.95) / 0.17) ** 2) * 0.27
        bowl = np.maximum(0, 1 - d) * -0.29
        shade = np.clip((cy - y) / radius, -1, 1) * np.exp(-((d - 0.7) / 0.35) ** 2) * 0.14
        detail += rim + bowl + shade
    return detail


def render(name, seed):
    axis = (np.arange(SIZE) + 0.5 - SIZE / 2) / (SIZE / 2)
    xx, yy = np.meshgrid(axis, -axis)
    radius = 0.425 if name == "saturn" else 0.78
    x, y = xx / radius, yy / radius
    r2 = x * x + y * y
    disk = r2 <= 1
    z = np.sqrt(np.maximum(0, 1 - r2))
    # Rotate the texture coordinates to give each world its own orientation.
    a = 0.18 + seed * 0.047
    tx = x * math.cos(a) + z * math.sin(a)
    tz = z * math.cos(a) - x * math.sin(a)
    ty = y
    broad = fractal(tx, ty, tz, 3.8)
    fine = fractal(tx, ty, tz, 31.0, 3)
    if name == "mercury":
        color = palette(broad + fine * 0.38, [
            (-0.55, (53, 49, 47)), (-0.18, (100, 91, 83)),
            (0.12, (151, 139, 125)), (0.48, (200, 190, 173))])
        color *= np.clip(1 + crater_detail(x, y, seed, 105), 0.55, 1.5)[..., None]
    elif name == "venus":
        clouds = fractal(tx * 1.2, ty * 2.5, tz * 1.2, 4.1)
        swirls = np.sin(ty * 29 + clouds * 13 + tx * 4) * 0.08
        color = palette(clouds + swirls + fine * 0.14, [
            (-0.53, (105, 51, 24)), (-0.23, (172, 88, 34)),
            (0.05, (221, 151, 65)), (0.28, (246, 202, 128)), (0.55, (255, 229, 174))])
    elif name == "earth":
        terrain = broad + fine * 0.17
        color = palette(terrain, [
            (-0.65, (5, 28, 73)), (-0.22, (8, 63, 130)), (-0.025, (24, 105, 163)),
            (0.015, (58, 133, 129)), (0.09, (48, 113, 64)),
            (0.26, (113, 137, 65)), (0.46, (180, 155, 99)), (0.66, (216, 207, 176))])
        polar = np.clip((np.abs(ty) + broad * 0.16 - 0.82) * 13, 0, 1)
        color = mix(color, (224, 237, 241), polar)
        clouds = fractal(tx * 1.6, ty * 2.0, tz * 1.6, 6, 5)
        cloud_mask = np.clip((clouds + 0.04) * 2.6, 0, 0.88)
        color = mix(color, (235, 244, 246), cloud_mask)
    elif name == "mars":
        color = palette(broad + fine * 0.34, [
            (-0.55, (67, 39, 38)), (-0.23, (121, 61, 43)), (-0.02, (165, 79, 48)),
            (0.2, (205, 111, 68)), (0.49, (235, 157, 108))])
        color *= np.clip(1 + crater_detail(x, y, seed, 40) * 0.56, 0.7, 1.3)[..., None]
        color = mix(color, (231, 218, 198), np.clip((np.abs(ty) + broad * 0.12 - 0.91) * 18, 0, 0.9))
    else:
        # Cloud bands follow latitude, with turbulence at several scales.
        turbulence = fractal(tx * 1.3, ty * 2.3, tz * 1.3, 5.0, 5)
        latitude = ty + turbulence * (0.115 if name == "jupiter" else 0.046)
        if name == "jupiter":
            bands = (np.sin(latitude * 43) * 0.24 + np.sin(latitude * 83 + 0.8) * 0.12
                     + np.sin(latitude * 19 - 0.5) * 0.23 + turbulence * 0.28)
            color = palette(bands, [(-0.75, (112, 62, 46)), (-0.38, (167, 92, 63)),
                (-0.08, (205, 146, 104)), (0.16, (226, 190, 150)), (0.42, (245, 220, 184)),
                (0.75, (251, 235, 206))])
            spot = ((x - 0.26) / 0.23) ** 2 + ((y + 0.22) / 0.11) ** 2
            spot_mask = np.clip((1.1 - spot + fine * 0.4) * 4, 0, 1)
            spot_color = palette(np.sin(spot * 14 + fine * 5), [
                (-1, (148, 63, 41)), (0, (200, 99, 65)), (1, (236, 153, 111))])
            color = mix(color, spot_color, spot_mask)
        elif name == "saturn":
            bands = np.sin(latitude * 57) * 0.16 + np.sin(latitude * 23) * 0.22 + turbulence * 0.24
            color = palette(bands, [(-0.65, (136, 99, 56)), (-0.23, (184, 142, 83)),
                (0.04, (213, 177, 115)), (0.28, (238, 210, 154)), (0.65, (249, 229, 184))])
        elif name == "uranus":
            bands = np.sin(latitude * 25) * 0.035 + turbulence * 0.15
            color = palette(bands, [(-0.25, (82, 155, 168)), (0, (112, 193, 199)), (0.25, (161, 219, 218))])
        else:
            bands = np.sin(latitude * 36) * 0.11 + np.sin(latitude * 15) * 0.17 + turbulence * 0.27
            color = palette(bands, [(-0.58, (16, 43, 125)), (-0.22, (25, 68, 173)),
                (0.02, (40, 100, 205)), (0.24, (76, 142, 222)), (0.55, (140, 191, 233))])
            spot = ((x + 0.22) / 0.19) ** 2 + ((y + 0.12) / 0.095) ** 2
            color = mix(color, (20, 45, 114), np.clip((1 - spot) * 2, 0, 0.85))

    # A lit sphere with a soft atmospheric edge and a dark, readable terminator.
    light = np.clip(-0.48 * x + 0.47 * y + 0.74 * z, 0, 1)
    illumination = 0.14 + 0.88 * light ** 0.68
    limb = np.clip(1 - z, 0, 1) ** 3
    color = color * illumination[..., None]
    atmosphere = {"earth": (65, 145, 236), "uranus": (103, 207, 218), "neptune": (53, 110, 231),
                  "jupiter": (202, 157, 116), "saturn": (217, 180, 125), "venus": (238, 169, 86)}
    if name in atmosphere:
        color += limb[..., None] * np.asarray(atmosphere[name]) * (0.25 + 0.23 * light[..., None])
    rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(color, 0, 255).astype(np.uint8)
    rgba[..., 3] = (disk * 255).astype(np.uint8)
    if name == "saturn":
        angle, flatten = math.radians(-18), 0.29
        u = xx * math.cos(angle) + yy * math.sin(angle)
        v = -xx * math.sin(angle) + yy * math.cos(angle)
        ring_r = np.sqrt(u * u + (v / flatten) ** 2) / radius
        ring = (ring_r > 1.23) & (ring_r < 2.18) & ((~disk) | (v < 0))
        bands = (np.sin(ring_r * 260) * 0.12 + np.sin(ring_r * 91) * 0.13
                 + np.sin(ring_r * 44) * 0.09)
        gap = (ring_r > 1.79) & (ring_r < 1.85)
        ring &= ~gap
        ring_color = palette(bands, [(-0.34, (111, 86, 62)), (0, (185, 157, 117)),
                                      (0.34, (243, 220, 178))])
        rgba[ring, :3] = np.clip(ring_color[ring], 0, 255).astype(np.uint8)
        rgba[ring, 3] = 235
    image = Image.fromarray(rgba, "RGBA")
    image.save(OUT / f"{name}.webp", quality=94, method=6)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for i, planet in enumerate(("mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune"), 1):
        print(f"Rendering {planet}", flush=True)
        render(planet, i)
