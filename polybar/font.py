"""Run with fonttools and the public-domain X.Org misc-fixed 5x8.bdf as argv[1]."""
from pathlib import Path
import sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

icons = [
    '001133777733110000', '002030383c38302000', '006666666666666600',
    '0088cccccc88880000', '001034727172341000', '387c44547c38447c7c00',
    '00010109094949494900', '00ff90909f8080ff00',
]
bitmaps = {0: []}
for block in Path(sys.argv[1]).read_text().split('STARTCHAR ')[1:]:
    code = int(block.split('ENCODING ')[1].splitlines()[0])
    if 32 <= code <= 126:
        bitmaps[code] = bytes.fromhex(block.split('BITMAP\n')[1].split('ENDCHAR')[0])
for i, data in enumerate(icons):
    bitmaps[0xe000 + i] = bytes.fromhex(data)

glyphs, metrics, cmap = {}, {}, {}
for code, rows in bitmaps.items():
    name = f'uni{code:04X}' if code else '.notdef'
    if code:
        cmap[code] = name
    pen = TTGlyphPen(None)
    for j, row in enumerate(rows):
        y = (7 if code >= 0xe000 else 6) - j
        for x in range(8):
            if row & (128 >> x):
                pen.moveTo((100*x, 100*y))
                pen.lineTo((100*x, 100*y+100))
                pen.lineTo((100*x+100, 100*y+100))
                pen.lineTo((100*x+100, 100*y))
                pen.closePath()
    glyphs[name] = pen.glyph()
    metrics[name] = (1000 if code >= 0xe000 else 500, 0)

font = FontBuilder(1000, isTTF=True)
font.setupGlyphOrder(list(glyphs))
font.setupCharacterMap(cmap)
font.setupGlyf(glyphs)
for name, glyph in glyphs.items():
    metrics[name] = metrics[name][0], getattr(glyph, 'xMin', 0)
font.setupHorizontalMetrics(metrics)
font.setupHorizontalHeader(ascent=800, descent=-200)
font.setupNameTable({'familyName': 'Bar Pixel', 'styleName': 'Regular', 'psName': 'BarPixel'})
font.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
font.setupPost()
font.save(Path(__file__).with_name('BarPixel.ttf'))
