"""Draw the application icon. Run only when the artwork changes (needs Pillow)."""
from pathlib import Path
from PIL import Image, ImageDraw

S = 1024


def artwork(small=False):
    image = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    gradient = Image.new('RGBA', (S, S))
    pen = ImageDraw.Draw(gradient)
    top, bottom = (22, 78, 148), (9, 30, 74)
    for y in range(S):
        t = y / (S - 1)
        pen.line([(0, y), (S, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((24, 24, S - 24, S - 24), radius=210, fill=255)
    image.paste(gradient, (0, 0), mask)
    draw = ImageDraw.Draw(image)
    white, amber = (255, 255, 255, 255), (255, 186, 46, 255)
    band = 96 if small else 74
    # Headphones: band, then two cups.
    draw.arc((192, 190, 832, 830), 180, 360, fill=white, width=band)
    for x in (192, 832 - band):
        draw.rectangle((x, 508, x + band, 600), fill=white)
    cup = 176 if small else 150
    for left in (150, S - 150 - cup):
        draw.rounded_rectangle((left, 540, left + cup, 826), radius=66, fill=white)
    # Play mark between the cups.
    draw.polygon([(430, 420), (430, 720), (672, 570)], fill=amber)
    draw.line([(430, 420), (430, 720), (672, 570), (430, 420), (430, 720)], fill=amber, width=34, joint='curve')
    return image


def main():
    target = Path(__file__).resolve().parents[1] / 'assets'
    target.mkdir(exist_ok=True)
    frames = [artwork(size <= 32).resize((size, size), Image.LANCZOS) for size in (16, 20, 24, 32, 40, 48, 64, 128, 256)]
    frames[-1].save(target / 'freeAudio.ico', format='ICO', sizes=[f.size for f in frames], append_images=frames[:-1])
    artwork().resize((512, 512), Image.LANCZOS).save(target / 'freeAudio.png')


if __name__ == '__main__':
    main()
