"""Original geometric fantasy emblems, authored for this client (no external assets).

Rasterized with Tk itself and embedded as Python so frozen builds need no data files.
"""
import tkinter as tk

CLASSES = {
    'DRUID': ('#b96924', 'leaf'), 'WARRIOR': ('#86684c', 'sword'),
    'PALADIN': ('#c45e91', 'cross'), 'HUNTER': ('#527b35', 'arrow'),
    'ROGUE': ('#a38b22', 'sword'), 'PRIEST': ('#858da5', 'cross'),
    'SHAMAN': ('#286cb5', 'bolt'), 'MAGE': ('#36869c', 'star'),
    'WARLOCK': ('#7963b4', 'star'), 'DEATHKNIGHT': ('#a23249', 'sword'),
    'MONK': ('#21836e', 'leaf'), 'DEMONHUNTER': ('#75519b', 'arrow'),
    'EVOKER': ('#347c75', 'bolt'),
}


def class_icon(master, name, size=24):
    color, symbol = CLASSES.get(str(name).upper().replace(' ', '').replace('_', ''), ('#697586', 'star'))
    picture = tk.PhotoImage(master=master, width=size, height=size)
    # Purpose-built small pixel silhouettes; each color also carries a shape cue.
    for y in range(size):
        for x in range(size):
            u, v = x / size, y / size
            if not (.04 < u < .96 and .04 < v < .96):
                continue
            mark = {
                'sword': abs(u + v - 1) < .065 and .17 < u < .83 or abs(u-v) < .06 and .55 < u < .8,
                'leaf': ((u-.5)/.24)**2 + ((v-.5)/.34)**2 < 1 and abs(u-v) > .035,
                'cross': abs(u-.5) < .07 and .18 < v < .83 or abs(v-.42) < .07 and .22 < u < .78,
                'arrow': abs(u-.5) < .04 and .2 < v < .85 or abs(abs(u-.5)-(v-.18)) < .05 and v < .5,
                'bolt': abs(u-(.65-v*.4)) < .09 and .15 < v < .85,
                'star': abs(u-.5) + abs(v-.5) < .32 or abs(u-.5) < .035 or abs(v-.5) < .035,
            }[symbol]
            picture.put('#fff2c8' if mark else color, (x, y))
    return picture


def crest(master, scale=1):
    canvas = tk.Canvas(master, width=round(84*scale), height=round(88*scale), background='#F8FAFC', highlightthickness=0)
    canvas.create_polygon(32, 2, 59, 13, 55, 44, 32, 63, 9, 44, 5, 13,
                          fill='#17385d', outline='#be913c', width=3)
    canvas.create_polygon(18, 18, 25, 41, 32, 27, 39, 41, 46, 18, 42, 48,
                          34, 48, 32, 41, 28, 48, 21, 48, fill='#f5ce70')
    canvas.scale('all', 0, 0, 1.3*scale, 1.3*scale)
    return canvas


def action_icon(master, name, size=18, color='#334155'):
    """Original consistent two-pixel line symbols, independent of installed fonts."""
    picture = tk.PhotoImage(master=master, width=size, height=size)
    # Normalized paths share the same stroke width and optical bounds.
    paths = {
        'connection': [[(3, 9), (6, 6), (9, 6), (11, 8)], [(7, 10), (9, 12), (12, 12), (15, 9)], [(6, 12), (12, 6)]],
        'edit': [[(4, 13), (5, 10), (12, 3), (15, 6), (8, 13), (4, 13)], [(10, 5), (13, 8)]],
        'discord': [[(3, 5), (6, 3), (12, 3), (15, 5), (16, 12), (12, 14), (11, 12), (7, 12), (6, 14), (2, 12), (3, 5)], [(6, 8), (6, 9)], [(12, 8), (12, 9)]],
        'info': [[(9, 2), (14, 4), (16, 9), (14, 14), (9, 16), (4, 14), (2, 9), (4, 4), (9, 2)], [(9, 8), (9, 12)], [(9, 5), (9, 5)]],
        'copy': [[(6, 3), (14, 3), (14, 12), (6, 12), (6, 3)], [(3, 6), (3, 15), (11, 15)]],
        'folder': [[(2, 5), (7, 5), (9, 7), (16, 7), (14, 14), (2, 14), (2, 5)]],
        'users': [[(5, 3), (7, 3), (8, 6), (6, 8), (4, 6), (5, 3)], [(2, 15), (2, 12), (5, 10), (8, 10), (11, 12), (11, 15)], [(12, 4), (14, 5), (14, 8)], [(13, 10), (16, 12), (16, 15)]],
        'enroll': [[(5, 3), (8, 3), (9, 6), (7, 8), (4, 6), (5, 3)], [(2, 15), (2, 12), (5, 10), (8, 10)], [(13, 9), (13, 15)], [(10, 12), (16, 12)]],
        'sync': [[(3, 8), (4, 4), (8, 2), (12, 3), (15, 6)], [(15, 2), (15, 6), (11, 6)], [(15, 10), (14, 14), (10, 16), (6, 15), (3, 12)], [(3, 16), (3, 12), (7, 12)]],
        'eye': [[(2, 9), (6, 5), (12, 5), (16, 9), (12, 13), (6, 13), (2, 9)], [(8, 8), (10, 8), (10, 10), (8, 10), (8, 8)]],
        'revoke': [[(9, 2), (15, 4), (14, 11), (9, 16), (4, 11), (3, 4), (9, 2)], [(6, 6), (12, 12)], [(12, 6), (6, 12)]],
        'logout': [[(8, 3), (3, 3), (3, 15), (8, 15)], [(7, 9), (16, 9)], [(12, 5), (16, 9), (12, 13)]],
    }
    paths['rotate'] = paths['sync']
    # Rasterize line segments without Pillow or platform-specific font glyphs.
    for path in paths[name]:
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            ax, ay, bx, by = [v * size / 18 for v in (ax, ay, bx, by)]
            for y in range(size):
                for x in range(size):
                    dx, dy = bx-ax, by-ay
                    t = max(0, min(1, ((x-ax)*dx + (y-ay)*dy) / (dx*dx + dy*dy or 1)))
                    if (x-ax-t*dx)**2 + (y-ay-t*dy)**2 <= (size/18)**2:
                        picture.put(color, (x, y))
    return picture
