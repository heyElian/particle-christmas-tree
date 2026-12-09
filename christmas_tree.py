#!/usr/bin/env python3
"""High-impact 3D Particle Christmas Tree with cinematic morphing transitions.

Repository: https://github.com/heyElian
"""

from __future__ import annotations

import argparse
import math
import os
import random
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


def _ensure_venv_python() -> None:
    """Re-exec with local .venv Python if pygame/numpy are missing in current interpreter."""
    if os.environ.get("CHRISTMAS_TREE_BOOTSTRAPPED") == "1":
        return
    try:
        import numpy  # noqa: F401
        import pygame  # noqa: F401
        return
    except ImportError:
        pass

    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base_dir, ".venv", "bin", "python"),
        os.path.join(base_dir, ".venv", "bin", "python3"),
    ]
    current = os.path.realpath(sys.executable)
    for py in candidates:
        if os.path.exists(py) and os.path.realpath(py) != current:
            env = os.environ.copy()
            env["CHRISTMAS_TREE_BOOTSTRAPPED"] = "1"
            os.execve(py, [py, *sys.argv], env)

    print(
        "缺少依赖 pygame-ce 和 numpy。请先安装，或使用项目 .venv 运行：\n"
        f"  {os.path.join(base_dir, '.venv', 'bin', 'python')} {__file__}",
        file=sys.stderr,
    )
    sys.exit(1)


_ensure_venv_python()

import numpy as np  # noqa: E402
import pygame  # noqa: E402


WIDTH = 1120
HEIGHT = 820
FPS = 60
NUM_TREE_PARTICLES = 2600
NUM_SNOW_PARTICLES = 240

# Rich high-saturation palette (prevents over-white saturation)
PALETTE_RGB: List[Tuple[int, int, int]] = [
    (20, 155, 78),    # 0: emerald green
    (42, 205, 112),   # 1: bright mint
    (12, 105, 56),    # 2: deep pine
    (255, 198, 52),   # 3: warm gold
    (255, 240, 175),  # 4: starlight white-gold
    (255, 52, 76),    # 5: ruby red
    (45, 190, 255),   # 6: ice cyan
    (255, 78, 185),   # 7: neon magenta
    (152, 95, 255),   # 8: aurora violet
    (255, 138, 38),   # 9: amber orange
    (130, 78, 42),    # 10: trunk warm brown
    (92, 52, 28),     # 11: trunk dark brown
    (185, 224, 255),  # 12: snow frost blue-white
    (0, 240, 195),    # 13: cyber aqua
    (255, 38, 135),   # 14: cyber pink
    (75, 135, 255),   # 15: sapphire blue
]

DOT_SIZES = [4, 6, 8, 11, 14]
GLOW_SIZES = [8, 12, 16, 22, 28]
SHADE_LEVELS = [0.46, 0.74, 1.0]


class SpriteAtlas:
    """Pre-rendered crisp 3D-shaded dots and tight pinpoint glow sprites."""

    def __init__(self) -> None:
        self.dots: Dict[Tuple[int, int, int], pygame.Surface] = {}
        self.glows: Dict[Tuple[int, int], pygame.Surface] = {}
        self._build()

    def _build(self) -> None:
        # 1. Crisp depth-shaded spheres (alpha composited -> zero white washout)
        for s_idx, size in enumerate(DOT_SIZES):
            dim = size * 2
            coords = np.linspace(-1.0, 1.0, dim, dtype=np.float32)
            gx, gy = np.meshgrid(coords, coords)
            r = np.sqrt(gx * gx + gy * gy)
            # Soft anti-aliased edge
            alpha = np.clip((0.75 - r) * 5.0, 0.0, 1.0)
            # Subtle top-left specular highlight
            spec = np.exp(-((gx + 0.24) ** 2 + (gy + 0.24) ** 2) * 8.0) * 75.0

            for c_idx, (br, bg, bb) in enumerate(PALETTE_RGB):
                for sh_idx, shade in enumerate(SHADE_LEVELS):
                    surf = pygame.Surface((dim, dim), pygame.SRCALPHA)
                    rgb_arr = pygame.surfarray.pixels3d(surf)
                    alpha_arr = pygame.surfarray.pixels_alpha(surf)
                    rgb_arr[:, :, 0] = np.clip((br + spec) * shade, 0, 255).astype(np.uint8)
                    rgb_arr[:, :, 1] = np.clip((bg + spec) * shade, 0, 255).astype(np.uint8)
                    rgb_arr[:, :, 2] = np.clip((bb + spec) * shade, 0, 255).astype(np.uint8)
                    alpha_arr[:, :] = np.clip(alpha * 248.0, 0, 255).astype(np.uint8)
                    del rgb_arr, alpha_arr
                    self.dots[(c_idx, sh_idx, s_idx)] = surf.convert_alpha()

        # 2. Tight pinpoint glow sprites (used selectively for lights, star & sparks)
        for s_idx, size in enumerate(GLOW_SIZES):
            coords = np.linspace(-1.0, 1.0, size, dtype=np.float32)
            gx, gy = np.meshgrid(coords, coords)
            r2 = gx * gx + gy * gy
            intensity = np.exp(-r2 * 14.0) * 0.50 + np.exp(-r2 * 4.2) * 0.14
            intensity[r2 > 1.0] = 0.0
            mask = np.clip(intensity, 0.0, 1.0)

            for c_idx, (br, bg, bb) in enumerate(PALETTE_RGB):
                surf = pygame.Surface((size, size), pygame.SRCALPHA)
                rgb_arr = pygame.surfarray.pixels3d(surf)
                alpha_arr = pygame.surfarray.pixels_alpha(surf)
                rgb_arr[:, :, 0] = np.clip(mask * br, 0, 255).astype(np.uint8)
                rgb_arr[:, :, 1] = np.clip(mask * bg, 0, 255).astype(np.uint8)
                rgb_arr[:, :, 2] = np.clip(mask * bb, 0, 255).astype(np.uint8)
                alpha_arr[:, :] = np.clip(mask * 230.0, 0, 255).astype(np.uint8)
                del rgb_arr, alpha_arr
                self.glows[(c_idx, s_idx)] = surf.convert_alpha()


@dataclass
class SceneSpec:
    """Metadata and formation arrays for one choreography scene."""

    name: str
    subtitle: str
    positions: np.ndarray     # (N, 3) float32
    colors: np.ndarray        # (N,) int32 palette index
    sizes: np.ndarray         # (N,) int32 sprite size index (0..4)
    burst_style: str          # "vortex", "supernova", "spiral_out", "fountain"
    accent_rgb: Tuple[int, int, int]


@dataclass
class FireworkSpark:
    """Single dynamic spark from a firework explosion or shockwave."""

    pos: np.ndarray
    vel: np.ndarray
    color_idx: int
    size_idx: int
    life: float
    max_life: float


@dataclass
class ShockwaveRing:
    """Expanding 3D luminous ring emitted during transitions and impacts."""

    y: float
    radius: float
    max_radius: float
    speed: float
    color: Tuple[int, int, int]
    life: float


def build_nebula_positions(n: int, rng: np.random.Generator) -> np.ndarray:
    """Generate an expansive 3D cosmic starfield & nebula sphere."""
    u = rng.uniform(0.0, 1.0, n)
    costheta = rng.uniform(-1.0, 1.0, n)
    theta = np.arccos(costheta)
    phi = rng.uniform(0.0, math.tau, n)
    r = 140.0 + (u ** 0.45) * 420.0
    x = r * np.sin(theta) * np.cos(phi)
    y = r * np.cos(theta) * 0.72
    z = r * np.sin(theta) * np.sin(phi)
    return np.stack([x, y, z], axis=1).astype(np.float32)


def build_classic_tree(n: int, rng: np.random.Generator) -> SceneSpec:
    """Build the iconic multi-layered emerald & gold Christmas tree."""
    pos = np.zeros((n, 3), dtype=np.float32)
    colors = np.zeros(n, dtype=np.int32)
    sizes = np.zeros(n, dtype=np.int32)

    tree_h = 460.0
    base_y = 215.0
    max_r = 205.0

    # Counts must sum to n (2600)
    n_leaf = 1420
    n_ribbon = 380
    n_orn = 260
    n_trunk = 150
    n_star = 170
    n_base = n - (n_leaf + n_ribbon + n_orn + n_trunk + n_star)  # 220

    idx = 0

    # 1. Layered pine foliage
    h_r = rng.random(n_leaf) ** 0.78
    y = base_y - h_r * tree_h
    tier_wave = 1.0 + 0.14 * np.sin(h_r * math.pi * 11.0)
    r = (1.0 - h_r) * max_r * tier_wave * (0.35 + 0.65 * np.sqrt(rng.random(n_leaf)))
    ang = rng.uniform(0.0, math.tau, n_leaf)
    pos[idx : idx + n_leaf, 0] = r * np.cos(ang)
    pos[idx : idx + n_leaf, 1] = y
    pos[idx : idx + n_leaf, 2] = r * np.sin(ang)
    colors[idx : idx + n_leaf] = rng.choice([0, 1, 2], size=n_leaf, p=[0.45, 0.35, 0.20])
    sizes[idx : idx + n_leaf] = rng.choice([0, 1, 2], size=n_leaf, p=[0.35, 0.50, 0.15])
    idx += n_leaf

    # 2. Twin glowing energy ribbons spiraling around tree
    half_r = n_ribbon // 2
    for strand in range(2):
        t = np.linspace(0.02, 0.98, half_r)
        sy = base_y - t * (tree_h - 12.0)
        sr = (1.0 - t) * (max_r + 12.0)
        sang = t * math.tau * 5.5 + strand * math.pi
        jitter = rng.normal(0.0, 3.2, (half_r, 3))
        pos[idx : idx + half_r, 0] = sr * np.cos(sang) + jitter[:, 0]
        pos[idx : idx + half_r, 1] = sy + jitter[:, 1]
        pos[idx : idx + half_r, 2] = sr * np.sin(sang) + jitter[:, 2]
        colors[idx : idx + half_r] = 3 if strand == 0 else 4
        sizes[idx : idx + half_r] = rng.choice([1, 2, 3], size=half_r, p=[0.35, 0.45, 0.20])
        idx += half_r

    # 3. Vibrant ornaments near outer shell
    h_o = rng.uniform(0.04, 0.94, n_orn)
    oy = base_y - h_o * tree_h
    orad = (1.0 - h_o) * (max_r + 6.0) * rng.uniform(0.88, 1.04, n_orn)
    oang = rng.uniform(0.0, math.tau, n_orn)
    pos[idx : idx + n_orn, 0] = orad * np.cos(oang)
    pos[idx : idx + n_orn, 1] = oy
    pos[idx : idx + n_orn, 2] = orad * np.sin(oang)
    colors[idx : idx + n_orn] = rng.choice([5, 3, 6, 7, 4, 15], size=n_orn)
    sizes[idx : idx + n_orn] = rng.choice([2, 3, 4], size=n_orn, p=[0.40, 0.45, 0.15])
    idx += n_orn

    # 4. Trunk
    ty = rng.uniform(base_y + 2.0, base_y + 78.0, n_trunk)
    tr = rng.uniform(3.0, 26.0, n_trunk)
    tang = rng.uniform(0.0, math.tau, n_trunk)
    pos[idx : idx + n_trunk, 0] = tr * np.cos(tang)
    pos[idx : idx + n_trunk, 1] = ty
    pos[idx : idx + n_trunk, 2] = tr * np.sin(tang)
    colors[idx : idx + n_trunk] = rng.choice([10, 11], size=n_trunk)
    sizes[idx : idx + n_trunk] = rng.choice([1, 2], size=n_trunk)
    idx += n_trunk

    # 5. Blazing 3D 5-point Star Crown
    top_y = base_y - tree_h - 24.0
    star_pts = []
    for k in range(10):
        rad = 36.0 if k % 2 == 0 else 15.0
        a = -math.pi / 2 + k * math.pi / 5.0
        star_pts.append((rad * math.cos(a), top_y + rad * math.sin(a)))
    for s_i in range(n_star):
        if s_i < 130:
            edge = s_i % 10
            p0 = star_pts[edge]
            p1 = star_pts[(edge + 1) % 10]
            frac = rng.random()
            pos[idx + s_i, 0] = p0[0] + (p1[0] - p0[0]) * frac
            pos[idx + s_i, 1] = p0[1] + (p1[1] - p0[1]) * frac
            pos[idx + s_i, 2] = rng.uniform(-6.0, 6.0)
            colors[idx + s_i] = 4 if s_i % 3 == 0 else 3
            sizes[idx + s_i] = 3 if s_i % 4 == 0 else 2
        else:
            rad = rng.uniform(0.0, 34.0)
            a = rng.uniform(0.0, math.tau)
            b = rng.uniform(-0.8, 0.8)
            pos[idx + s_i, 0] = rad * math.cos(a) * math.cos(b)
            pos[idx + s_i, 1] = top_y + rad * math.sin(b)
            pos[idx + s_i, 2] = rad * math.sin(a) * math.cos(b)
            colors[idx + s_i] = 4
            sizes[idx + s_i] = rng.choice([1, 2, 4], p=[0.4, 0.4, 0.2])
    idx += n_star

    # 6. Ground luminous frost & gold reflection rings
    ring_r = rng.choice([95.0, 145.0, 200.0, 255.0], size=n_base) + rng.normal(0.0, 8.0, n_base)
    ring_ang = rng.uniform(0.0, math.tau, n_base)
    pos[idx:, 0] = ring_r * np.cos(ring_ang)
    pos[idx:, 1] = base_y + 82.0 + rng.normal(0.0, 2.5, n_base)
    pos[idx:, 2] = ring_r * np.sin(ring_ang)
    colors[idx:] = rng.choice([6, 3, 12], size=n_base, p=[0.45, 0.30, 0.25])
    sizes[idx:] = rng.choice([0, 1, 2], size=n_base)

    return SceneSpec(
        name="翡翠金星圣诞树",
        subtitle="EMERALD & GOLD CONVERGENCE",
        positions=pos,
        colors=colors,
        sizes=sizes,
        burst_style="vortex",
        accent_rgb=(255, 215, 90),
    )


def build_cyber_tree(n: int, rng: np.random.Generator) -> SceneSpec:
    """Build a futuristic neon-aurora cyber hologram Christmas tree."""
    pos = np.zeros((n, 3), dtype=np.float32)
    colors = np.zeros(n, dtype=np.int32)
    sizes = np.zeros(n, dtype=np.int32)

    tree_h = 475.0
    base_y = 225.0
    max_r = 215.0

    n_ribs = 1280
    n_rings = 720
    n_core = 280
    n_crown = 180
    n_floor = n - (n_ribs + n_rings + n_core + n_crown)  # 140

    idx = 0
    # 1. 8 spiraling neon hologram ribs
    num_strands = 8
    per_strand = n_ribs // num_strands
    for s in range(num_strands):
        t = np.linspace(0.0, 1.0, per_strand)
        y = base_y - t * tree_h
        r = (1.0 - t) * max_r
        ang = t * math.tau * 2.8 + s * (math.tau / num_strands)
        pos[idx : idx + per_strand, 0] = r * np.cos(ang)
        pos[idx : idx + per_strand, 1] = y
        pos[idx : idx + per_strand, 2] = r * np.sin(ang)
        colors[idx : idx + per_strand] = 13 if s % 2 == 0 else 14
        sizes[idx : idx + per_strand] = rng.choice([1, 2, 3], size=per_strand, p=[0.4, 0.45, 0.15])
        idx += per_strand

    # 2. 12 horizontal pulsing latitude hologram rings
    num_lat = 12
    per_lat = n_rings // num_lat
    for k in range(num_lat):
        t = (k + 0.5) / num_lat
        y = base_y - t * tree_h
        r = (1.0 - t) * max_r * 1.02
        ang = np.linspace(0.0, math.tau, per_lat, endpoint=False)
        pos[idx : idx + per_lat, 0] = r * np.cos(ang)
        pos[idx : idx + per_lat, 1] = y
        pos[idx : idx + per_lat, 2] = r * np.sin(ang)
        colors[idx : idx + per_lat] = [13, 6, 8, 14][k % 4]
        sizes[idx : idx + per_lat] = 1
        idx += per_lat

    # 3. Inner plasma energy column
    cy = rng.uniform(base_y - tree_h + 20.0, base_y + 40.0, n_core)
    cr = rng.uniform(0.0, 32.0, n_core)
    cang = rng.uniform(0.0, math.tau, n_core)
    pos[idx : idx + n_core, 0] = cr * np.cos(cang)
    pos[idx : idx + n_core, 1] = cy
    pos[idx : idx + n_core, 2] = cr * np.sin(cang)
    colors[idx : idx + n_core] = rng.choice([4, 6, 8], size=n_core)
    sizes[idx : idx + n_core] = rng.choice([1, 2, 3], size=n_core)
    idx += n_core

    # 4. Twin intersecting halo star crown
    top_y = base_y - tree_h - 24.0
    for i in range(n_crown):
        a = (i / n_crown) * math.tau * 2.0
        if i < n_crown // 2:
            rad = 38.0
            pos[idx + i, 0] = rad * math.cos(a)
            pos[idx + i, 1] = top_y + rad * math.sin(a) * 0.65
            pos[idx + i, 2] = rad * math.sin(a) * 0.75
            colors[idx + i] = 13
        else:
            rad = 38.0
            pos[idx + i, 0] = rad * math.cos(a) * 0.75
            pos[idx + i, 1] = top_y + rad * math.sin(a) * 0.65
            pos[idx + i, 2] = -rad * math.cos(a) * 0.65
            colors[idx + i] = 14
        sizes[idx + i] = 2 if i % 3 else 3
    idx += n_crown

    # 5. Cyber grid base ring
    fr = rng.uniform(80.0, 270.0, n_floor)
    fang = rng.uniform(0.0, math.tau, n_floor)
    pos[idx:, 0] = fr * np.cos(fang)
    pos[idx:, 1] = base_y + 70.0
    pos[idx:, 2] = fr * np.sin(fang)
    colors[idx:] = rng.choice([13, 8, 14], size=n_floor)
    sizes[idx:] = 1

    return SceneSpec(
        name="赛博极光全息树",
        subtitle="SUPERNOVA SHATTER -> CYBER HOLOGRAM",
        positions=pos,
        colors=colors,
        sizes=sizes,
        burst_style="supernova",
        accent_rgb=(0, 255, 210),
    )


def build_galaxy_vortex(n: int, rng: np.random.Generator) -> SceneSpec:
    """Build a dramatic 3D tilted Milky Way spiral galaxy & central star core."""
    pos = np.zeros((n, 3), dtype=np.float32)
    colors = np.zeros(n, dtype=np.int32)
    sizes = np.zeros(n, dtype=np.int32)

    n_core = 500
    n_arms = n - n_core

    # Blazing golden galactic core
    u = rng.random(n_core)
    r = (u ** 0.6) * 65.0
    theta = np.arccos(rng.uniform(-1.0, 1.0, n_core))
    phi = rng.uniform(0.0, math.tau, n_core)
    pos[:n_core, 0] = r * np.sin(theta) * np.cos(phi)
    pos[:n_core, 1] = r * np.cos(theta) * 0.55
    pos[:n_core, 2] = r * np.sin(theta) * np.sin(phi)
    colors[:n_core] = rng.choice([3, 4, 9], size=n_core)
    sizes[:n_core] = rng.choice([2, 3, 4], size=n_core, p=[0.4, 0.4, 0.2])

    # 4 logarithmic spiral arms tilted in 3D space
    arm_idx = rng.integers(0, 4, size=n_arms)
    dist = 40.0 + (rng.random(n_arms) ** 0.72) * 310.0
    twist = dist * 0.0175
    ang = arm_idx * (math.tau / 4.0) + twist + rng.normal(0.0, 0.24, n_arms)

    gx = dist * np.cos(ang)
    gz = dist * np.sin(ang)
    gy = rng.normal(0.0, 14.0, n_arms) * (1.0 - dist / 460.0) + np.sin(dist * 0.03) * 18.0

    # Tilt galaxy plane by ~28 degrees
    tilt = 0.48
    ct, st = math.cos(tilt), math.sin(tilt)
    pos[n_core:, 0] = gx
    pos[n_core:, 1] = gy * ct - gz * st
    pos[n_core:, 2] = gy * st + gz * ct

    # Color gradient by radial distance
    norm_d = np.clip((dist - 40.0) / 310.0, 0.0, 1.0)
    arm_colors = np.where(norm_d < 0.28, 3, np.where(norm_d < 0.62, 6, np.where(norm_d < 0.82, 8, 7)))
    colors[n_core:] = arm_colors
    sizes[n_core:] = rng.choice([0, 1, 2, 3], size=n_arms, p=[0.25, 0.45, 0.22, 0.08])

    return SceneSpec(
        name="螺旋星系解构",
        subtitle="GALACTIC SPIRAL DECONSTRUCTION",
        positions=pos,
        colors=colors,
        sizes=sizes,
        burst_style="spiral_out",
        accent_rgb=(165, 115, 255),
    )


def build_finale_tree(n: int, rng: np.random.Generator) -> SceneSpec:
    """Build a grand crimson, gold & emerald finale tree with sweeping celebration arcs."""
    base = build_classic_tree(n, rng)
    pos = base.positions.copy()
    colors = base.colors.copy()
    sizes = base.sizes.copy()

    # Transform outer base & add sweeping fountain arcs by repurposing 360 leaf/base particles
    arc_count = 360
    start_idx = 0
    for a_i in range(arc_count):
        strand = a_i % 6
        t = (a_i // 6) / (arc_count // 6)
        ang = strand * (math.tau / 6.0) + t * 1.9
        rad = 35.0 + math.sin(t * math.pi) * 245.0
        y = 260.0 - math.sin(t * math.pi * 0.92) * 390.0
        pos[start_idx + a_i, 0] = rad * math.cos(ang)
        pos[start_idx + a_i, 1] = y
        pos[start_idx + a_i, 2] = rad * math.sin(ang)
        colors[start_idx + a_i] = 3 if strand % 2 == 0 else 5
        sizes[start_idx + a_i] = 2 if a_i % 3 else 3

    return SceneSpec(
        name="盛典烟花金树",
        subtitle="GRAND FINALE BLOSSOM TREE",
        positions=pos,
        colors=colors,
        sizes=sizes,
        burst_style="fountain",
        accent_rgb=(255, 85, 105),
    )


def load_ui_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Pick a clean macOS font supporting Chinese & Latin characters."""
    for name in ("PingFang SC", "Hiragino Sans GB", "STHeiti", "Arial Unicode MS", "Helvetica"):
        matched = pygame.font.match_font(name, bold=bold)
        if matched:
            return pygame.font.Font(matched, size)
    return pygame.font.SysFont(None, size, bold=bold)


class CinematicTreeShow:
    """Main 60FPS interactive particle show controller."""

    def __init__(self, sign_texts: Optional[List[str]] = None) -> None:
        pygame.display.init()
        pygame.font.init()

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.DOUBLEBUF)
        pygame.display.set_caption("3D 粒子圣诞树 · 电影级转场特效")

        # Offscreen trail/glow surface and dark translucent fade masks
        self.trail_surf = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.trail_surf.fill((4, 7, 18))
        self.fade_veil_rest = pygame.Surface((WIDTH, HEIGHT)).convert_alpha()
        self.fade_veil_rest.fill((4, 7, 18, 165))
        self.fade_veil_burst = pygame.Surface((WIDTH, HEIGHT)).convert_alpha()
        self.fade_veil_burst.fill((4, 7, 18, 86))

        self.atlas = SpriteAtlas()
        self.rng = np.random.default_rng(20261225)

        self.scenes: List[SceneSpec] = [
            build_classic_tree(NUM_TREE_PARTICLES, self.rng),
            build_cyber_tree(NUM_TREE_PARTICLES, self.rng),
            build_galaxy_vortex(NUM_TREE_PARTICLES, self.rng),
            build_finale_tree(NUM_TREE_PARTICLES, self.rng),
        ]

        # Start particles in expansive nebula so opening performs a dramatic collapse assembly!
        self.pos = build_nebula_positions(NUM_TREE_PARTICLES, self.rng)
        self.vel = np.zeros((NUM_TREE_PARTICLES, 3), dtype=np.float32)
        self.phase = self.rng.uniform(0.0, math.tau, NUM_TREE_PARTICLES).astype(np.float32)
        self.twinkle_freq = self.rng.uniform(2.0, 6.2, NUM_TREE_PARTICLES).astype(np.float32)

        # Ambient background snow + stars
        self.snow_pos = np.column_stack([
            self.rng.uniform(-620.0, 620.0, NUM_SNOW_PARTICLES),
            self.rng.uniform(-460.0, 460.0, NUM_SNOW_PARTICLES),
            self.rng.uniform(-420.0, 420.0, NUM_SNOW_PARTICLES),
        ]).astype(np.float32)
        self.snow_speed = self.rng.uniform(35.0, 105.0, NUM_SNOW_PARTICLES).astype(np.float32)
        self.snow_phase = self.rng.uniform(0.0, math.tau, NUM_SNOW_PARTICLES).astype(np.float32)
        self.snow_size = self.rng.choice([0, 1], size=NUM_SNOW_PARTICLES, p=[0.6, 0.4])

        # Dynamic fireworks & shockwaves
        self.sparks: List[FireworkSpark] = []
        self.shockwaves: List[ShockwaveRing] = []

        # Scene & transition state
        self.scene_idx = 0
        self.scene_timer = 0.0
        self.scene_hold_sec = 8.5
        self.transition_duration = 2.6
        self.transition_elapsed = 0.0
        self.in_transition = True
        self.auto_cycle = True

        # Camera & visual FX state
        self.time_sec = 0.0
        self.yaw = 0.0
        self.pitch = 0.14
        self.zoom = 1.0
        self.target_zoom = 1.0
        self.shake_power = 0.0
        self.flash_alpha = 0.0
        self.pulse_wave_y = 260.0
        self.next_firework_in = 1.4
        self.drag_last: Optional[Tuple[int, int]] = None
        self.drag_moved = False

        # Fonts
        self.font_title = load_ui_font(34, bold=True)
        self.font_scene = load_ui_font(18, bold=True)
        self.font_sub = load_ui_font(13, bold=False)
        self.font_hint = load_ui_font(13, bold=False)
        self.font_sign = load_ui_font(22, bold=True)

        # Floating blessing placard state
        self.show_sign = True
        self.sign_texts = sign_texts or ["圣诞快乐", "天天开心", "平安顺遂"]
        self.sign_idx = 0
        self.sign_timer = 0.0
        self.sign_hold_sec = 4.2
        self.sign_pop_anim = 1.0
        self.sign_p_pos = np.zeros((0, 2), dtype=np.float32)
        self.sign_p_vel = np.zeros((0, 2), dtype=np.float32)
        self.sign_p_tgt = np.zeros((0, 2), dtype=np.float32)
        self._trigger_sign_particle_transition(self.sign_texts[0], explode_old=False)

        # Trigger opening vortex convergence into Scene 0
        self._trigger_transition(target_idx=0, initial_open=True)

    def _trigger_transition(self, target_idx: int, initial_open: bool = False) -> None:
        """Launch a high-impact transition burst toward the target scene."""
        self.scene_idx = target_idx % len(self.scenes)
        scene = self.scenes[self.scene_idx]
        self.in_transition = True
        self.transition_elapsed = 0.0
        self.scene_timer = 0.0

        # Apply burst impulse depending on scene style
        norms = np.linalg.norm(self.pos, axis=1, keepdims=True) + 1e-4
        radial = self.pos / norms
        tangent = np.stack([-radial[:, 2], np.zeros(NUM_TREE_PARTICLES, dtype=np.float32), radial[:, 0]], axis=1)

        if initial_open:
            self.vel += tangent * 420.0 - radial * 180.0
            self.flash_alpha = 90.0
            self.shake_power = 6.0
        elif scene.burst_style == "supernova":
            self.vel += radial * self.rng.uniform(340.0, 760.0, (NUM_TREE_PARTICLES, 1)).astype(np.float32)
            self.vel += tangent * 220.0
            self.flash_alpha = 175.0
            self.shake_power = 15.0
            self._spawn_firework(0.0, -40.0, 0.0, count=140, color_choices=[13, 14, 4, 6])
        elif scene.burst_style == "spiral_out":
            self.vel += tangent * 560.0 + radial * 240.0
            self.vel[:, 1] += self.rng.uniform(-160.0, 160.0, NUM_TREE_PARTICLES)
            self.flash_alpha = 120.0
            self.shake_power = 10.0
        elif scene.burst_style == "fountain":
            self.vel[:, 1] -= self.rng.uniform(280.0, 620.0, NUM_TREE_PARTICLES)
            self.vel += radial * 220.0
            self.flash_alpha = 140.0
            self.shake_power = 12.0
            self._spawn_firework(-140.0, -180.0, 40.0, count=110, color_choices=[3, 5, 4])
            self._spawn_firework(140.0, -160.0, -40.0, count=110, color_choices=[1, 3, 6])
        else:
            self.vel += tangent * 460.0 + radial * 190.0
            self.flash_alpha = 110.0
            self.shake_power = 8.0

        self.shockwaves.append(
            ShockwaveRing(
                y=20.0,
                radius=25.0,
                max_radius=460.0,
                speed=520.0,
                color=scene.accent_rgb,
                life=1.0,
            )
        )

    def _spawn_firework(
        self,
        x: float,
        y: float,
        z: float,
        count: int = 95,
        color_choices: Optional[List[int]] = None,
    ) -> None:
        """Create a 3D spherical burst of glowing firework sparks."""
        if color_choices is None:
            color_choices = [3, 4, 5, 6, 7, 13]
        for _ in range(count):
            theta = random.uniform(0.0, math.pi)
            phi = random.uniform(0.0, math.tau)
            speed = random.uniform(110.0, 340.0)
            vx = speed * math.sin(theta) * math.cos(phi)
            vy = speed * math.cos(theta) - 35.0
            vz = speed * math.sin(theta) * math.sin(phi)
            max_life = random.uniform(0.85, 1.65)
            self.sparks.append(
                FireworkSpark(
                    pos=np.array([x, y, z], dtype=np.float32),
                    vel=np.array([vx, vy, vz], dtype=np.float32),
                    color_idx=random.choice(color_choices),
                    size_idx=random.choice([1, 2, 3]),
                    life=max_life,
                    max_life=max_life,
                )
            )

    def _project_batch(
        self,
        pts: np.ndarray,
        cos_y: float,
        sin_y: float,
        cos_p: float,
        sin_p: float,
        shake_x: float,
        shake_y: float,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Vectorized 3D camera rotation + perspective projection."""
        x = pts[:, 0]
        y = pts[:, 1]
        z = pts[:, 2]

        rx = x * cos_y - z * sin_y
        rz = x * sin_y + z * cos_y

        ry = y * cos_p - rz * sin_p
        rz2 = y * sin_p + rz * cos_p

        camera_dist = 720.0
        depth = camera_dist + rz2
        scale = (camera_dist / np.maximum(depth, 40.0)) * self.zoom

        sx = WIDTH * 0.5 + rx * scale + shake_x
        sy = HEIGHT * 0.50 + ry * scale + shake_y
        valid = (depth > 80.0) & (sx > -40.0) & (sx < WIDTH + 40.0) & (sy > -40.0) & (sy < HEIGHT + 40.0)
        return sx, sy, rz2, valid

    def _handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    return False
                elif event.key == pygame.K_SPACE:
                    self.auto_cycle = not self.auto_cycle
                elif event.key in (pygame.K_n, pygame.K_RIGHT):
                    self._trigger_transition(self.scene_idx + 1)
                elif event.key == pygame.K_LEFT:
                    self._trigger_transition(self.scene_idx - 1)
                elif event.key == pygame.K_f:
                    self._spawn_firework(
                        random.uniform(-220.0, 220.0),
                        random.uniform(-240.0, -40.0),
                        random.uniform(-120.0, 120.0),
                        count=120,
                    )
                    self.shake_power = max(self.shake_power, 6.0)
                elif event.key == pygame.K_r:
                    self.yaw = 0.0
                    self.pitch = 0.14
                    self.target_zoom = 1.0
                elif event.key == pygame.K_t:
                    self.sign_idx = (self.sign_idx + 1) % len(self.sign_texts)
                    self.sign_timer = 0.0
                    self._trigger_sign_particle_transition(self.sign_texts[self.sign_idx], explode_old=True)
                elif event.key == pygame.K_b:
                    self.show_sign = not self.show_sign
                elif event.key == pygame.K_UP:
                    self.target_zoom = min(1.85, self.target_zoom * 1.1)
                elif event.key == pygame.K_DOWN:
                    self.target_zoom = max(0.55, self.target_zoom * 0.9)
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                    self._trigger_transition(event.key - pygame.K_1)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.drag_last = event.pos
                self.drag_moved = False
            elif event.type == pygame.MOUSEMOTION and self.drag_last is not None:
                dx = event.pos[0] - self.drag_last[0]
                dy = event.pos[1] - self.drag_last[1]
                if abs(dx) + abs(dy) > 2:
                    self.drag_moved = True
                self.drag_last = event.pos
                self.yaw += dx * 0.0075
                self.pitch = max(-0.65, min(0.70, self.pitch + dy * 0.0055))
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if not self.drag_moved:
                    # Click to detonate 3D firework near click coordinates!
                    wx = (event.pos[0] - WIDTH * 0.5) / max(self.zoom, 0.5)
                    wy = (event.pos[1] - HEIGHT * 0.50) / max(self.zoom, 0.5)
                    self._spawn_firework(wx, wy, random.uniform(-60.0, 60.0), count=115)
                    self.shockwaves.append(
                        ShockwaveRing(
                            y=wy,
                            radius=18.0,
                            max_radius=260.0,
                            speed=420.0,
                            color=self.scenes[self.scene_idx].accent_rgb,
                            life=0.85,
                        )
                    )
                    self.shake_power = max(self.shake_power, 5.5)
                self.drag_last = None
            elif event.type == pygame.MOUSEWHEEL:
                factor = 1.08 if event.y > 0 else 0.92
                self.target_zoom = max(0.55, min(1.85, self.target_zoom * factor))
        return True

    def _update(self, dt: float) -> None:
        self.time_sec += dt
        self.zoom += (self.target_zoom - self.zoom) * min(1.0, dt * 8.0)

        if self.drag_last is None:
            rot_speed = 0.72 if self.in_transition else 0.48
            self.yaw += dt * rot_speed

        # Decay camera shake & flash
        self.shake_power = max(0.0, self.shake_power - dt * 26.0)
        self.flash_alpha = max(0.0, self.flash_alpha - dt * 280.0)

        # Scene timer & automatic choreography transition
        if self.in_transition:
            self.transition_elapsed += dt
            if self.transition_elapsed >= self.transition_duration:
                self.in_transition = False
        elif self.auto_cycle:
            self.scene_timer += dt
            if self.scene_timer >= self.scene_hold_sec:
                self._trigger_transition(self.scene_idx + 1)

        if self.sign_pop_anim < 1.0:
            self.sign_pop_anim = min(1.0, self.sign_pop_anim + dt * 0.92)
        if self.show_sign and len(self.sign_texts) > 1:
            self.sign_timer += dt
            if self.sign_timer >= self.sign_hold_sec:
                self.sign_timer = 0.0
                self.sign_idx = (self.sign_idx + 1) % len(self.sign_texts)
                self._trigger_sign_particle_transition(self.sign_texts[self.sign_idx], explode_old=True)
        if len(self.sign_p_pos) > 0 and self.sign_pop_anim < 1.0:
            p = self.sign_pop_anim
            stiff = 4.0 + (p ** 1.8) * 32.0
            damp = math.exp(-5.2 * dt)
            swirl = (1.0 - p) * 2.8
            diff_s = self.sign_p_tgt - self.sign_p_pos
            self.sign_p_vel[:, 0] = (self.sign_p_vel[:, 0] + (diff_s[:, 0] * stiff - self.sign_p_pos[:, 1] * swirl) * dt) * damp
            self.sign_p_vel[:, 1] = (self.sign_p_vel[:, 1] + (diff_s[:, 1] * stiff + self.sign_p_pos[:, 0] * swirl) * dt) * damp
            self.sign_p_pos += self.sign_p_vel * dt

        scene = self.scenes[self.scene_idx]
        target = scene.positions

        # Spring-damper attraction toward current scene formation
        if self.in_transition:
            prog = min(1.0, self.transition_elapsed / self.transition_duration)
            # Ramp spring stiffness up smoothly after initial burst phase
            stiffness = 2.5 + (prog ** 1.7) * 16.0
            damping = math.exp(-3.4 * dt)
            # Subtle curl swirl while converging
            swirl_strength = (1.0 - prog) * 2.4
            diff = target - self.pos
            self.vel[:, 0] += (-self.pos[:, 2] * swirl_strength) * dt
            self.vel[:, 2] += (self.pos[:, 0] * swirl_strength) * dt
            self.vel += diff * stiffness * dt
            self.vel *= damping
            self.pos += self.vel * dt
        else:
            # Tight spring lock + subtle organic breathing motion
            diff = target - self.pos
            self.vel = (self.vel + diff * 22.0 * dt) * math.exp(-8.5 * dt)
            self.pos += self.vel * dt

        # Vertical scanning energy wave sweeps up the tree and triggers star pulse
        self.pulse_wave_y -= dt * 210.0
        if self.pulse_wave_y < -290.0:
            self.pulse_wave_y = 290.0
            if not self.in_transition:
                self.shockwaves.append(
                    ShockwaveRing(
                        y=-255.0,
                        radius=12.0,
                        max_radius=240.0,
                        speed=320.0,
                        color=scene.accent_rgb,
                        life=0.8,
                    )
                )

        # Periodic celebratory fireworks in the night sky
        self.next_firework_in -= dt
        if self.next_firework_in <= 0.0:
            self.next_firework_in = random.uniform(1.6, 3.2)
            self._spawn_firework(
                random.choice([-1.0, 1.0]) * random.uniform(160.0, 340.0),
                random.uniform(-250.0, -70.0),
                random.uniform(-140.0, 140.0),
                count=85,
            )

        # Update falling snowflakes
        self.snow_pos[:, 1] += self.snow_speed * dt
        self.snow_pos[:, 0] += np.sin(self.time_sec * 1.4 + self.snow_phase) * 18.0 * dt
        wrapped = self.snow_pos[:, 1] > 460.0
        if np.any(wrapped):
            cnt = int(np.sum(wrapped))
            self.snow_pos[wrapped, 1] = -460.0
            self.snow_pos[wrapped, 0] = self.rng.uniform(-620.0, 620.0, cnt)
            self.snow_pos[wrapped, 2] = self.rng.uniform(-420.0, 420.0, cnt)

        # Update firework sparks
        alive_sparks: List[FireworkSpark] = []
        for sp in self.sparks:
            sp.life -= dt
            if sp.life <= 0.0:
                continue
            sp.vel[1] += 155.0 * dt  # gravity
            sp.vel *= math.exp(-1.5 * dt)
            sp.pos += sp.vel * dt
            alive_sparks.append(sp)
        self.sparks = alive_sparks

        # Update shockwave rings
        alive_rings: List[ShockwaveRing] = []
        for ring in self.shockwaves:
            ring.radius += ring.speed * dt
            ring.life = max(0.0, 1.0 - ring.radius / ring.max_radius)
            if ring.life > 0.02:
                alive_rings.append(ring)
        self.shockwaves = alive_rings

    def _render(self) -> None:
        scene = self.scenes[self.scene_idx]

        # Trail surface only keeps firework sparks & transition streaks (crisp when resting)
        self.trail_surf.blit(self.fade_veil_burst if self.in_transition else self.fade_veil_rest, (0, 0))

        shake_x = random.uniform(-self.shake_power, self.shake_power) if self.shake_power > 0.2 else 0.0
        shake_y = random.uniform(-self.shake_power, self.shake_power) if self.shake_power > 0.2 else 0.0

        cos_y = math.cos(self.yaw)
        sin_y = math.sin(self.yaw)
        cos_p = math.cos(self.pitch)
        sin_p = math.sin(self.pitch)

        dots = self.atlas.dots
        glows = self.atlas.glows
        trail_ops: List[Tuple[pygame.Surface, Tuple[int, int], None, int]] = []

        # 1. Firework sparks onto trail layer
        if self.sparks:
            spark_pts = np.array([sp.pos for sp in self.sparks], dtype=np.float32)
            sp_sx, sp_sy, _, sp_valid = self._project_batch(
                spark_pts, cos_y, sin_y, cos_p, sin_p, shake_x, shake_y
            )
            for idx_s in np.flatnonzero(sp_valid):
                fk = self.sparks[int(idx_s)]
                s_idx = fk.size_idx if fk.life > fk.max_life * 0.35 else max(0, fk.size_idx - 1)
                sp = glows[(fk.color_idx, s_idx)]
                half = GLOW_SIZES[s_idx] // 2
                trail_ops.append(
                    (sp, (int(sp_sx[idx_s]) - half, int(sp_sy[idx_s]) - half), None, pygame.BLEND_RGB_ADD)
                )

        # 2. Project & depth-sort main particles (back-to-front for crisp 3D occlusion)
        sx, sy, rz, valid = self._project_batch(self.pos, cos_y, sin_y, cos_p, sin_p, shake_x, shake_y)
        valid_indices = np.flatnonzero(valid)
        order = valid_indices[np.argsort(-rz[valid_indices])]

        if self.in_transition:
            scene_colors = scene.colors
            scene_sizes = scene.sizes
            for i in order[::2]:
                c_idx = int(scene_colors[i])
                s_idx = min(2, int(scene_sizes[i]))
                sp = glows[(c_idx, s_idx)]
                half = GLOW_SIZES[s_idx] // 2
                trail_ops.append((sp, (int(sx[i]) - half, int(sy[i]) - half), None, pygame.BLEND_RGB_ADD))

        if trail_ops:
            self.trail_surf.blits(trail_ops, doreturn=False)

        self.screen.blit(self.trail_surf, (0, 0))

        # 3. Crisp snowflakes + depth-shaded tree dots + selective pinpoint glints
        dot_ops: List[Tuple[pygame.Surface, Tuple[int, int]]] = []
        glint_ops: List[Tuple[pygame.Surface, Tuple[int, int], None, int]] = []

        snow_sx, snow_sy, snow_rz, snow_valid = self._project_batch(
            self.snow_pos, math.cos(self.yaw * 0.2), math.sin(self.yaw * 0.2), cos_p, sin_p, shake_x * 0.3, shake_y * 0.3
        )
        for i in np.flatnonzero(snow_valid):
            s_idx = int(self.snow_size[i])
            sh = 0 if snow_rz[i] > 90 else (2 if snow_rz[i] < -70 else 1)
            sp = dots[(12, sh, s_idx)]
            half = DOT_SIZES[s_idx]
            dot_ops.append((sp, (int(snow_sx[i]) - half, int(snow_sy[i]) - half)))

        twinkle = 0.5 + 0.5 * np.sin(self.time_sec * self.twinkle_freq + self.phase)
        wave_boost = np.abs(self.pos[:, 1] - self.pulse_wave_y) < 22.0
        scene_colors = scene.colors
        scene_sizes = scene.sizes

        for i in order:
            z_val = float(rz[i])
            sh = 0 if z_val > 75.0 else (2 if z_val < -65.0 else 1)
            c_idx = int(scene_colors[i])
            s_idx = int(scene_sizes[i])
            if z_val > 130.0 and s_idx > 0:
                s_idx -= 1
            on_wave = bool(wave_boost[i])
            if on_wave:
                if c_idx <= 2:
                    c_idx = 1
                if s_idx < 4:
                    s_idx += 1

            sp = dots[(c_idx, sh, s_idx)]
            half = DOT_SIZES[s_idx]
            px_i = int(sx[i])
            py_i = int(sy[i])
            dot_ops.append((sp, (px_i - half, py_i - half)))

            # Selective pinpoint sparkle only on bright lights/stars/wave (no white washout)
            if (c_idx in (3, 4, 13, 14) or on_wave) and twinkle[i] > 0.55:
                gs_idx = min(3, s_idx)
                g_sp = glows[(c_idx, gs_idx)]
                g_half = GLOW_SIZES[gs_idx] // 2
                glint_ops.append((g_sp, (px_i - g_half, py_i - g_half), None, pygame.BLEND_RGB_ADD))

        if dot_ops:
            self.screen.blits(dot_ops, doreturn=False)
        if glint_ops:
            self.screen.blits(glint_ops, doreturn=False)

        # 5. Project 3D expanding shockwave rings
        for ring in self.shockwaves:
            pts = []
            steps = 36
            for k in range(steps + 1):
                a = (k / steps) * math.tau
                px = ring.radius * math.cos(a)
                pz = ring.radius * math.sin(a)
                rx = px * cos_y - pz * sin_y
                rz_val = px * sin_y + pz * cos_y
                ry = ring.y * cos_p - rz_val * sin_p
                rz2 = ring.y * sin_p + rz_val * cos_p
                depth = 720.0 + rz2
                if depth > 80.0:
                    sc = (720.0 / depth) * self.zoom
                    pts.append((WIDTH * 0.5 + rx * sc + shake_x, HEIGHT * 0.50 + ry * sc + shake_y))
            if len(pts) > 2:
                ring_col = tuple(max(0, min(255, int(c * ring.life))) for c in ring.color)
                pygame.draw.lines(self.screen, ring_col, False, pts, 2)

        # 6. Transition flash overlay
        if self.flash_alpha > 1.0:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((*scene.accent_rgb, int(min(180, self.flash_alpha))))
            self.screen.blit(flash, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        # 7. Floating blessing placard & Crisp UI Overlay
        self._draw_placard(scene, shake_x, shake_y)
        self._render_hud(scene)
        pygame.display.flip()

    def _trigger_sign_particle_transition(self, msg: str, explode_old: bool = True) -> None:
        """Sample strokes of the blessing card and scatter particles to morph into them."""
        text_surf = self.font_sign.render(msg, True, (255, 255, 255))
        card_w = max(150, text_surf.get_width() + 52)
        card_h = 60
        mask = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
        mask.blit(text_surf, text_surf.get_rect(center=(card_w // 2, card_h // 2)))
        pygame.draw.rect(mask, (255, 215, 100, 255), (2, 2, card_w - 4, card_h - 4), width=2, border_radius=13)

        alpha = pygame.surfarray.pixels_alpha(mask)
        xs, ys = np.nonzero(alpha[::2, ::2] > 90)
        del alpha
        if len(xs) == 0:
            self.sign_pop_anim = 1.0
            return

        pts = np.column_stack([xs * 2.0 - card_w * 0.5, ys * 2.0 - card_h * 0.5]).astype(np.float32)
        if len(pts) > 240:
            step = max(1, len(pts) // 240)
            pts = pts[::step][:240]

        n_pts = len(pts)
        if explode_old and len(self.sign_p_pos) > 0:
            idx = np.arange(n_pts) % len(self.sign_p_pos)
            start_pos = self.sign_p_pos[idx].copy()
            angs = self.rng.uniform(0.0, math.tau, n_pts).astype(np.float32)
            spds = self.rng.uniform(90.0, 260.0, n_pts).astype(np.float32)
            start_vel = np.column_stack([np.cos(angs) * spds, np.sin(angs) * spds - 35.0]).astype(np.float32)
        else:
            angs = self.rng.uniform(0.0, math.tau, n_pts).astype(np.float32)
            dists = self.rng.uniform(50.0, 145.0, n_pts).astype(np.float32)
            start_pos = pts + np.column_stack([np.cos(angs) * dists, np.sin(angs) * dists]).astype(np.float32)
            start_vel = np.column_stack([-np.sin(angs) * 140.0, np.cos(angs) * 140.0]).astype(np.float32)

        self.sign_p_tgt = pts
        self.sign_p_pos = start_pos
        self.sign_p_vel = start_vel
        self.sign_pop_anim = 0.0

    def _draw_placard(self, scene: SceneSpec, shake_x: float, shake_y: float) -> None:
        """Render an animated floating festive blessing sign held by the tree."""
        if not self.show_sign or not self.sign_texts:
            return
        msg = self.sign_texts[self.sign_idx % len(self.sign_texts)]
        text_surf = self.font_sign.render(msg, True, (255, 243, 204))
        pad_x = 26
        card_w = max(150, text_surf.get_width() + pad_x * 2)
        card_h = 60

        t = self.sign_pop_anim
        card_alpha = 0.0 if t < 0.42 else min(1.0, (t - 0.42) / 0.45)
        if 0.42 <= t < 1.0:
            sub_t = min(1.0, (t - 0.42) / 0.58)
            pop_scale = 0.92 + 0.08 * sub_t + math.sin(sub_t * math.pi) * 0.06
        else:
            pop_scale = 1.0

        sway_x = math.sin(self.time_sec * 1.6) * 5.0
        bob_y = math.sin(self.time_sec * 2.2) * 6.0

        anchor_x = WIDTH * 0.5 + 95.0 * self.zoom + shake_x
        anchor_y = HEIGHT * 0.50 + 85.0 * self.zoom + shake_y
        card_cx = min(WIDTH - card_w * 0.5 - 28.0, WIDTH * 0.5 + 235.0 * self.zoom + sway_x + shake_x)
        card_cy = HEIGHT * 0.50 + 48.0 * self.zoom + bob_y + shake_y

        # Connecting glowing ribbon from tree branch to placard
        pygame.draw.line(
            self.screen,
            scene.accent_rgb,
            (int(anchor_x), int(anchor_y)),
            (int(card_cx - card_w * 0.34), int(card_cy + card_h * 0.26)),
            3,
        )

        tilt_deg = 3.2 - math.sin(self.time_sec * 1.4) * 1.1
        if card_alpha > 0.02:
            card = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
            pygame.draw.rect(card, (16, 22, 48, int(228 * card_alpha)), (0, 0, card_w, card_h), border_radius=14)
            pygame.draw.rect(
                card, (*scene.accent_rgb, int(235 * card_alpha)), (0, 0, card_w, card_h), width=2, border_radius=14
            )
            pygame.draw.circle(card, (255, 77, 109, int(255 * card_alpha)), (12, 12), 4)
            pygame.draw.circle(card, (255, 209, 102, int(255 * card_alpha)), (card_w - 12, 12), 4)
            text_copy = text_surf.copy()
            text_copy.set_alpha(int(255 * card_alpha))
            card.blit(text_copy, text_copy.get_rect(center=(card_w // 2, card_h // 2)))

            transformed = pygame.transform.rotozoom(card, tilt_deg, pop_scale)
            self.screen.blit(transformed, transformed.get_rect(center=(int(card_cx), int(card_cy))))

        if t < 0.99 and len(self.sign_p_pos) > 0:
            rad = -math.radians(tilt_deg)
            ct, st = math.cos(rad), math.sin(rad)
            glows = self.atlas.glows
            sp_ops: List[Tuple[pygame.Surface, Tuple[int, int], None, int]] = []
            for idx_p, (lx, ly) in enumerate(self.sign_p_pos):
                wx = card_cx + lx * ct - ly * st
                wy = card_cy + lx * st + ly * ct
                sp = glows[(3 if idx_p % 3 else 4, 0 if idx_p % 2 else 1)]
                half = sp.get_width() // 2
                sp_ops.append((sp, (int(wx) - half, int(wy) - half), None, pygame.BLEND_RGB_ADD))
            if sp_ops:
                self.screen.blits(sp_ops, doreturn=False)

    def _render_hud(self, scene: SceneSpec) -> None:
        # Top-left scene indicator
        badge_text = f"[{self.scene_idx + 1}/{len(self.scenes)}] {scene.name}"
        badge_surf = self.font_scene.render(badge_text, True, scene.accent_rgb)
        sub_surf = self.font_sub.render(scene.subtitle, True, (150, 175, 215))
        repo_surf = self.font_sub.render("https://github.com/heyElian", True, (125, 152, 198))
        self.screen.blit(badge_surf, (26, 22))
        self.screen.blit(sub_surf, (26, 48))
        self.screen.blit(repo_surf, (26, 68))

        # Bottom festive title + controls
        glow_pulse = 0.8 + 0.2 * math.sin(self.time_sec * 3.0)
        title_col = tuple(min(255, int(c * glow_pulse)) for c in (255, 232, 165))
        title_surf = self.font_title.render("MERRY CHRISTMAS", True, title_col)
        self.screen.blit(title_surf, title_surf.get_rect(center=(WIDTH // 2, HEIGHT - 58)))

        status = "自动轮播" if self.auto_cycle else "已暂停轮播"
        hint = (
            f"拖拽旋转 | 点击/F 放烟花 | 1-4/N 切换转场 | T 换举牌词 | B 显隐举牌 | Space {status} | R 重置"
        )
        hint_surf = self.font_hint.render(hint, True, (130, 155, 195))
        self.screen.blit(hint_surf, hint_surf.get_rect(center=(WIDTH // 2, HEIGHT - 24)))

    def run(self) -> None:
        """Run the 60FPS interactive event and animation loop."""
        clock = pygame.time.Clock()
        running = True
        while running:
            dt = min(0.05, clock.tick(FPS) / 1000.0)
            running = self._handle_events()
            if not running:
                break
            self._update(dt)
            self._render()
        pygame.quit()


def _build_sign_texts(name: str, text: str) -> List[str]:
    """Build placard blessing list from --name or --text CLI flags."""
    if text.strip():
        parts = [p.strip() for p in text.replace("，", ",").replace("|", ",").split(",") if p.strip()]
        if parts:
            return parts
    prefix = name.strip()
    if not prefix:
        return ["圣诞快乐", "天天开心", "平安顺遂"]
    sep = " " if prefix.isascii() else ""
    return [f"{prefix}{sep}圣诞快乐", f"{prefix}{sep}天天开心", f"{prefix}{sep}平安顺遂"]


def main() -> None:
    """Entry point for the 3D Particle Christmas Tree show."""
    parser = argparse.ArgumentParser(description="3D 粒子圣诞树")
    parser.add_argument("--name", default="", help="举牌对方称呼，如：小美")
    parser.add_argument("--text", default="", help="自定义举牌文案，多条可用逗号分隔")
    args = parser.parse_args()
    CinematicTreeShow(sign_texts=_build_sign_texts(args.name, args.text)).run()


if __name__ == "__main__":
    main()
