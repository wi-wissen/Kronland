"""Shared pieces: hands with real fingers, boots, cloth folds, leather and metal colouring."""
import numpy as np
from sdf import *


def hand_frame(elbow, wrist, thumb=(0, 0, 1)):
    d = np.asarray(wrist, float) - elbow; d /= np.linalg.norm(d); t = np.asarray(thumb, float); t = t - d * (t @ d); t /= np.linalg.norm(t)
    n = np.cross(d, t); n = n if n[0] * wrist[0] < 0 else -n                    # palm looks to the body
    return d, t, n


def hand(p, elbow, wrist, bend=(12, 18, 16), scale=1.0, thumb_in=.35, spread=1.0, fr=None):
    """bend = degrees per finger joint; (72, 85, 60) is a fist."""
    d, t, n = fr or hand_frame(elbow, wrist); s = scale; w = np.asarray(wrist, float)
    R = np.array([t, d, n], F)
    o = ell(p, w + d * .036 * s, np.array([.031, .040, .0170]) * s, R)
    o = smin(o, cone(p, w - d * .012 * s, w + d * .016 * s, .0205 * s, .023 * s), .018 * s)
    fold = sum(bend) > 150
    for i, (u, L, r) in enumerate(((.0225, .047, .0112), (.0075, .053, .0116), (-.0075, .049, .0112), (-.0215, .040, .0100))):
        a = w + (d * (.064 - .004 * abs(i - 1.2)) + t * u) * s; ang = 0.; f = None
        side = 0 if fold else (1.4 - i) * .07 * spread
        for j, l in enumerate((.44, .32, .24)):
            ang += np.radians(bend[j] * (1 + .10 * i if not fold else 1)); v = d * np.cos(ang) + n * np.sin(ang) + t * side
            b = a + v * L * l * s * (1.12 if fold else 1); q = cone(p, a, b, r * (1 - .10 * j) * s, r * (1 - .10 * (j + 1)) * s)
            f = q if f is None else smin(f, q, .004 * s); a = b
        o = smin(o, f, .0045 * s)
    # thumb
    a = w + (d * .016 + t * .020 + n * .004) * s
    if fold: b = w + (d * .050 + t * .036 + n * .022) * s; c = w + (d * .064 + t * .020 + n * .046) * s
    else: b = a + (d * .026 + t * .020 + n * .008 * thumb_in * 3) * s; c = b + (d * .028 + t * .006 + n * .010 * thumb_in * 2) * s
    return smin(smin(o, cone(p, a, b, .0145 * s, .0125 * s), .012 * s), cone(p, b, c, .0125 * s, .0100 * s), .004 * s)


def boot(p, ankle, toe, top, r=(.052, .056), size=1.0, slant=0.0):
    """Sturdy round boot: shaft up to `top` (point), foot towards toe. Returns (upper, sole)."""
    a = np.asarray(ankle, F); t = np.asarray(toe, F); f = t - a; f[1] = 0; f = f / np.linalg.norm(f); up = np.array([0, 1, 0], F)
    R = np.array([np.cross(up, f), up, f], F); g = np.array([a[0], 0, a[2]], F); s = size
    d = cone(p, a - up * .02, top, r[0] * s, r[1] * s)
    foot = ell(p, g + f * .062 * s + up * .040 * s, np.array([.054, .050, .098]) * s, R)
    foot = smin(foot, ell(p, g + f * .110 * s + up * .036 * s, np.array([.055, .043, .056]) * s, R), .02)
    foot = smin(foot, ell(p, g - f * .012 * s + up * .042 * s, np.array([.048, .052, .054]) * s, R), .02)
    d = smin(d, foot, .035); d = np.maximum(d, .012 * s - p[..., 1])
    ol = np.minimum(ell(p, g + f * .100 * s, np.array([.062, .2, .074]) * s, R), ell(p, g - f * .008 * s, np.array([.054, .2, .062]) * s, R))
    ol = smin(ol, box(p, g + f * .045 * s, np.array([.050, .1, .06]) * s, .03 * s, R), .02)
    sole = smax(ol, np.abs(p[..., 1] - .0115 * s) - .0115 * s, .006)
    return d, sole


def shade(c, p, n, amt=.16, seed=0, freq=26):
    """Hand-painted feel: broad brush variation, lighter on top, darker below."""
    k = 1 + amt * .5 * noise(p, freq, seed) + amt * .55 * n[:, 1]
    return np.clip(c * k[:, None], 0, 1)


def flat(h, amt=.16, seed=0, freq=26):
    c = hexc(h) if isinstance(h, str) else h
    return lambda p, n: shade(np.repeat(c[None], len(p), 0), p, n, amt, seed, freq)


def leather(h, light='b07a48', seed=3, stitch=None):
    c, l = hexc(h), hexc(light)
    def f(p, n):
        o = shade(np.repeat(c[None], len(p), 0), p, n, .30, seed, 38)
        o = mix(o, l[None], (step(.45, 1.1, noise(p, 60, seed + 9)) * .22)[:, None])
        if stitch is not None:
            d, along = stitch(p); o = mix(o, hexc('d9b483')[None], (step(.0022, .0012, np.abs(d)) * (np.sin(along * 520) > -.1) * .8)[:, None])
        return o
    return f


def metal(h='6d7076', seed=5):
    c = hexc(h)
    return lambda p, n: np.clip(shade(np.repeat(c[None], len(p), 0), p, n, .34, seed, 44) + (step(.55, 1, noise(p, 90, seed)) * .07)[:, None], 0, 1)


def weave(freq=1700, amp=.0011):
    """Cloth: soft wrinkles plus a very fine weave."""
    def f(p):
        r = 1 - np.abs(noise(p * np.array([1, .6, 1], F), 26, 7)); r2 = 1 - np.abs(noise(p * np.array([.7, 1, 1], F), 55, 9))
        return amp * r ** 5 + amp * .45 * r2 ** 6 + .00010 * np.sin(p[:, 0] * freq + p[:, 2] * freq * .5) * np.sin(p[:, 1] * freq)
    return f
def grain(amp=.0006, seed=2): return lambda p: amp * (noise(p, 150, seed) + .6 * noise(p, 320, seed + 1))
