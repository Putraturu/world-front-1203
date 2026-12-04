#!/usr/bin/env python3
"""Deterministic 1024x1024 RGB PNG front page renderer (stdlib only)."""
import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024

# Colors
NAVY = (11, 26, 43)
NAVY2 = (16, 36, 58)
WHITE = (245, 245, 240)
YELLOW = (240, 200, 60)
RED = (220, 50, 50)
GRAY = (170, 180, 190)
LIGHT = (210, 220, 230)
RULE = (60, 90, 120)

# 5x7 bitmap font (ASCII 32-126), each char is 7 rows of 5 bits (MSB on left)
# Font data: 95 chars * 7 bytes
FONT_5X7 = {
    ' ': [0x00,0x00,0x00,0x00,0x00,0x00,0x00],
    '!': [0x04,0x04,0x04,0x04,0x04,0x00,0x04],
    '"': [0x0A,0x0A,0x0A,0x00,0x00,0x00,0x00],
    '#': [0x0A,0x0A,0x1F,0x0A,0x1F,0x0A,0x0A],
    '$': [0x04,0x0F,0x14,0x0E,0x05,0x1E,0x04],
    '%': [0x18,0x19,0x02,0x04,0x08,0x13,0x03],
    '&': [0x0C,0x12,0x14,0x08,0x15,0x12,0x0D],
    "'": [0x04,0x04,0x08,0x00,0x00,0x00,0x00],
    '(': [0x02,0x04,0x08,0x08,0x08,0x04,0x02],
    ')': [0x08,0x04,0x02,0x02,0x02,0x04,0x08],
    '*': [0x00,0x04,0x15,0x0E,0x15,0x04,0x00],
    '+': [0x00,0x04,0x04,0x1F,0x04,0x04,0x00],
    ',': [0x00,0x00,0x00,0x00,0x04,0x04,0x08],
    '-': [0x00,0x00,0x00,0x1F,0x00,0x00,0x00],
    '.': [0x00,0x00,0x00,0x00,0x00,0x00,0x04],
    '/': [0x01,0x01,0x02,0x04,0x08,0x10,0x10],
    '0': [0x0E,0x11,0x13,0x15,0x19,0x11,0x0E],
    '1': [0x04,0x0C,0x04,0x04,0x04,0x04,0x0E],
    '2': [0x0E,0x11,0x01,0x02,0x04,0x08,0x1F],
    '3': [0x1F,0x02,0x04,0x02,0x01,0x11,0x0E],
    '4': [0x02,0x06,0x0A,0x12,0x1F,0x02,0x02],
    '5': [0x1F,0x10,0x1E,0x01,0x01,0x11,0x0E],
    '6': [0x06,0x08,0x10,0x1E,0x11,0x11,0x0E],
    '7': [0x1F,0x01,0x02,0x04,0x08,0x08,0x08],
    '8': [0x0E,0x11,0x11,0x0E,0x11,0x11,0x0E],
    '9': [0x0E,0x11,0x11,0x0F,0x01,0x02,0x0C],
    ':': [0x00,0x04,0x00,0x00,0x00,0x04,0x00],
    ';': [0x00,0x04,0x00,0x00,0x04,0x04,0x08],
    '<': [0x02,0x04,0x08,0x10,0x08,0x04,0x02],
    '=': [0x00,0x00,0x1F,0x00,0x1F,0x00,0x00],
    '>': [0x08,0x04,0x02,0x01,0x02,0x04,0x08],
    '?': [0x0E,0x11,0x01,0x02,0x04,0x00,0x04],
    '@': [0x0E,0x11,0x01,0x0D,0x15,0x15,0x0E],
    'A': [0x0E,0x11,0x11,0x1F,0x11,0x11,0x11],
    'B': [0x1E,0x11,0x11,0x1E,0x11,0x11,0x1E],
    'C': [0x0E,0x11,0x10,0x10,0x10,0x11,0x0E],
    'D': [0x1C,0x12,0x11,0x11,0x11,0x12,0x1C],
    'E': [0x1F,0x10,0x10,0x1E,0x10,0x10,0x1F],
    'F': [0x1F,0x10,0x10,0x1E,0x10,0x10,0x10],
    'G': [0x0E,0x11,0x10,0x17,0x11,0x11,0x0F],
    'H': [0x11,0x11,0x11,0x1F,0x11,0x11,0x11],
    'I': [0x0E,0x04,0x04,0x04,0x04,0x04,0x0E],
    'J': [0x07,0x02,0x02,0x02,0x02,0x12,0x0C],
    'K': [0x11,0x12,0x14,0x18,0x14,0x12,0x11],
    'L': [0x10,0x10,0x10,0x10,0x10,0x10,0x1F],
    'M': [0x11,0x1B,0x15,0x15,0x11,0x11,0x11],
    'N': [0x11,0x11,0x19,0x15,0x13,0x11,0x11],
    'O': [0x0E,0x11,0x11,0x11,0x11,0x11,0x0E],
    'P': [0x1E,0x11,0x11,0x1E,0x10,0x10,0x10],
    'Q': [0x0E,0x11,0x11,0x11,0x15,0x12,0x0D],
    'R': [0x1E,0x11,0x11,0x1E,0x14,0x12,0x11],
    'S': [0x0F,0x10,0x10,0x0E,0x01,0x01,0x1E],
    'T': [0x1F,0x04,0x04,0x04,0x04,0x04,0x04],
    'U': [0x11,0x11,0x11,0x11,0x11,0x11,0x0E],
    'V': [0x11,0x11,0x11,0x11,0x11,0x0A,0x04],
    'W': [0x11,0x11,0x11,0x15,0x15,0x15,0x0A],
    'X': [0x11,0x11,0x0A,0x04,0x0A,0x11,0x11],
    'Y': [0x11,0x11,0x0A,0x04,0x04,0x04,0x04],
    'Z': [0x1F,0x01,0x02,0x04,0x08,0x10,0x1F],
    '[': [0x0E,0x08,0x08,0x08,0x08,0x08,0x0E],
    '\\': [0x10,0x10,0x08,0x04,0x02,0x01,0x01],
    ']': [0x0E,0x02,0x02,0x02,0x02,0x02,0x0E],
    '^': [0x04,0x0A,0x11,0x00,0x00,0x00,0x00],
    '_': [0x00,0x00,0x00,0x00,0x00,0x00,0x1F],
    '`': [0x08,0x04,0x02,0x00,0x00,0x00,0x00],
    'a': [0x00,0x00,0x0E,0x01,0x0F,0x11,0x0F],
    'b': [0x10,0x10,0x16,0x19,0x11,0x11,0x1E],
    'c': [0x00,0x00,0x0E,0x10,0x10,0x11,0x0E],
    'd': [0x01,0x01,0x0D,0x13,0x11,0x11,0x0F],
    'e': [0x00,0x00,0x0E,0x11,0x1F,0x10,0x0E],
    'f': [0x06,0x09,0x08,0x1C,0x08,0x08,0x08],
    'g': [0x00,0x0F,0x11,0x11,0x0F,0x01,0x0E],
    'h': [0x10,0x10,0x16,0x19,0x11,0x11,0x11],
    'i': [0x04,0x00,0x0C,0x04,0x04,0x04,0x0E],
    'j': [0x02,0x00,0x06,0x02,0x02,0x12,0x0C],
    'k': [0x10,0x10,0x12,0x14,0x18,0x14,0x12],
    'l': [0x0C,0x04,0x04,0x04,0x04,0x04,0x0E],
    'm': [0x00,0x00,0x1A,0x15,0x15,0x11,0x11],
    'n': [0x00,0x00,0x16,0x19,0x11,0x11,0x11],
    'o': [0x00,0x00,0x0E,0x11,0x11,0x11,0x0E],
    'p': [0x00,0x00,0x1E,0x11,0x1E,0x10,0x10],
    'q': [0x00,0x00,0x0D,0x13,0x0F,0x01,0x01],
    'r': [0x00,0x00,0x16,0x19,0x10,0x10,0x10],
    's': [0x00,0x00,0x0E,0x10,0x0E,0x01,0x1E],
    't': [0x08,0x08,0x1C,0x08,0x08,0x09,0x06],
    'u': [0x00,0x00,0x11,0x11,0x11,0x13,0x0D],
    'v': [0x00,0x00,0x11,0x11,0x11,0x0A,0x04],
    'w': [0x00,0x00,0x11,0x11,0x15,0x15,0x0A],
    'x': [0x00,0x00,0x11,0x0A,0x04,0x0A,0x11],
    'y': [0x00,0x00,0x11,0x11,0x0F,0x01,0x0E],
    'z': [0x00,0x00,0x1F,0x02,0x04,0x08,0x1F],
    '{': [0x02,0x04,0x04,0x08,0x04,0x04,0x02],
    '|': [0x04,0x04,0x04,0x04,0x04,0x04,0x04],
    '}': [0x08,0x04,0x04,0x02,0x04,0x04,0x08],
    '~': [0x00,0x08,0x15,0x02,0x00,0x00,0x00],
}


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set_pixel(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i+3] = bytes(color)

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(color) * (x1 - x0)
        stride = self.w * 3
        for yy in range(y0, y1):
            start = yy * stride + x0 * 3
            self.buf[start:start + (x1-x0)*3] = row

    def hline(self, x, y, w, color):
        self.fill_rect(x, y, w, 1, color)

    def rect_outline(self, x, y, w, h, color, t=1):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def draw_char(self, ch, x, y, color, scale=1):
        glyph = FONT_5X7.get(ch, FONT_5X7.get('?'))
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    if scale == 1:
                        self.set_pixel(x + col, y + row, color)
                    else:
                        self.fill_rect(x + col * scale, y + row * scale, scale, scale, color)

    def text_width(self, text, scale=1, spacing=1):
        if not text:
            return 0
        return len(text) * 5 * scale + (len(text) - 1) * spacing * scale

    def draw_text(self, text, x, y, color, scale=1, spacing=1):
        cx = x
        for ch in text:
            self.draw_char(ch, cx, y, color, scale)
            cx += (5 + spacing) * scale
        return cx

    def draw_text_centered(self, text, cx, y, color, scale=1, spacing=1):
        w = self.text_width(text, scale, spacing)
        self.draw_text(text, cx - w // 2, y, color, scale, spacing)
        return w

    def wrap_text(self, text, max_width, scale=1, spacing=1):
        words = text.split()
        lines = []
        cur = ''
        for word in words:
            test = word if not cur else cur + ' ' + word
            if self.text_width(test, scale, spacing) <= max_width:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                # if single word too long, hard break
                while self.text_width(word, scale, spacing) > max_width:
                    # break word
                    for i in range(len(word), 0, -1):
                        if self.text_width(word[:i], scale, spacing) <= max_width:
                            lines.append(word[:i])
                            word = word[i:]
                            break
                    else:
                        lines.append(word[:1])
                        word = word[1:]
                cur = word
        if cur:
            lines.append(cur)
        return lines


def write_png(path, canvas):
    def chunk(ctype, data):
        c = ctype + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xFFFFFFFF)

    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter none
        start = y * stride
        raw.extend(canvas.buf[start:start + stride])
    compressed = zlib.compress(bytes(raw), 9)

    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n')
        ihdr = struct.pack('>IIBBBBB', canvas.w, canvas.h, 8, 2, 0, 0, 0)
        f.write(chunk(b'IHDR', ihdr))
        f.write(chunk(b'IDAT', compressed))
        f.write(chunk(b'IEND', b''))


STORIES = [
    {
        'kicker': 'RUSSIA-UKRAINE',
        'live': True,
        'headline': 'Kyiv mall strike kills four as attacks intensify',
        'body': [
            'Russian strike hit Obolon shopping mall above',
            'Heroiv Dnipra metro; third straight day of',
            'daytime strikes. At least 33 civilians killed in',
            'three days. German embassy in Kyiv damaged by',
            'drone; Berlin summoned Russian ambassador.',
            'NATO ministers in Brussels; Rubio warned war',
            'could "metastasise". EU to tighten visas for',
            'Russian citizens.',
        ],
    },
    {
        'kicker': 'STRAIT OF HORMUZ / IRAN',
        'live': True,
        'headline': 'Tanker hits Iranian mine leaving strait',
        'body': [
            'IRGC Navy says oil tanker exploded after striking',
            'an Iranian sea mine. NYT: at least 15 commercial',
            'ships struck mid-to-late Nov. US intercepting',
            '~a dozen Iranian drones daily. Iran\'s Rezaei',
            'threatened US economic targets incl. AI data centers.',
        ],
    },
    {
        'kicker': 'ISRAEL',
        'live': False,
        'headline': 'Eisenkot gains ground to unseat Netanyahu',
        'body': [
            'PM-elect Gadi Eisenkot back on track after all six',
            'of Bennett\'s faction partners broke with him to',
            'negotiate directly with Eisenkot.',
        ],
    },
    {
        'kicker': 'GAZA',
        'live': True,
        'headline': 'Winter storm batters displacement camps',
        'body': [
            'Storm flooded or damaged more than 20,000 tents;',
            'over 1.5 million displaced people affected.',
            'Building collapse injured three amid severe weather.',
        ],
    },
    {
        'kicker': 'MIGRANTS',
        'live': False,
        'headline': '224 dead after boat capsizes off Mauritania',
        'body': [
            'Overloaded boat from Bargny, Senegal, bound for',
            'the Canary Islands capsized off Mauritania.',
            'About 395 aboard; 171 survived the disaster.',
        ],
    },
    {
        'kicker': 'CLIMATE',
        'live': False,
        'headline': 'November tops +2C above pre-industrial',
        'body': [
            'UN WMO: November monthly mean exceeded +2C above',
            'pre-industrial for first time. Strongest El Nino',
            'since 1950 records; expected to persist to at',
            'least March 2027.',
        ],
    },
]


def draw_story(c, story, idx, x, y, w, h):
    # section label
    label = f'{idx:02d}'
    c.fill_rect(x, y, 24, 14, YELLOW)
    c.draw_text(label, x + 3, y + 3, NAVY, 1, 1)
    kx = x + 30

    if story.get('live'):
        c.fill_rect(kx, y, 38, 14, RED)
        c.draw_text('LIVE', kx + 4, y + 3, WHITE, 1, 1)
        kx += 44
    c.draw_text(story['kicker'], kx, y + 3, YELLOW, 1, 1)

    # headline
    hy = y + 24
    headline_lines = c.wrap_text(story['headline'].upper(), w, scale=2, spacing=1)
    max_hl = 2
    hl_lh = 18
    for i, line in enumerate(headline_lines[:max_hl]):
        c.draw_text(line, x, hy + i * hl_lh, WHITE, 2, 1)
    hy += len(headline_lines[:max_hl]) * hl_lh + 12

    # body
    by = hy
    line_h = 12
    max_by = y + h - 10
    for line in story['body']:
        wrapped = c.wrap_text(line, w, scale=1, spacing=1)
        for wl in wrapped:
            if by + 7 <= max_by:
                c.draw_text(wl, x, by, LIGHT, 1, 1)
                by += line_h

    c.hline(x, y + h - 2, w, RULE)


def render():
    c = Canvas(WIDTH, HEIGHT, NAVY)

    # top banner
    c.fill_rect(0, 0, WIDTH, 108, (7, 18, 32))
    c.fill_rect(0, 0, WIDTH, 4, RED)
    c.hline(0, 108, WIDTH, YELLOW)
    c.hline(0, 110, WIDTH, (120, 90, 20))

    # masthead with red LIVE accent
    mast = 'WORLD FRONT'
    mast_scale = 7
    mast_w = c.text_width(mast, mast_scale, 1)
    mast_x = (WIDTH - mast_w) // 2
    c.draw_text(mast, mast_x, 16, WHITE, mast_scale, 1)
    # red accent block beside masthead
    accent_w = 72
    accent_h = 24
    accent_x = mast_x + mast_w + 14
    accent_y = 28
    if accent_x + accent_w < WIDTH - 10:
        c.fill_rect(accent_x, accent_y, accent_w, accent_h, RED)
        c.draw_text('LIVE', accent_x + 10, accent_y + 5, WHITE, 2, 1)

    c.draw_text_centered('THURSDAY 3 DECEMBER 2026', WIDTH // 2, 78, YELLOW, 2, 1)

    # edition strip
    strip_y = 114
    c.fill_rect(0, strip_y, WIDTH, 24, NAVY2)
    c.draw_text('VERIFIED GLOBAL BRIEFING', 24, strip_y + 7, GRAY, 1, 1)
    right_txt = f'{len(STORIES)} STORIES  |  EDITION: 2026-12-03'
    c.draw_text(right_txt, WIDTH - 24 - c.text_width(right_txt, 1, 1), strip_y + 7, GRAY, 1, 1)
    c.hline(0, strip_y + 24, WIDTH, RULE)

    # layout
    margin = 28
    gutter = 24
    col_w = (WIDTH - margin * 2 - gutter) // 2
    left_x = margin
    right_x = margin + col_w + gutter
    top_y = 150
    bottom_y = HEIGHT - 46
    content_h = bottom_y - top_y

    c.fill_rect(WIDTH // 2 - 1, top_y, 2, content_h, RULE)

    left_stories = list(enumerate(STORIES[:3], start=1))
    right_stories = list(enumerate(STORIES[3:], start=4))

    # fixed-ish heights for better rhythm, last takes remainder
    left_heights = [300, 290, content_h - 590]
    right_heights = [285, 270, content_h - 555]
    # guard against negatives
    if left_heights[2] < 180:
        left_heights = [content_h // 3] * 3
        left_heights[2] = content_h - sum(left_heights[:2])
    if right_heights[2] < 180:
        right_heights = [content_h // 3] * 3
        right_heights[2] = content_h - sum(right_heights[:2])

    def layout_col(items, heights, x, y, w):
        cur_y = y
        for (idx, s), sh in zip(items, heights):
            draw_story(c, s, idx, x, cur_y + 4, w, sh - 4)
            cur_y += sh

    layout_col(left_stories, left_heights, left_x, top_y, col_w)
    layout_col(right_stories, right_heights, right_x, top_y, col_w)

    # footer
    c.fill_rect(0, HEIGHT - 40, WIDTH, 40, (7, 18, 32))
    c.hline(0, HEIGHT - 40, WIDTH, YELLOW)
    footer = f'{len(STORIES)} VERIFIED STORIES  |  SOURCES: BRIEFED REPORTS  |  PURE PYTHON STDLIB  |  DETERMINISTIC'
    c.draw_text_centered(footer, WIDTH // 2, HEIGHT - 25, GRAY, 1, 1)

    return c


def main():
    default_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'entry.png')
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('OUTPUT_PATH', default_path)
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    canvas = render()
    write_png(out_path, canvas)
    size = os.path.getsize(out_path)
    print(f'Wrote {out_path} ({size} bytes)')


if __name__ == '__main__':
    main()
