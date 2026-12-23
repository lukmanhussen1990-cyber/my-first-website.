"""Draws the small textures: spawn eggs, muzzle flash, particle sheet and the fallback bullet.
Usage: build_icons.py <RP folder>"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

rp = sys.argv[1]
rng = np.random.RandomState(4)


def egg(paint, name, n=32, over=8):
    """Egg silhouette with a face on it, drawn large and scaled down."""
    N = n * over
    y, x = np.mgrid[0:N, 0:N] / N
    cy = 0.545
    r = np.where(y < cy, 0.455, 0.40)
    wide = 0.345 * (1 - 0.16 * np.clip((cy - y) / 0.45, 0, 1))
    d = np.sqrt(((x - 0.5) / wide) ** 2 + ((y - cy) / r) ** 2)
    inside = d < 1
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    paint(ImageDraw.Draw(im), N)
    a = np.asarray(im).astype(float)
    light = 1.10 - 0.42 * np.clip((x - 0.36) * 0.9 + (y - 0.30) * 0.9, 0, 1) - 0.30 * np.clip(d - 0.72, 0, 1) / 0.28
    a[..., :3] *= light[..., None]
    a[..., 3] = np.where(inside, 255, 0)
    rim = inside & (d > 0.90)
    a[rim, :3] *= 0.45
    small = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA').resize((n, n), Image.LANCZOS)
    s = np.asarray(small).copy()
    s[..., 3] = np.where(s[..., 3] > 110, 255, 0)
    Image.fromarray(s, 'RGBA').save(f'{rp}/textures/items/{name}.png', optimize=True)


def scp(d, N):
    e = lambda x, y, w, h, c: d.ellipse([(x - w) * N, (y - h) * N, (x + w) * N, (y + h) * N], fill=c)
    d.rectangle([0, 0, N, N], fill=(226, 217, 207, 255))
    for s in (-1, 1):
        e(0.5 + s * 0.145, 0.42, 0.115, 0.100, (92, 66, 72, 255)); e(0.5 + s * 0.145, 0.42, 0.090, 0.078, (34, 20, 24, 255)); e(0.5 + s * 0.145, 0.42, 0.048, 0.034, (246, 244, 238, 255))
        d.line([((0.5 + s * 0.15) * N, 0.52 * N), ((0.5 + s * 0.16) * N, 0.62 * N)], fill=(150, 104, 108, 255), width=int(0.018 * N))
    e(0.5, 0.56, 0.022, 0.030, (150, 130, 122, 255))
    e(0.5, 0.765, 0.125, 0.130, (58, 12, 14, 255)); e(0.5, 0.775, 0.085, 0.095, (14, 4, 5, 255))
    for i in range(5):
        x = 0.42 + i * 0.04; d.polygon([((x - 0.016) * N, 0.655 * N), ((x + 0.016) * N, 0.655 * N), (x * N, 0.70 * N)], fill=(228, 216, 180, 255))


def guard(d, N):
    P = lambda pts, c: d.polygon([(x * N, y * N) for x, y in pts], fill=c)
    d.rectangle([0, 0, N, N], fill=(206, 156, 126, 255))
    P([(0, 0), (1, 0), (1, 0.27), (0.70, 0.225), (0.30, 0.225), (0, 0.27)], (50, 36, 28, 255))
    P([(0.16, 0.34), (0.48, 0.34), (0.47, 0.46), (0.40, 0.49), (0.24, 0.49), (0.17, 0.45)], (12, 12, 15, 255))
    P([(0.52, 0.34), (0.84, 0.34), (0.83, 0.45), (0.76, 0.49), (0.60, 0.49), (0.53, 0.46)], (12, 12, 15, 255))
    P([(0.44, 0.345), (0.56, 0.345), (0.56, 0.38), (0.44, 0.38)], (12, 12, 15, 255))
    P([(0.23, 0.36), (0.29, 0.36), (0.36, 0.47), (0.31, 0.47)], (96, 112, 134, 255)); P([(0.59, 0.36), (0.65, 0.36), (0.72, 0.47), (0.67, 0.47)], (96, 112, 134, 255))
    P([(0.46, 0.47), (0.54, 0.47), (0.55, 0.55), (0.45, 0.55)], (182, 130, 102, 255))
    P([(0.42, 0.605), (0.58, 0.605), (0.58, 0.63), (0.42, 0.63)], (120, 66, 58, 255))
    P([(0, 0.70), (1, 0.70), (1, 1), (0, 1)], (40, 41, 49, 255))
    P([(0.34, 0.70), (0.66, 0.70), (0.5, 1.0)], (234, 235, 240, 255))
    P([(0.465, 0.71), (0.535, 0.71), (0.555, 0.95), (0.5, 1.0), (0.445, 0.95)], (20, 20, 26, 255))


egg(scp, 'scpguard_egg_scp_096')
egg(guard, 'scpguard_egg_bodyguard')

# muzzle flash: two stars side by side
sheet = np.zeros((64, 128, 4))
for k in range(2):
    y, x = np.mgrid[0:64, 0:64]
    dx, dy = (x - 31.5) / 32, (y - 31.5) / 32
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    spikes = sum((0.5 + 0.5 * np.cos(a * n + p)) ** e * w for n, p, e, w in ((5 + k, 0.4 + k, 6, 0.62), (3, 1.3 * k, 10, 0.40), (11, 2.1, 5, 0.18)))
    reach = 0.20 + spikes
    f = np.clip(1 - r / np.maximum(reach, 0.05), 0, 1) * np.clip((1 - r) * 5, 0, 1)
    core = np.exp(-(r / 0.20) ** 2)
    alpha = np.clip(f * 1.7 + core, 0, 1)
    heat = np.clip(f * 1.4 + core, 0, 1)
    sheet[:, k * 64:(k + 1) * 64] = np.dstack([np.full_like(r, 255), 150 + 105 * heat, 40 + 205 * heat ** 1.8, alpha * 255])
Image.fromarray(np.clip(sheet, 0, 255).astype(np.uint8), 'RGBA').save(f'{rp}/textures/particle/scpguard_flash.png', optimize=True)

# particle sheet: smoke (0,0,32), two blobs (32,0,16)(48,0,16), spark (32,16,8), streak (0,32,64x8), empty case (0,48,16x8)
bits = np.zeros((64, 64, 4))
y, x = np.mgrid[0:32, 0:32]
r = np.hypot((x - 15.5) / 16, (y - 15.5) / 16)
cloud = np.asarray(Image.fromarray((rng.rand(8, 8) * 255).astype(np.uint8)).resize((32, 32), Image.BICUBIC)) / 255
bits[0:32, 0:32] = np.dstack([np.full((32, 32, 3), 255), np.clip((1 - r) * 1.5, 0, 1) * (0.45 + 0.55 * cloud) * 255])
for k in range(2):
    y, x = np.mgrid[0:16, 0:16]
    a = np.arctan2(y - 7.5, x - 7.5)
    r = np.hypot(x - 7.5, y - 7.5) / (5.2 + 1.8 * np.sin(a * (3 + k) + k) + 0.8 * np.sin(a * 7))
    bits[0:16, 32 + k * 16:48 + k * 16] = np.dstack([np.full((16, 16, 3), 255), np.clip((1.05 - r) * 4, 0, 1) * 255])
y, x = np.mgrid[0:8, 0:8]
bits[16:24, 32:40] = np.dstack([np.full((8, 8, 3), 255), np.clip(1.25 - np.hypot(x - 3.5, y - 3.5) / 3.6, 0, 1) * 255])
y, x = np.mgrid[0:8, 0:64]
along = np.clip(x / 52, 0, 1) ** 1.4 * np.clip((63.5 - x) / 6, 0, 1)
bits[32:40, 0:64] = np.dstack([np.full((8, 64, 3), 255), along * np.exp(-((y - 3.5) / 1.9) ** 2) * 255])
case = np.zeros((8, 16, 4))
case[1:7, 1:15] = (196, 150, 62, 255); case[1:2, 1:15] = (236, 200, 116, 255); case[5:7, 1:15] = (134, 94, 32, 255); case[1:7, 1:3] = (112, 80, 30, 255)
bits[48:56, 0:16] = case
Image.fromarray(np.clip(bits, 0, 255).astype(np.uint8), 'RGBA').save(f'{rp}/textures/particle/scpguard_bits.png', optimize=True)

bullet = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
d = ImageDraw.Draw(bullet)
d.rectangle([0, 0, 15, 7], fill=(214, 168, 82, 255)); d.rectangle([0, 4, 5, 7], fill=(255, 226, 150, 255))
bullet.save(f'{rp}/textures/entity/scpguard/bullet.png', optimize=True)
