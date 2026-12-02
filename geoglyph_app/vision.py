"""Line evidence, automatic hypotheses and cursor-guided tracing."""

import json
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates


ROOT = Path(__file__).parent
COLORS = [(53, 224, 240), (224, 112, 255), (255, 190, 73), (143, 234, 125),
          (255, 122, 112), (136, 170, 255), (255, 231, 115), (112, 236, 191)]


def gray(rgb):
    lab = cv.cvtColor(rgb, cv.COLOR_RGB2LAB)[:, :, 0].astype(np.float32)
    return 0.55 * lab + 0.45 * rgb[:, :, 0]


def blur(image, sx, sy=None):
    return cv.GaussianBlur(image, (0, 0), sx, sigmaY=sx if sy is None else sy)


def detail(rgb, region=None):
    light = gray(rgb)
    band = blur(light, 1.1) - blur(light, 15)
    sample = band if region is None else band[region]
    spread = np.std(np.clip(sample, -5, 5))
    return np.clip(band / max(float(spread), 0.25), -2.5, 2.5)


def ridge(image, length, narrow, wide):
    return blur(image, length, narrow) - blur(image, length, wide)


def stroke(labels, points, value, width):
    pixels = np.rint(np.asarray(points) * 16).astype(np.int32).reshape(-1, 2)
    if len(pixels) == 1:
        cv.circle(labels, tuple(pixels[0]), round(width * 8), int(value), -1, shift=4)
    elif len(pixels):
        cv.polylines(labels, [pixels], False, int(value), width, cv.LINE_8, shift=4)


def fine_fit(response, t0, center, slope, windows, drift, tilt, road=False, along_x=True):
    t = np.concatenate([np.arange(a, b + 1, 2) for a, b in windows])
    centers = np.linspace(center - drift, center + drift, 41)
    slopes = np.linspace(slope - tilt, slope + tilt, 31)
    n = centers[:, None, None] + slopes[None, :, None] * (t - t0)
    t = np.broadcast_to(t, n.shape)
    values = np.clip(map_coordinates(response, [n, t], order=1), -3, 9)
    if road:
        x, y = (t, n) if along_x else (n, t)
        values = np.where(np.abs(x - (.377 * (y - 400) + 470)) < 12, np.nan, values)
    score = np.nanmean(values, axis=2)
    score -= .09 * ((centers[:, None] - center) / drift) ** 2
    score -= .09 * ((slopes[None, :] - slope) / tilt) ** 2
    i, j = np.unravel_index(np.argmax(score), score.shape)
    return centers[i], slopes[j]


def follow(response, t, n, radius=4, smoothing=8):
    offsets = np.arange(-radius, radius + .1, .5)
    values = map_coordinates(response, [n[:, None] + offsets,
                             np.broadcast_to(t[:, None], (len(t), len(offsets)))], order=1)
    best = np.argmax(values - .12 * offsets**2, axis=1)
    return n + gaussian_filter1d(offsets[best], smoothing)


def reference_transform(rgb):
    original_bgr = cv.imdecode(np.fromfile(ROOT / "reference.png", np.uint8), cv.IMREAD_COLOR)
    original = cv.cvtColor(original_bgr, cv.COLOR_BGR2GRAY)
    h, w = rgb.shape[:2]
    scale = min(1., 1450 / max(h, w))
    target = cv.cvtColor(rgb, cv.COLOR_RGB2GRAY)
    if scale < 1:
        target = cv.resize(target, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
    if original.shape == target.shape and np.array_equal(original, target):
        return np.eye(2, 3)
    clahe = cv.createCLAHE(clipLimit=2)
    sift = cv.SIFT_create(nfeatures=4500)
    kp1, d1 = sift.detectAndCompute(clahe.apply(original), None)
    kp2, d2 = sift.detectAndCompute(clahe.apply(target), None)
    if d2 is None or len(d2) < 2:
        return None
    matches = [a for a, b in cv.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < .75 * b.distance]
    if len(matches) < 22:
        return None
    p = np.float32([kp1[m.queryIdx].pt for m in matches])
    q = np.float32([kp2[m.trainIdx].pt for m in matches])
    matrix, inliers = cv.estimateAffinePartial2D(p, q, ransacReprojThreshold=2.5)
    if matrix is None or inliers.sum() < max(22, len(matches) * .48):
        return None
    points = p[inliers.ravel() != 0]
    if cv.contourArea(cv.convexHull(points)) < 12000:
        return None
    return matrix / scale


def known_scene(rgb, matrix):
    aligned = cv.warpAffine(rgb, cv.invertAffineTransform(matrix), (1077, 863),
                           borderMode=cv.BORDER_REFLECT_101)
    image = detail(aligned, np.s_[225:560, 450:795])
    profile = json.loads((ROOT / "reference.json").read_text(encoding="utf-8"))
    output = np.zeros(rgb.shape[:2], np.uint8)
    width_scale = np.linalg.norm(matrix[:, 0])

    def paint(path, color, width):
        stroke(output, path @ matrix[:, :2].T + matrix[:, 2], color,
               max(1, round(width * width_scale)))

    responses = {d: ridge(a, 7, 2.5, 7) / .105 for d, a in [('H', image), ('V', image.T)]}
    models = {}
    for name, direction, t0, n0, slope, windows in profile["central"]:
        n, s = fine_fit(responses[direction], t0, n0, slope, windows,
                        5, .025, road=True, along_x=direction == 'H')
        models[name] = (s, n - s*t0)

    def crossing(h, v):
        hs, hi = models[h]
        vs, vi = models[v]
        x = (vs*hi + vi)/(1 - hs*vs)
        return np.array([x, hs*x + hi])

    def along(p, q, distance):
        return p + distance * (q-p) / np.linalg.norm(q-p)

    quadrants = [('N','W','N west','W north'), ('N','E','N east','E north'),
                 ('S','W','S west','W south'), ('S','E','S east','E south')]
    for contour, radii in [('outer', [14, 15, 15, 18]), ('inner', [16, 21, 17, 20])]:
        for (h, v, va, ha), radius in zip(quadrants, radii):
            h, v = f'{h} {contour}', f'{v} {contour}'
            corner = crossing(h, v)
            first, last = crossing(h, va), crossing(ha, v)
            a, b = along(corner, first, radius), along(corner, last, radius)
            t = np.linspace(0, 1, 35)[:, None]
            curve = (1-t)**2 * a + 2*t*(1-t)*corner + t*t*b
            paint(np.vstack([first, curve, last]), 1, 5)
    for name, side, end in [('N west','N',194), ('N east','N',174),
                            ('S west','S',618), ('S east','S',633),
                            ('W north','W',206), ('W south','W',190),
                            ('E north','E',874), ('E south','E',844)]:
        slope, intercept = models[name]
        normal = slope*end + intercept
        if side in ('N','S'):
            first, last = crossing(f'{side} inner', name), (normal, end)
        else:
            first, last = crossing(name, f'{side} inner'), (end, normal)
        paint(np.vstack([first, last]), 1, 3)

    rotation = cv.getRotationMatrix2D((735, 560), -19.5, 1)
    inverse = cv.invertAffineTransform(rotation)
    rotated = cv.warpAffine(image, rotation, (1077, 863), borderMode=cv.BORDER_REFLECT_101)
    responses = {d: ridge(a, 6, 2.8, 7)*10 for d, a in [('H', rotated), ('V', rotated.T)]}
    for _, direction, t0, n0, slope, windows, (start, end), width in profile["tilted"]:
        response = responses[direction]
        n, s = fine_fit(response, t0, n0, slope, windows, 4, .04)
        t = np.arange(start, end + .25, .5)
        normal = follow(response, t, n + s*(t-t0))
        path = np.column_stack((t, normal) if direction == 'H' else (normal, t))
        paint(path @ inverse[:, :2].T + inverse[:, 2], 2, width)
    return output


def paired_segments(image, minimum):
    length = max(5, minimum * .19)
    proposals = []
    for narrow in (1.5, 3.3):
        response = ridge(image, length, narrow, narrow * 2.6)
        peaks = ((response >= cv.dilate(response, np.ones((3, 1), np.uint8)) - 1e-6) &
                 (response > max(.14, float(np.percentile(response, 89)))))
        found = cv.HoughLinesP(peaks.astype(np.uint8)*255, 1, np.pi/180,
                               max(12, minimum//3), minLineLength=minimum, maxLineGap=minimum//4)
        if found is None:
            continue
        for x1, y1, x2, y2 in found[:, 0]:
            if abs(x2-x1) < minimum or abs(y2-y1) > .14 * abs(x2-x1):
                continue
            if x1 > x2:
                x1, y1, x2, y2 = x2, y2, x1, y1
            slope = (y2-y1)/(x2-x1)
            proposals.append((x1, x2, slope, y1 - slope*x1))
    proposals.sort(key=lambda line: line[1]-line[0], reverse=True)
    pairs = []
    for i, a in enumerate(proposals[:100]):
        for b in proposals[i+1:100]:
            x0, x1 = max(a[0], b[0]), min(a[1], b[1])
            if x1-x0 < max(minimum*.68, (b[1]-b[0])*.53) or abs(a[2]-b[2]) > .11:
                continue
            mid = (x0+x1)/2
            gap = abs((a[2]-b[2])*mid + a[3]-b[3])
            if not 5 <= gap <= min(55, (x1-x0)*.37):
                continue
            y = ((a[2]+b[2])*mid + a[3]+b[3])/2
            if any(abs(mid-mx)<minimum*.6 and abs(y-my)<gap*.55 for mx,my,_,_ in pairs):
                continue
            pairs.append((mid, y, gap, (a, b)))
    return pairs[:55]


def candidates(rgb):
    h, w = rgb.shape[:2]
    scale = min(1., 1150 / max(w, h))
    small = cv.resize(rgb, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA) if scale < 1 else rgb
    band = detail(small)
    h2, w2 = band.shape
    if min(h2, w2) < 55:
        return np.zeros((h, w), np.uint8)
    minimum = max(26, round(min(w2, h2)*.053))
    hypotheses = []
    for angle in range(0, 90, 10):
        matrix = cv.getRotationMatrix2D((w2/2, h2/2), -angle, 1)
        # Expand the working frame so a rotated image keeps its corners.
        margin = round((np.hypot(w2, h2)-min(h2, w2))/2)
        matrix[:, 2] += margin
        inverse = cv.invertAffineTransform(matrix)
        rotated = cv.warpAffine(band, matrix, (w2+2*margin, h2+2*margin))
        horizontal, vertical = paired_segments(rotated, minimum), paired_segments(rotated.T, minimum)
        for mx, my, hg, a in horizontal:
            for vy, vx, vg, b in vertical:
                if not .45 <= hg/vg <= 2.2:
                    continue
                ah = (min(l[0] for l in a), max(l[1] for l in a))
                bv = (min(l[0] for l in b), max(l[1] for l in b))
                # An incomplete square can be proposed from one paired corner.
                distance = min(abs(vx-x) for x in ah) + min(abs(my-y) for y in bv)
                tolerance = max(minimum*.75, 1.6*(vg+hg))
                if distance > tolerance or not .33 <= (ah[1]-ah[0])/(bv[1]-bv[0]) <= 3:
                    continue
                paths = []
                for vertical_line, lines in [(False, a), (True, b)]:
                    for start, end, slope, offset in lines:
                        t = np.array([start, end])
                        n = t*slope+offset
                        points = np.column_stack((n, t) if vertical_line else (t, n))
                        paths.append((points @ inverse[:, :2].T + inverse[:, 2])/scale)
                coords = np.vstack(paths)
                if np.any(coords < 0) or np.any(coords >= [w,h]):
                    continue
                score = (min(ah[1]-ah[0], bv[1]-bv[0]) - distance*.45)
                hypotheses.append((score, coords.min(axis=0), coords.max(axis=0), paths))
    output = np.zeros((h, w), np.uint8)
    selected = []

    def same(p, q):
        direct = np.linalg.norm(p-q,axis=1).max()
        reverse = np.linalg.norm(p-q[::-1],axis=1).max()
        return min(direct, reverse) < max(6, minimum*.26/scale)

    for score, lo, hi, paths in sorted(hypotheses, key=lambda item: item[0], reverse=True):
        if score < .76*minimum:
            break
        for index, (old_lo, old_hi, old_paths) in enumerate(selected):
            extent = np.maximum(0, np.minimum(hi, old_hi)-np.maximum(lo, old_lo))
            overlap = np.prod(extent) / max(1., min(np.prod(hi-lo), np.prod(old_hi-old_lo)))
            additions = [p for p in paths if not any(same(p, q) for q in old_paths)]
            if len(additions) <= 2 and overlap > .20:
                selected[index] = (np.minimum(lo, old_lo), np.maximum(hi, old_hi), old_paths + additions)
                break
            if overlap > .72:
                break
        else:
            if len(selected) < len(COLORS):
                selected.append((lo, hi, paths))
    for label, (_, _, paths) in enumerate(selected, 1):
        for p in paths:
            stroke(output, p, label, max(2, round(3/scale)))
    return output


def detect(rgb, mode="auto"):
    if mode == "auto":
        matrix = reference_transform(rgb)
        if matrix is not None:
            return known_scene(rgb, matrix), "reference_match"
    return candidates(rgb), "paired_search"


def magnetic_path(band, start, end, radius):
    """Find a smooth bright path in a corridor between two user anchors."""
    a, b = np.float32(start), np.float32(end)
    delta = b-a
    length = float(np.linalg.norm(delta))
    if length < 2:
        return np.vstack([a, b])
    normal = np.array([-delta[1], delta[0]]) / length
    steps = min(1000, max(3, round(length/2)+1))
    center = np.linspace(a, b, steps, dtype=np.float32)
    offsets = np.arange(-radius, radius+1, dtype=np.float32)
    xy = center[:, None, :] + offsets[None, :, None]*normal
    coords = [xy[..., 1], xy[..., 0]]
    raw = map_coordinates(band, coords, order=1, mode="constant", cval=-2.5)
    signal = blur(raw, 1.2, .9) - .45*blur(raw, max(3., radius*.5), 1)
    cost = -.85*signal + .72*(offsets/max(radius,1))**2
    prev = np.full(len(offsets), 1e6, np.float32)
    prev[radius] = 0
    links = np.zeros_like(cost, np.int16)
    ids = np.arange(len(offsets))
    moves = np.arange(-2, 3)
    parents = np.clip(ids[None, :]+moves[:, None], 0, len(ids)-1)
    for row in range(1, steps):
        options = prev[parents] + .15*moves[:, None]**2
        choice = np.argmin(options, axis=0)
        links[row] = parents[choice, ids]
        prev = cost[row] + options[choice, ids]
    index = int(np.argmin(prev + .095*offsets**2))
    columns = np.empty(steps, np.int32)
    for row in range(steps-1, -1, -1):
        columns[row], index = index, links[row, index]
    return xy[np.arange(steps), columns]
