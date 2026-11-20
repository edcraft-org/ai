"""Draw the original Biology skill schematics. Requires Pillow in the dev env."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = (
    Path(__file__).resolve().parents[1]
    / "src/edcraft_validator/domains/biology/h2_figures"
)
INK = "#122632"
PAPER = "#ffffff"
CYTOSOL = "#e8f5fb"
MEMBRANE = "#17647a"
NUCLEUS = "#e7d7f6"
ER = "#113b91"
GOLGI = "#9c4f18"
MITO = "#a74035"
CHLOROPLAST = "#43733a"
FONT = ImageFont.load_default(size=22)


def canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (580, 330), PAPER)
    return image, ImageDraw.Draw(image)


def label(draw: ImageDraw.ImageDraw, letter: str, start: tuple, end: tuple) -> None:
    draw.line((start, end), fill=INK, width=2)
    x, y = start
    draw.ellipse((x - 13, y - 13, x + 13, y + 13), fill=PAPER, outline=INK, width=2)
    draw.text(start, letter, anchor="mm", font=FONT, fill=INK)
    x, y = end
    draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=INK)


def animal_cell() -> None:
    image, draw = canvas()
    draw.ellipse((78, 42, 496, 290), fill=CYTOSOL, outline=MEMBRANE, width=5)
    draw.ellipse((195, 91, 329, 216), fill=NUCLEUS, outline="#604278", width=5)
    draw.ellipse((203, 99, 321, 208), outline="#604278", width=2)
    draw.ellipse((244, 137, 274, 167), fill="#7f55a2", outline=INK, width=1)
    for index in range(3):
        y = 111 + index * 22
        draw.line((135, y, 177, y, 188, y + 10), fill=ER, width=4)
        for x in (135, 150, 166):
            draw.ellipse((x - 3, y - 8, x + 3, y - 2), fill=INK)
    for index in range(3):
        y = 106 + index * 15
        draw.arc((343, y, 424, y + 24), 8, 178, fill=GOLGI, width=4)
    for offset in (0, 15, 30):
        draw.arc((345, 190 + offset, 389, 208 + offset), 180, 355, fill=ER, width=3)
    draw.ellipse((413, 190, 441, 218), fill="#f9dc97", outline=INK, width=2)
    draw.rounded_rectangle(
        (137, 209, 204, 235), radius=12, fill="#f5c7ba", outline=MITO, width=2
    )
    draw.line(
        [(147, 219), (158, 226), (171, 216), (182, 227), (192, 217)], fill=MITO, width=2
    )
    draw.rectangle((291, 241, 327, 252), outline=INK, fill="#a6be51", width=2)
    draw.rectangle((301, 225, 313, 239), outline=INK, fill="#a6be51", width=2)
    for pos in ((221, 236), (232, 246), (241, 231)):
        draw.ellipse((pos[0] - 3, pos[1] - 3, pos[0] + 3, pos[1] + 3), fill=INK)
    for letter, start, end in (
        ("A", (48, 90), (146, 125)),
        ("B", (310, 32), (317, 119)),
        ("C", (384, 37), (387, 124)),
        ("D", (526, 211), (434, 205)),
        ("E", (407, 307), (368, 219)),
        ("F", (280, 306), (304, 245)),
        ("G", (179, 303), (220, 238)),
        ("H", (52, 228), (167, 220)),
        ("J", (526, 120), (475, 124)),
        ("K", (48, 174), (250, 152)),
    ):
        label(draw, letter, start, end)
    image.save(OUT / "animal-cell.png")


def plant_cell() -> None:
    image, draw = canvas()
    draw.rounded_rectangle(
        (82, 35, 492, 293), radius=35, fill="#cbe6a7", outline="#4c6021", width=8
    )
    draw.rounded_rectangle(
        (101, 54, 473, 274), radius=29, fill=CYTOSOL, outline=MEMBRANE, width=3
    )
    draw.rounded_rectangle(
        (209, 99, 426, 230), radius=25, fill="#f4fbfe", outline=MEMBRANE, width=2
    )
    draw.ellipse((127, 139, 193, 205), fill=NUCLEUS, outline="#604278", width=2)
    draw.ellipse((149, 158, 167, 175), fill="#7f55a2")
    draw.ellipse((243, 69, 330, 96), fill="#c3dfac", outline=CHLOROPLAST, width=3)
    for x in (264, 282, 300):
        draw.line((x, 75, x, 89), fill=CHLOROPLAST, width=4)
    for letter, start, end in (
        ("A", (45, 105), (86, 108)),
        ("B", (37, 237), (103, 237)),
        ("C", (341, 29), (296, 82)),
        ("D", (451, 310), (447, 247)),
        ("E", (154, 310), (159, 188)),
    ):
        label(draw, letter, start, end)
    image.save(OUT / "plant-cell.png")


def organelles() -> None:
    image, draw = canvas()
    draw.ellipse((22, 85, 271, 240), fill="#f5c7ba", outline=MITO, width=4)
    draw.ellipse((32, 95, 261, 230), outline=MITO, width=2)
    draw.line(
        [
            (47, 151),
            (72, 152),
            (87, 189),
            (103, 128),
            (118, 171),
            (145, 139),
            (164, 196),
            (179, 129),
            (193, 182),
            (221, 152),
            (248, 153),
        ],
        fill=MITO,
        width=5,
        joint="curve",
    )
    draw.ellipse((305, 85, 558, 240), fill="#d5ebc4", outline=CHLOROPLAST, width=4)
    draw.ellipse((315, 95, 548, 230), outline=CHLOROPLAST, width=2)
    for x, y in ((340, 140), (408, 159), (474, 125)):
        for row in range(4):
            draw.rounded_rectangle(
                (x, y + row * 8, x + 37, y + row * 8 + 6),
                radius=3,
                fill="#547f42",
                outline=CHLOROPLAST,
            )
    for letter, start, end in (
        ("A", (69, 46), (85, 181)),
        ("B", (217, 45), (217, 201)),
        ("C", (458, 47), (489, 141)),
        ("D", (373, 278), (375, 190)),
    ):
        label(draw, letter, start, end)
    image.save(OUT / "organelles.png")


def phylogeny() -> None:
    image, draw = canvas()
    for a, b in (
        ((48, 171), (142, 171)),
        ((142, 171), (142, 239)),
        ((142, 239), (430, 239)),
        ((142, 171), (142, 115)),
        ((142, 115), (276, 115)),
        ((276, 72), (276, 161)),
        ((276, 72), (430, 72)),
        ((276, 161), (430, 161)),
    ):
        draw.line((a, b), fill=INK, width=4)
    for name, y in (("P", 72), ("Q", 161), ("R", 239)):
        draw.text((445, y), name, anchor="lm", font=FONT, fill=INK)
    image.save(OUT / "phylogeny.png")


def punnett() -> None:
    image, draw = canvas()
    xs = (44, 137, 230, 323, 416, 509)
    ys = (70, 149, 229)
    for x in xs:
        draw.line((x, ys[0], x, ys[-1]), fill=INK, width=3)
    for y in ys:
        draw.line((xs[0], y, xs[-1], y), fill=INK, width=3)
    for iy, row in enumerate(
        (("", "RT", "Rt", "rT", "rt"), ("rt", "P", "Q", "R", "S"))
    ):
        for ix, word in enumerate(row):
            location = ((xs[ix] + xs[ix + 1]) // 2, (ys[iy] + ys[iy + 1]) // 2)
            draw.text(location, word, anchor="mm", font=FONT, fill=INK)
    image.save(OUT / "punnett.png")


def particle_types() -> None:
    image, draw = canvas()
    draw.ellipse((52, 78, 232, 258), fill="#e7effa", outline=ER, width=4)
    draw.ellipse((66, 92, 218, 244), outline=ER, width=3)
    draw.polygon(
        [(104, 161), (121, 128), (161, 128), (181, 160), (161, 198), (121, 198)],
        outline=INK,
        width=3,
        fill="#d9e1f5",
    )
    draw.line(
        [(119, 161), (130, 153), (142, 170), (155, 150), (165, 163)], fill=INK, width=3
    )
    draw.polygon(
        [(372, 104), (426, 68), (477, 104), (469, 161), (416, 181), (376, 153)],
        outline=INK,
        width=4,
        fill="#e8e2f3",
    )
    draw.line((422, 174, 422, 246), fill=INK, width=9)
    draw.line((401, 246, 443, 246), fill=INK, width=4)
    for end in ((379, 274), (406, 284), (437, 283), (463, 274)):
        draw.line(((422, 246), end), fill=INK, width=3)
    draw.text((139, 294), "X", anchor="mm", font=FONT, fill=INK)
    draw.text((423, 306), "Y", anchor="mm", font=FONT, fill=INK)
    image.save(OUT / "particle-types.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    animal_cell()
    plant_cell()
    organelles()
    phylogeny()
    punnett()
    particle_types()
