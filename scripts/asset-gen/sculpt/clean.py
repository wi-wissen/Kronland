"""Replace stray team colour texels (magenta) on the old mesh (hair, leather, linen): nothing there is team coloured."""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

def clean(wd, name='nelia'):
    d = np.load(f'{wd}/{name}.npz'); path = f'{wd}/{name}.color.png'; a = np.asarray(Image.open(path).convert('RGB')).copy(); H, W = a.shape[:2]; idx, uv, b = d['idx'], d['uv'] * [W, H], d['block'][d['idx'][:, 0]]
    def cover(sel):
        im = Image.new('L', (W, H)); dr = ImageDraw.Draw(im); [dr.polygon([tuple(p) for p in uv[t]], fill=1, outline=1) for t in idx[sel]]; return np.asarray(im) > 0
    old, rest = cover(b == 0), cover(b != 0); i = a.astype(int); m = (np.minimum(i[..., 0], i[..., 2]) - i[..., 1]) > 12
    area = nd.binary_dilation(old, iterations=3) & ~rest; bad = nd.binary_dilation(m & area, iterations=2) & area
    src = old & ~nd.binary_dilation(m, iterations=2); near = nd.distance_transform_edt(~src, return_distances=False, return_indices=True); a[bad] = a[near[0][bad], near[1][bad]]
    c = d['pos'][idx].mean(1); print('stray texels', (m & old).sum(), 'replaced', bad.sum(), 'of', old.sum()); Image.fromarray(a).save(path); return m & old

if __name__ == '__main__': clean(sys.argv[1])
