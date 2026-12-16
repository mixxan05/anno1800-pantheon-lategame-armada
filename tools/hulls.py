"""Procedural geometry. X points forward, Z points up, origin at waterline."""

from math import cos, sin, tau, pi
from mathutils import Vector

NAMES = ("hephaistos", "poseidon", "artemis", "hermes", "zeus")
LIMITS = (22000, 10000, 3500, 900)
TRIM, DECK, LIGHT, BLACK, GLASS, GRAPHITE = range(2, 8)
SIDES = (-1, 1)


class Hull:
    def __init__(self, name, lod, portrait=False):
        self.name = name
        self.lod = lod
        self.portrait = portrait
        self.vertices, self.faces, self.colors = [], [], []
        self.mounts, self.funnels = [], []
        self.smooth_faces = range(0)
        self.segments = (16, 10, 6, 4)[lod]
        if name in NAMES[:3]:
            self.steamer()
        else:
            self.airship()

    def face(self, indices, paint):
        self.faces.append(tuple(indices))
        self.colors.append(paint)

    def loft(self, sections, paint, cap=None):
        """Loft successive cross sections, counterclockwise about the sweep axis."""
        start = len(self.vertices)
        n = len(sections[0])
        for row, section in enumerate(sections):
            self.vertices.extend(section)
            if row == 0:
                self.face(reversed(range(start, start + n)), paint)
                continue
            offset = start + n * (row - 1)
            for k in range(n):
                a, b = offset + k, offset + (k + 1) % n
                self.face((a, b, b + n, a + n), paint)
        self.face(
            range(len(self.vertices) - n, len(self.vertices)),
            paint if cap is None else cap,
        )

    def box(self, center, dims, paint, taper=1, cap=None):
        x, y, z = center
        a, b, c = (length / 2 for length in dims)
        corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        self.loft(
            [
                [(x + a * i * f, y + b * j * f, z + h) for i, j in corners]
                for f, h in [(1, -c), (taper, c)]
            ],
            paint,
            cap,
        )

    def rod(self, start, end, r, paint, n=None, taper=1, cap=None):
        axis = (Vector(end) - Vector(start)).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        count = n or self.segments
        ring = [
            r * (cos(tau * i / count) * u + sin(tau * i / count) * v)
            for i in range(count)
        ]
        self.loft(
            [
                [tuple(Vector(p) + f * q) for q in ring]
                for p, f in [(start, 1), (end, taper)]
            ],
            paint,
            cap,
        )

    def post(self, x, y, z, r, h, paint, **kw):
        self.rod((x, y, z), (x, y, z + h), r, paint, **kw)

    def armor(self, x, y, z, length, width, height, paint, taper=0.85, cap=9):
        """Chamfered heavy plate with a raked upper rim."""
        bevel = min(length, width) * 0.21
        a, b = length / 2, width / 2
        rim = [
            (-a, -b + bevel),
            (-a + bevel, -b),
            (a - bevel, -b),
            (a, -b + bevel),
            (a, b - bevel),
            (a - bevel, b),
            (-a + bevel, b),
            (-a, b - bevel),
        ]
        self.loft(
            [
                [(x + dx * f, y + dy * f, z + h) for dx, dy in rim]
                for f, h in [(1, 0), (taper, height)]
            ],
            paint,
            cap,
        )

    def battery(self, x, y, z, r, angle=0, rise=0.2, primary=False):
        # Moving primary models are supplied by the game. Secondary silhouettes
        # remain part of the mesh at every distance.
        if primary:
            self.mounts.append((x, y, z))
        base_height = 0.72 if primary and self.name in ("hermes", "zeus") else 0.19
        self.post(
            x,
            y,
            z - base_height,
            r,
            base_height,
            0,
            n=(12, 8, 6, 4)[self.lod],
            cap=BLACK,
        )
        if self.lod < 2:
            self.post(x, y, z - 0.066, r * 1.04, 0.05, TRIM, n=8)
        if primary and not self.portrait:
            return
        if self.lod >= 2:
            self.box((x, y, z + r * 0.31), (1.55 * r, 1.52 * r, r * 0.65), 9, 0.77)
        else:
            self.armor(x, y, z, 1.99 * r, 1.78 * r, 0.85 * r, 9, 0.71, 8)
            if not self.lod:
                self.armor(
                    x, y, z + r * 0.84, r * 1.31, r * 1.13, 0.085 * r, BLACK, 1, 14
                )
                self.post(
                    x - r * 0.27, y, z + r * 0.92, r * 0.28, 0.11 * r, 0, n=8, cap=9
                )

        def point(t, d):
            return (
                x + r * (t * cos(angle) - d * sin(angle)),
                y + r * (t * sin(angle) + d * cos(angle)),
                z + r * (0.39 + t * rise),
            )

        tubes = (
            [0]
            if self.lod >= 2
            else (
                [-0.44, 0, 0.44]
                if primary or self.name == "poseidon"
                else [-0.32, 0.32]
            )
        )
        for d in tubes:
            end = 3.6 if primary else 3
            self.rod(
                point(0.43, d),
                point(end, d),
                r * (0.21 if self.lod >= 2 else 0.126),
                BLACK,
                (8, 5, 4, 3)[self.lod],
                0.8,
            )
            if self.lod == 0:
                self.rod(point(0.6, d), point(1.49, d), r * 0.18, 0, 8, 0.9)
                self.rod(
                    point(end - 0.28, d), point(end, d), r * 0.131, 14, 8, cap=BLACK
                )
                self.rod(point(1.47, d), point(1.58, d), r * 0.17, TRIM, 6)

    def tower(self, x, z, escort):
        lod = self.lod
        self.armor(x, 0, z, 2.08, 1.85, 1.68, 0, 0.59)
        for level, (length, width) in enumerate(
            [(1.92, 1.91), (1.38, 1.54), (1.55, 2.18), (1, 1.14)]
        ):
            h = z + 0.2 + level * 0.49
            if lod == 3 and level not in (0, 2):
                continue
            self.armor(x, 0, h, length, width, 0.28, 9 if level % 2 else 8, 0.93)
            if lod < 3:
                self.armor(
                    x,
                    0,
                    h + 0.27,
                    length * 0.94,
                    width * 0.94,
                    0.17,
                    GLASS,
                    1.06,
                    BLACK,
                )
                self.armor(
                    x, 0, h + 0.44, length + 0.09, width + 0.09, 0.067, TRIM, 1, 0
                )
            if lod < 2:
                for side in SIDES:
                    for k in range(-2, 3):
                        self.box(
                            (x + k * length * 0.134, side * width * 0.484, h + 0.364),
                            (0.045, 0.056, 0.2),
                            9,
                        )
                        self.box(
                            (x + side * length * 0.486, k * width * 0.134, h + 0.364),
                            (0.056, 0.045, 0.2),
                            9,
                        )
        h = z + 2.18
        self.post(x, 0, h, 0.34, 0.56, 14, taper=0.67)
        self.box(
            (x, 0, h + 0.55), (0.35, 2.02 if escort else 1.48, 0.22), 9, 0.88, BLACK
        )
        self.post(x, 0, h + 0.44, 0.088, 1.54, 0, n=6, taper=0.33)
        if lod >= 2:
            return
        for side in SIDES:
            self.rod(
                (x - 0.46, side * 0.48, z + 1.64), (x, 0, h + 1.26), 0.066, 0, 6, 0.56
            )
            self.box(
                (x, side * (0.96 if escort else 0.68), h + 0.56),
                (0.41, 0.24, 0.31),
                BLACK,
                0.92,
                9,
            )
            for width, dz in [(0.92, 0.93), (0.62, 1.42)]:
                self.rod((x, 0, h + dz), (x, side * width, h + dz), 0.029, 0, 5)
                self.rod(
                    (x, side * width, h + dz), (x, 0, h + dz + 0.38), 0.011, BLACK, 3
                )
                self.post(x, side * width, h + dz, 0.014, 0.3, TRIM, n=4)

    def chimney(self, x, h, r):
        self.funnels.append((x - 0.25, 0, h))

        def section(z, scale):
            return [
                (
                    x
                    - 0.25 * (z - 1.5) / (h - 1.5)
                    + r * scale * 1.24 * cos(tau * i / self.segments),
                    r * scale * sin(tau * i / self.segments),
                    z,
                )
                for i in range(self.segments)
            ]

        self.loft([section(1.5, 1.1), section(h, 1)], 0, BLACK)
        if self.lod == 3:
            return
        for offset, tone, size in [
            (0, BLACK, 0.26),
            (0.26, TRIM, 0.09),
            (0.73, 14, 0.09),
            (1.42, BLACK, 0.17),
        ]:
            self.loft(
                [section(h - offset - size, 1.11), section(h - offset, 1.1)],
                tone,
                BLACK,
            )
        if self.lod < 2:
            for side in SIDES:
                for dx in (-0.17, 0.17):
                    self.rod(
                        (x + dx, side * r * 1.09, 1.77),
                        (x + dx - 0.23, side * r * 1.09, h - 0.43),
                        0.04,
                        9,
                        6,
                    )
            if self.lod == 0:
                for k in range(12):
                    t = tau * k / 12
                    self.rod(
                        (x + r * 1.35 * cos(t), r * 1.09 * sin(t), 1.96),
                        (x - 0.23 + r * 1.26 * cos(t), r * 1.01 * sin(t), h - 0.32),
                        0.022,
                        14,
                        4,
                    )

    def steamer(self):
        cargo = self.name == "hephaistos"
        escort = self.name == "artemis"
        lod = self.lod
        stations = [
            (-7.35, 0.56),
            (-7.01, 1.13),
            (-6.3, 1.49),
            (-5, 1.66),
            (-3.1, 1.78),
            (0, 1.78),
            (2.9, 1.78),
            (4.38, 1.63),
            (5.54, 1.29),
            (6.65, 0.78),
            (7.89, 0.035),
        ]
        if lod == 3:
            stations = stations[::2]

        def outline(z, f):
            return [
                (x * (0.93 + 0.07 * f), side * w * f, z + max(x - 4, 0) ** 2 * 0.027)
                for side in SIDES
                for x, w in (stations if side < 0 else stations[::-1])
            ]

        bands = [
            (-0.82, 0.61, 1),
            (0.06, 0.93, BLACK),
            (0.31, 0.99, 0),
            (0.84, 1.02, 14),
            (0.95, 1.035, BLACK),
            (1.21, 1, 9),
            (1.31, 1.012, 0),
            (1.38, 1, TRIM),
        ]
        if lod == 3:
            bands = [bands[0], bands[2], bands[-1]]
        self.waterline = [(x, y, 0) for x, y, _ in outline(0, 0.93) if y < 0]
        self.loft([outline(z, f) for z, f, _ in bands], 0, DECK)
        n = 2 * len(stations)
        for row, (_, _, tone) in enumerate(bands[1:]):
            self.colors[1 + row * n : 1 + (row + 1) * n] = [tone] * n
        self.armor(
            -2.96 if cargo else -0.27,
            0,
            1.32,
            4.18 if cargo else 5.88,
            2.52,
            0.64,
            0,
            0.91,
            14,
        )
        self.tower(-2.06 if cargo else 1.13, 1.9, escort)
        stacks = (
            [-3.71, -4.92]
            if cargo
            else ([-0.67, -2.1] if escort else [-0.56, -1.8, -3.04])
        )
        for i, x in enumerate(stacks):
            self.chimney(
                x, (3.78 if cargo else 4.49) - 0.18 * i, 0.48 if escort else 0.405
            )
        if cargo:
            for x in (0.04, 1.97, 3.9):
                self.armor(x, 0, 1.36, 1.68, 1.97, 0.51, 0, 0.87)
                if lod < 3:
                    for k in range(-3, 4):
                        self.box((x + k * 0.187, 0, 1.88), (0.084, 1.56, 0.07), 14)
            for x in (1.01, 2.94):
                self.post(x, 0, 1.38, 0.155, 1.96, 9, taper=0.69)
                for side in SIDES:
                    tip = (x + 0.93, side * 1.12, 2.91)
                    self.rod((x, 0, 1.89), tip, 0.1, 0, 6, 0.68)
                    if lod < 3:
                        self.rod((x, 0, 3.34), tip, 0.028, TRIM, 4)
                        self.rod(tip, (tip[0], tip[1], 2.13), 0.019, BLACK, 4)
            main = [(5.68, 1.85, 0.61)]
        elif escort:
            main = [
                (5.68, 1.84, 0.74),
                (3.51, 2.46, 0.81),
                (-3.84, 2.36, 0.81),
                (-5.96, 1.76, 0.71),
            ]
        else:
            main = [(5.65, 1.88, 0.94), (3.47, 2.79, 1.02), (-5.15, 1.97, 1.05)]
        for x, z, r in main:
            self.post(x, 0, 1.36, r * 1.06, z - 1.53, 14, taper=0.91)
            self.battery(x, 0, z, r, 0 if x > 0 else pi, 0.39 if escort else 0.15, True)
        for side in SIDES:
            positions = (
                [-5.9, -3.5, -1.84, 1, 3]
                if cargo
                else (
                    [-4.59, -3.27, -1.99, -0.69, 0.62, 1.95, 3.24, 4.53]
                    if escort
                    else [-3.96, -2.55, -1.14, 0.27, 1.68, 3.09, 4.5]
                )
            )
            for i, x in enumerate(positions):
                if lod == 3 and i % 2:
                    continue
                y = side * (1.29 if abs(x) > 4 else 1.52)
                h = 1.76 + (0.49 * (i % 2) if escort else 0.13 * (i % 2))
                r = 0.36 if cargo else (0.432 if escort else 0.485)
                self.armor(x, y, 0.97, 1.19, r * 2.22, h - 1.12, 14, 1.06, 0)
                angle = side * (0.83 if x > 0 else pi - 0.83)
                self.battery(x, y, h, r, angle, 0.81 if escort else 0.24)
            if lod == 3:
                continue
            # A second, raised belt of chamfered, riveted steel plates.
            for i in range(11):
                x = (i - 5) * 0.9
                y = side * (1.82 - 0.075 * max(0, abs(x) - 3))
                self.armor(
                    x, y, 0.27, 0.869, 0.26, 0.69, 9 if i in (1, 9) else 14, 0.91, 0
                )
                if lod == 0:
                    self.box((x, y + side * 0.115, 0.61), (0.585, 0.066, 0.39), 0, 0.94)
                    for dx in (-0.27, 0.27):
                        for h in (0.47, 0.75):
                            self.rod(
                                (x + dx, y + side * 0.14, h),
                                (x + dx, y + side * 0.17, h),
                                0.026,
                                TRIM,
                                4,
                            )
            if lod < 2:
                line = outline(1.38, 0.984)
                line = line[: len(stations)] if side < 0 else line[len(stations) :]
                for a, b in zip(line, line[1:]):
                    self.rod(
                        Vector(a) + Vector((0, 0, 0.19)),
                        Vector(b) + Vector((0, 0, 0.19)),
                        0.018,
                        9,
                        4,
                    )
                    count = (
                        int((Vector(b) - Vector(a)).length / 0.38) + 1
                        if lod == 0
                        else 1
                    )
                    for k in range(count):
                        self.post(
                            *Vector(a).lerp(Vector(b), k / count), 0.015, 0.2, 9, n=4
                        )
                for j in range(32):
                    x = -5.82 + j * 0.37
                    w = next(
                        wa + (wb - wa) * (x - a) / (b - a)
                        for (a, wa), (b, wb) in zip(stations, stations[1:])
                        if a <= x <= b
                    )
                    self.rod(
                        (x, side * w, 1.1),
                        (x, side * (w + 0.067), 1.1),
                        0.074,
                        TRIM,
                        8,
                        cap=BLACK,
                    )
                self.rod(
                    (6.28, side * 0.99, 1.46),
                    (6.26, side * 1.05, 0.61),
                    0.053,
                    BLACK,
                    6,
                )
                for dx in SIDES:
                    self.rod(
                        (6.26, side * 1.05, 0.61),
                        (6.26 + dx * 0.28, side * (1.06 - dx * 0.13), 0.91),
                        0.068,
                        BLACK,
                        6,
                    )
                self.rod(
                    (6.28, side * 0.88, 1.38),
                    (6.28, side * 1.12, 1.38),
                    0.146,
                    9,
                    10,
                    cap=BLACK,
                )
                if not cargo:
                    # Suspended lifeboats along the upper deck.
                    for x in (-1.97, -0.55):
                        self.armor(
                            x, 0.88 * side, 2.27, 1.25, 0.41, 0.22, 9, 1.1, BLACK
                        )
                        for dx in (-0.38, 0.38):
                            self.rod(
                                (x + dx, 0.74 * side, 1.92),
                                (x + dx, 0.96 * side, 2.55),
                                0.04,
                                TRIM,
                                5,
                            )
                            self.box((x + dx, 0.88 * side, 2.5), (0.096, 0.37, 0.05), 9)

    def airship(self):
        freight = self.name == "hermes"
        lod = self.lod
        n = (32, 24, 16, 10)[lod]
        count = (32, 24, 16, 12)[lod]

        def point(t, j, scale=1):
            # A fuller nose and a long taper at the empennage.
            x = 8 * cos(t)
            r = sin(t) * 2.12 * (1 + 0.177 * cos(t)) * scale
            return (x, cos(tau * j / n) * r, sin(tau * j / n) * r)

        ts = [pi - 0.018 - (pi - 0.036) * i / count for i in range(count + 1)]
        # The envelope closes on a single pole without a front cap or collars.
        nose = round(count * 0.78)
        self.loft([[point(t, j) for j in range(n)] for t in ts[:-1]], 2)
        self.faces.pop()
        self.colors.pop()
        tip = len(self.vertices)
        self.vertices.append((8, 0, 0))
        for j in range(n):
            self.face((tip - n + j, tip - n + (j + 1) % n, tip), 8 if freight else 14)
        self.smooth_faces = range(1 + n * nose, len(self.faces))
        for i in range(count - 1):
            for j in range(n):
                color = 8 if freight else 14
                if i < nose and (j in (0, n // 2) or n * 0.74 <= j < n * 0.81):
                    color = 10 if freight else 0
                if i == count // 4:
                    color = 0 if freight else 9
                if i <= count // 6:
                    color = 10 if freight else 0
                if i == 0:
                    color = 2
                self.colors[1 + i * n + j] = color
        if lod < 3:
            for i in range(3, nose, (3, 4, 7)[lod]):
                for j in range(n):
                    self.rod(
                        point(ts[i], j, 1.005),
                        point(ts[i], j + 1, 1.005),
                        0.044,
                        0 if i % 2 else 9,
                        4,
                    )
        if lod == 0:
            for j in range(0, n, 4):
                for a, b in zip(ts, ts[1 : nose + 1]):
                    self.rod(point(a, j), point(b, j), 0.014, 4 if freight else 14, 3)
        for s in SIDES:
            for vertical in (True, False):

                def fin(x, h, w):
                    return (x, w, s * h) if vertical else (x, s * h, w)

                a, b = fin(-7.15, 0.4, 0), fin(-7.95, 2.67, 0)
                corners = [(-7.15, 0.4), (-4.28, 0.63), (-6.35, 2.59), (-7.95, 2.67)]
                if (s > 0) == vertical:
                    corners.reverse()
                self.loft(
                    [[fin(x, h, w) for x, h in corners] for w in (-0.068, 0.068)],
                    0 if freight else 7,
                )
                if lod < 3:
                    self.rod(a, b, 0.04, TRIM, 5)
                    self.rod(b, fin(-6.35, 2.59, 0), 0.048, TRIM, 5)
                    self.rod(fin(-6.35, 2.59, 0), fin(-4.3, 0.63, 0), 0.036, TRIM, 5)
        # Segmented armoured keel, cargo bays and overhanging pilothouse.
        self.armor(0.27, 0, -2.66, 9.8, 1.8, 1.29, 0, 1.21, 9)
        self.armor(3.86, 0, -3.01, 2.8, 1.88, 0.66, 9, 1.08, 0)
        self.armor(3.86, 0, -2.78, 2.86, 2.04, 0.22, GLASS, 1, BLACK)
        if freight:
            self.battery(4.63, 0, 2.11, 0.52, primary=True)
        else:
            self.battery(-3.29, 0, 2.07, 0.65, pi, primary=True)
            self.battery(3.89, 0, 2.32, 0.65, primary=True)
            self.armor(0.21, 0, -2.93, 4.27, 1.47, 0.38, BLACK)
            for side in SIDES:
                self.box((0, side * 0.37, -2.97), (3.42, 0.66, 0.1), 14)
        for side in SIDES:
            self.armor(0.1, side * 1.88, -0.69, 9.65, 1.01, 0.73, 0, 0.93, 9)
            for x in [-3.25, 3.42] if freight else [-3.69, -1.3, 1.22, 3.84]:
                self.battery(
                    x,
                    side * 2.12,
                    0.19,
                    0.39 if freight else 0.55,
                    side * (0.67 if x > 0 else pi - 0.67),
                    0.34,
                )
            if lod == 3:
                continue
            for x in [-3.22, 2.25] if freight else [-3.38, -0.46, 2.55]:
                y, z = side * 2.15, -1.61
                self.rod((x, y * 0.37, z), (x, y, z), 0.18, 9, 6)
                self.rod((x - 0.97, y, z), (x + 0.92, y, z), 0.42, 0, taper=0.79, cap=9)
                self.rod(
                    (x + 0.9, y, z), (x + 1.21, y, z), 0.34, 9, taper=0.44, cap=BLACK
                )
                for k in range(4):
                    angle = tau * k / 4 + 0.46
                    self.rod(
                        (x - 1.06, y, z),
                        (x - 1.06, y + 0.86 * cos(angle), z + 0.86 * sin(angle)),
                        0.094,
                        BLACK,
                        5,
                        0.57,
                    )
                if lod < 2:
                    for dx in (-0.86, -0.46, 0.46, 0.78):
                        self.rod(
                            (x + dx, y, z),
                            (x + dx + 0.08, y, z),
                            0.45 - 0.047 * (dx + 1),
                            TRIM,
                            8,
                        )
                    for dx in (-0.62, 0.62):
                        self.rod((x + dx, y, z), (x, side * 1.87, -0.48), 0.082, 9, 6)
            if lod < 2:
                for k in range(8):
                    x = -3.71 + k * 0.93
                    self.armor(
                        x,
                        side * 0.997,
                        -2.63,
                        0.88,
                        0.22,
                        0.81,
                        9 if freight else 14,
                        0.86,
                    )
                    self.rod(
                        (x, side * 1.11, -2.59),
                        (x - 0.39, side * 1.72, -0.43),
                        0.063,
                        0,
                        5,
                    )
                    if not lod:
                        self.rod(
                            (x, side * 1.11, -2.59),
                            (x + 0.39, side * 1.72, -0.43),
                            0.05,
                            9,
                            5,
                        )
                for k in range(7):
                    self.box(
                        (3.02 + k * 0.281, side * 1.021, -2.69),
                        (0.045, 0.067, 0.34),
                        TRIM,
                    )
                # Overlapping steel plates along the flanks.
                for i in range(5, nose - 1, 2):
                    for j in (0, 1, 2):
                        a = j if side > 0 else n // 2 - 1 - j
                        corners = [
                            point(ts[t], u, 1.032)
                            for t, u in [(i, a), (i, a + 1), (i + 2, a + 1), (i + 2, a)]
                        ]
                        self.loft(
                            [[(x, y * 0.96, z * 0.96) for x, y, z in corners], corners],
                            BLACK,
                            9 if j == 2 else 0,
                        )
