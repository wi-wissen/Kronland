"""Skin weights from joint positions: smooth chains instead of 'nearest bone'."""
import json, numpy as np
from sdf import step, F


class Rig:
    def __init__(s, file, extra=()):
        d = json.load(open(file)); s.names = list(d['joints']); s.pos = {k: np.array(v, F) for k, v in d['pos'].items()}
        s.parent = dict(d['parent']); s.extra = []
        for name, parent, pos in extra: s.bone(name, parent, pos)

    def bone(s, name, parent, pos): s.names.append(name); s.parent[name] = parent; s.pos[name] = np.array(pos, F); s.extra.append(name)

    def one(s, name): return lambda p: s.pack(p, {name: np.ones(len(p), F)})

    def pack(s, p, d):
        w = np.zeros((len(p), len(s.names)), F)
        for k, v in d.items(): w[:, s.names.index(k)] += np.clip(v, 0, 1)
        return w / np.maximum(w.sum(1, keepdims=True), 1e-6)

    def chain(s, p, bones, width):
        """bones[i] starts at its joint; returns weight per bone."""
        J = [s.pos[b] for b in bones]; out = {}; rest = np.ones(len(p), F); width = np.broadcast_to(width, len(bones))
        for i in range(1, len(bones)):
            d0 = J[i] - J[i - 1]; d1 = (J[i + 1] - J[i]) if i + 1 < len(bones) else d0
            d = d0 / np.linalg.norm(d0) + d1 / np.linalg.norm(d1); d /= np.linalg.norm(d)
            t = step(-width[i], width[i], (p - J[i]) @ d)
            out[bones[i - 1]] = rest * (1 - t); rest = rest * t
        out[bones[-1]] = rest; return out

    def torso(s, p): return s.chain(p, ['Hips', 'Spine02', 'Spine01', 'Spine', 'neck'], .05)

    def arm(s, p, side): return s.chain(p, [side + b for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand')], [.03, .045, .035, .018])

    def leg(s, p, side): return s.chain(p, [side + b for b in ('UpLeg', 'Leg', 'Foot', 'ToeBase')], [.03, .05, .03, .025])

    def merge(s, p, *parts):
        """parts = (mask, dict) with masks adding up to one."""
        out = {}
        for m, d in parts:
            for k, v in d.items(): out[k] = out.get(k, 0) + m * v
        return s.pack(p, out)

    def limb(s, kind):
        def f(p):
            l = (p[:, 0] > 0).astype(F); g = getattr(s, kind); return s.merge(p, (l, g(p, 'Left')), (1 - l, g(p, 'Right')))
        return f

    def shirt(s, x0=.10, x1=.18):
        def f(p):
            ax = np.abs(p[:, 0]); y0 = s.pos['LeftArm'][1]
            a = step(x0, x1, ax + .35 * np.clip(y0 - p[:, 1], -1, .05)) * step(y0 - .34, y0 - .20, p[:, 1])
            l = step(-.01, .01, p[:, 0])
            return s.merge(p, (1 - a, s.torso(p)), (a * l, s.arm(p, 'Left')), (a * (1 - l), s.arm(p, 'Right')))
        return f

    def trousers(s, hip=.05, amount=1.0):
        def f(p):
            y = s.pos['LeftUpLeg'][1]; a = step(y + hip * .9, y - hip * 1.3, p[:, 1]) * amount; l = step(-.025, .025, p[:, 0])
            return s.merge(p, (1 - a, {'Hips': np.ones(len(p), F)}), (a * l, s.leg(p, 'Left')), (a * (1 - l), s.leg(p, 'Right')))
        return f
