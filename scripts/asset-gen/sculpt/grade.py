"""Colour match without projection: every material of the existing painting moves as a whole towards its colour on the
concept sheet. Painting, eyes and edges stay as they are, so there can be no seams, smears or doubled features.
   python grade.py <workDir> <Model>      run repaint.py first: its result is only measured, then replaced"""
import sys, numpy as np, cv2
from PIL import Image

STRENGTH = {'Nelia': .45, 'Smith': .6}


def grade(wd, model, k=9):
    load = lambda n: np.asarray(Image.open(f'{wd}/{model}.{n}.png').convert('RGB'), np.float32) / 255
    old, new = load('orig'), load('color'); lab = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2LAB); A, B = lab(old).reshape(-1, 3), lab(new).reshape(-1, 3)
    team = (np.minimum(old[..., 0], old[..., 2]) - old[..., 1] > .12).ravel(); pick = np.random.default_rng(2).choice(np.nonzero(~team)[0], 60000, False); cv2.setRNGSeed(3)
    lbl, cen = cv2.kmeans(A[pick], k, None, (3, 60, .1), 4, cv2.KMEANS_PP_CENTERS)[1:]; lbl = lbl.ravel()
    shift = np.array([np.median(B[pick][lbl == i] - A[pick][lbl == i], 0) for i in range(k)]).clip([-14, -14, -14], [14, 14, 14]); shift[cen[:, 0] > 50, 0] = shift[cen[:, 0] > 50, 0].clip(-4)          # light colours stay light
    print(np.round(np.c_[cen, shift]).astype(int))
    w = np.exp(-((A[:, None] - cen[None]) ** 2).sum(-1) / (2 * 14 ** 2)) + 1e-9; w /= w.sum(1, keepdims=True); sh = (w @ shift).astype(np.float32)
    eye = np.clip((A[:, 0] - 86) / 6, 0, 1) * (np.abs(A[:, 1:]).max(1) < 9); sh *= (STRENGTH[model] * (1 - eye) * ~team)[:, None]             # eye white and team colour stay
    out = cv2.cvtColor((A + sh).astype(np.float32).reshape(old.shape), cv2.COLOR_LAB2RGB).clip(0, 1); Image.fromarray((out * 255 + .5).astype(np.uint8)).save(f'{wd}/{model}.color.png')


if __name__ == '__main__': grade(*sys.argv[1:3])
