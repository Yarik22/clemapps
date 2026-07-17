from PIL import Image, ImageDraw, ImageEnhance


def pixelize(image, block_size=8, num_colors=0, dither=False, outline=False, brightness=0, contrast=0):
    img = image.convert('RGB')
    w, h = img.size

    if contrast != 0:
        factor = (100 + contrast) / 100
        img = ImageEnhance.Contrast(img).enhance(factor)

    if brightness != 0:
        factor = (100 + brightness) / 100
        img = ImageEnhance.Brightness(img).enhance(factor)

    small_w = max(1, w // block_size)
    small_h = max(1, h // block_size)
    small = img.resize((small_w, small_h), Image.NEAREST)

    if num_colors > 0:
        dither_method = Image.FLOYDSTEINBERG if dither else Image.NONE
        small = small.quantize(colors=min(num_colors, 256), dither=dither_method).convert('RGB')

    result = small.resize((w, h), Image.NEAREST)

    if outline:
        draw = ImageDraw.Draw(result)
        for x in range(0, w, block_size):
            draw.line([(x, 0), (x, h)], fill='black', width=1)
        for y in range(0, h, block_size):
            draw.line([(0, y), (w, y)], fill='black', width=1)

    return result
