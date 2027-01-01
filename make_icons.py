"""Genere les icones PWA (PNG) a partir du logo montagne, sans dependance externe."""
from PIL import Image, ImageDraw

BG = (20, 24, 36)  # fond sombre assorti au site
WHITE = (255, 255, 255)
GREEN_DARK = (47, 102, 87)   # #2F6657
GREEN = (76, 175, 80)        # #4CAF50


def mountain_icon(size: int, scale: float = 0.85) -> Image.Image:
    """Dessine le logo montagne (repris de static/images/mountain-icon.svg)."""
    canvas = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(canvas)

    # zone utile centree (margin pour le maskable)
    m = size * (1 - scale) / 2
    u = size * scale / 100.0  # unite = 1% du SVG dans la zone utile
    ox, oy = m, m

    def pt(x, y):
        return (ox + x * u, oy + y * u)

    # grande montagne blanche (contour)
    d.polygon([pt(50, 10), pt(90, 80), pt(10, 80)], fill=WHITE)
    # pic interne vert fonce
    d.polygon([pt(30, 40), pt(50, 20), pt(70, 40), pt(60, 80), pt(40, 80)],
              fill=GREEN_DARK, outline=WHITE)
    # versant vert
    d.polygon([pt(20, 80), pt(40, 45), pt(60, 80)], fill=GREEN)

    # redraw contours blancs par-dessus pour l'effet stroke du SVG
    d.line([pt(50, 10), pt(90, 80), pt(10, 80), pt(50, 10)], fill=WHITE, width=max(2, int(size * 0.01)))
    d.line([pt(30, 40), pt(50, 20), pt(70, 40), pt(60, 80), pt(40, 80), pt(30, 40)],
           fill=WHITE, width=max(2, int(size * 0.008)))
    return canvas


if __name__ == "__main__":
    mountain_icon(192, 0.85).save("static/images/icon-192.png")
    mountain_icon(512, 0.85).save("static/images/icon-512.png")
    mountain_icon(512, 0.62).save("static/images/icon-maskable-512.png")
    mountain_icon(180, 0.85).save("static/images/apple-touch-icon.png")
    print("icones generees")
