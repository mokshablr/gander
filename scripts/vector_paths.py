"""Reduce traced cubic paths with a bounded geometric approximation (standard library only)."""
import math
import re


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def mul(a, k):
    return a[0] * k, a[1] * k


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def unit(a):
    length = math.hypot(*a)
    return mul(a, 1 / length) if length else (0, 0)


def at(curve, t):
    a, b, c, d = curve
    s = 1 - t
    return add(add(mul(a, s ** 3), mul(b, 3 * s * s * t)),
               add(mul(c, 3 * s * t * t), mul(d, t ** 3)))


def flatten(curve, tolerance=.12):
    a, b, c, d = curve
    direction = sub(d, a)
    length = math.hypot(*direction)
    def distance(point):
        v = sub(point, a)
        return abs(v[0] * direction[1] - v[1] * direction[0]) / length if length else math.hypot(*v)
    if max(distance(b), distance(c)) <= tolerance:
        return [a, d]
    ab, bc, cd = mul(add(a, b), .5), mul(add(b, c), .5), mul(add(c, d), .5)
    abc, bcd = mul(add(ab, bc), .5), mul(add(bc, cd), .5)
    middle = mul(add(abc, bcd), .5)
    return flatten((a, ab, abc, middle), tolerance)[:-1] + flatten((middle, bcd, cd, d), tolerance)


def fit(points, left, right, error):
    a, d = points[0], points[-1]
    chord = math.hypot(*sub(d, a))
    if len(points) == 2:
        return [(a, add(a, mul(left, chord / 3)), add(d, mul(right, chord / 3)), d)]
    distances = [0]
    for before, after in zip(points, points[1:]):
        distances.append(distances[-1] + math.hypot(*sub(after, before)))
    if distances[-1] == 0:
        return []
    params = [v / distances[-1] for v in distances]
    c00 = c01 = c11 = x0 = x1 = 0
    for point, t in zip(points, params):
        s = 1 - t
        b0, b1, b2, b3 = s ** 3, 3 * s * s * t, 3 * s * t * t, t ** 3
        v0, v1 = mul(left, b1), mul(right, b2)
        remainder = sub(point, add(mul(a, b0 + b1), mul(d, b2 + b3)))
        c00 += dot(v0, v0)
        c01 += dot(v0, v1)
        c11 += dot(v1, v1)
        x0 += dot(v0, remainder)
        x1 += dot(v1, remainder)
    determinant = c00 * c11 - c01 * c01
    alpha = (x0 * c11 - x1 * c01) / determinant if abs(determinant) > 1e-12 else -1
    beta = (c00 * x1 - c01 * x0) / determinant if abs(determinant) > 1e-12 else -1
    if min(alpha, beta) <= 1e-6 * chord:
        alpha = beta = chord / 3
    curve = (a, add(a, mul(left, alpha)), add(d, mul(right, beta)), d)
    deviations = [dot(sub(at(curve, t), p), sub(at(curve, t), p)) for p, t in zip(points, params)]
    split = max(range(1, len(points) - 1), key=lambda i: deviations[i])
    if deviations[split] <= error * error:
        return [curve]
    middle = unit(sub(points[split - 1], points[split + 1]))
    return fit(points[:split + 1], left, middle, error) + fit(points[split:], mul(middle, -1), right, error)


def contours(data):
    tokens = re.findall(r'[MCZ]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?', data)
    i = 0
    points = []
    while i < len(tokens):
        command = tokens[i]
        i += 1
        if command == 'M':
            if points:
                yield points
            points = [(float(tokens[i]), float(tokens[i + 1]))]
            i += 2
        elif command == 'C':
            values = list(map(float, tokens[i:i + 6]))
            i += 6
            curve = (points[-1], tuple(values[:2]), tuple(values[2:4]), tuple(values[4:]))
            points.extend(flatten(curve)[1:])
        elif command == 'Z':
            if points[-1] != points[0]:
                points.append(points[0])
            yield points
            points = []
        else:
            raise ValueError(f'Unsupported path command: {command}')
    if points:
        yield points


def simplify_path(data, error=.8):
    """Keep each contour and hole; replace short traced curves within source-space error."""
    def number(value):
        value = round(value, 1)
        return f'{value:g}' if value else '0'
    def pair(point):
        return number(point[0]) + ',' + number(point[1])
    out = []
    for points in contours(data):
        points = [p for i, p in enumerate(points) if i == 0 or p != points[i - 1]]
        if len(points) < 3:
            continue
        curves = fit(points, unit(sub(points[1], points[0])), unit(sub(points[-2], points[-1])), error)
        out.append('M' + pair(points[0]) + ''.join('C' + ' '.join(pair(p) for p in curve[1:]) for curve in curves) + 'Z')
    return ' '.join(out)


def path_groups(data):
    """Give each disconnected filled component its own path, keeping its holes attached."""
    pieces = ['M' + part for part in data.split('M') if part.strip()]
    shapes = []
    for piece in pieces:
        polygon = next(contours(piece))
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(polygon, polygon[1:])) / 2
        shapes.append((piece, polygon, area))
    def contains(polygon, point):
        x, y = point
        inside = False
        for a, b in zip(polygon, polygon[1:]):
            if (a[1] > y) != (b[1] > y):
                crossing = (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]
                if x < crossing:
                    inside = not inside
        return inside
    outer = [(piece, polygon, area, []) for piece, polygon, area in shapes if area >= 0]
    orphan = []
    for piece, polygon, area in shapes:
        if area >= 0:
            continue
        owners = [shape for shape in outer if contains(shape[1], polygon[0])]
        if owners:
            min(owners, key=lambda shape: shape[2])[3].append(piece)
        else:
            orphan.append(piece)
    return [' '.join([piece] + holes) for piece, _, _, holes in outer] + orphan


def compact_path(data):
    """Use relative cubic coordinates without changing any rounded geometry."""
    tokens = re.findall(r'[MCZ]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?', data)
    i = 0
    current = start = (0, 0)
    result = []
    def number(value):
        value = round(value, 1)
        return f'{value:g}' if value else '0'
    def pair(point):
        return number(point[0]) + ',' + number(point[1])
    while i < len(tokens):
        command = tokens[i]
        i += 1
        if command == 'M':
            current = start = float(tokens[i]), float(tokens[i + 1])
            i += 2
            result.append('M' + pair(current))
        elif command == 'C':
            values = list(map(float, tokens[i:i + 6]))
            i += 6
            points = [tuple(values[j:j + 2]) for j in (0, 2, 4)]
            result.append('c' + ' '.join(pair(sub(point, current)) for point in points))
            current = points[-1]
        elif command == 'Z':
            result.append('z')
            current = start
        else:
            raise ValueError(f'Unsupported path command: {command}')
    return ''.join(result)
