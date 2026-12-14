#!/usr/bin/env python3
"""Check actual topbar paint, including fixed-title clipping and focus transitions."""
import json
import sys
sys.dont_write_bytecode = True
from native_png import read_png

mode, viewport, before, after = sys.argv[1:5]
width, height, a = read_png(before, int(viewport))
w, h, b = read_png(after, int(viewport))
assert (width, height) == (w, h)
scale = width / int(viewport)
half = int(viewport) / 2 if mode == "native" else 150
left, right = round(width / 2 - half * scale), round(width / 2 + half * scale)
changed = []
# Files changes the 1px divider below the title.
for y in range(round((39 if mode == "same" else 40) * scale)):
    for x in range(left, right):
        if a[y][x * 4:x * 4 + 4] != b[y][x * 4:x * 4 + 4]:
            changed.append((x, y))
if mode == "same":
    assert not changed, "Topbar title did not return to the expected paint"
else:
    assert changed, "Title missing, clipped, or stale in native screenshot"
    if mode in {"center", "native"}:
        xs, ys = zip(*changed)
        if mode == "center":
            assert abs((min(xs) + max(xs) + 1) / 2 - width / 2) <= 3 * scale, "Title not centered on whole window"
        assert min(ys) > 0 and max(ys) < 40 * scale, "Title outside topbar"
    if mode == "native":
        with open(sys.argv[5]) as file:
            geometry = json.load(file)
        group = next(e for e in geometry["elements"] if ">button.tt." in e["path"] and ">span." not in e["path"])
        icon = next(element for element in geometry["elements"] if ">span.tn-dk." in element["path"])
        x, y, group_width, group_height = group["rect"]
        assert abs(x + group_width / 2 - int(viewport) / 2) <= 1, "Native title group is not centered"
        add = next(e for e in geometry["elements"] if ".tb-add" in e["path"])["rect"]
        tools = next(e for e in geometry["elements"] if ".tb-tools" in e["path"])["rect"]
        assert add[0] + add[2] < x and x + group_width < tools[0], "Title overlaps native controls"
        if sys.argv[6] == "constrained":
            assert 0 < min(x - add[0] - add[2], tools[0] - x - group_width) <= 16, "Unused title space"
        if sys.argv[6] == "wide":
            assert group_width > 600 and max(xs) > width / 2 + 300 * scale, "Long title still capped"
        assert group_height == 40, "Native title changes topbar height"
        # Native ellipsis bearings need not be symmetric; center the full title box.
        assert min(xs) >= (x - 2) * scale and max(xs) < (x + group_width + 2) * scale, "Paint escapes centered native title box"
        ix, iy, iw, ih = icon["rect"]
        assert icon["visible"] and iw > 0 and ih > 0, "Native icon is hidden"
        assert ix >= x - 1 and ix + iw <= x + group_width + 1, "Native icon is clipped"
        pixels = []
        painted = 0
        for py in range(round(iy * scale), round((iy + ih) * scale)):
            for px in range(round(ix * scale), round((ix + iw) * scale)):
                pixel = b[py][px * 4:px * 4 + 4]
                pixels.append(pixel)
                painted += pixel != a[py][px * 4:px * 4 + 4]
        assert painted >= 4 * scale * scale, "Native icon did not actually paint"
        if sys.argv[6] == "vim":
            green = sum(pixel[1] > pixel[0] + 25 and pixel[1] > pixel[2] + 15 for pixel in pixels)
            assert green > len(pixels) / 20, "Real Vim did not produce its native green application icon"
print(f"Native title pixels: {mode} PASS")
