# -*- coding: utf-8 -*-
"""KCL Dosya Duzenleyici - Windows 7 32-bit icin kaynak kodu."""
import re
import os
import tkinter as tk
from tkinter import filedialog, messagebox

# Satir icindeki her tam [KOD( ... ) DEGER] kaydini yakalar.
# [16( ile eslesir; [116( veya metin icindeki 16 ile eslesmez.
RECORD_RE = re.compile(
    r'\[(\d+)(\([^]\r\n]*\))([ \t]+)'
    r'([-+]?(?:\d+(?:\.\d*)?|\.\d+))([ \t]*)\]'
)
NUMBER_RE = re.compile(r'^[-+]?(?:\d+(?:\.\d*)?|\.\d+)$')


def decode_file(raw):
    if raw.startswith(b'\xef\xbb\xbf'):
        return raw.decode('utf-8-sig'), 'utf-8-sig'
    for enc in ('utf-8', 'cp1254'):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            pass
    return raw.decode('latin-1'), 'latin-1'


def process_text(text, rules):
    output = []
    counts = [0] * len(rules)

    # Her satirdaki butun KCL kayitlarini tara; satir basindaki
    # diger alanlar, bosluklar ve satir sonlari aynen korunur.
    for line in text.splitlines(True):
        if line.endswith('\\r\\n'):
            body, ending = line[:-2], '\\r\\n'
        elif line.endswith('\\n') or line.endswith('\\r'):
            body, ending = line[:-1], line[-1]
        else:
            body, ending = line, ''

        def replace_record(match):
            old_code, inside, gap, old_value, tail_space = match.groups()
            for i, (source_code, target_code, value) in enumerate(rules):
                if old_code == source_code:
                    if old_code != target_code or old_value != value:
                        counts[i] += 1
                    return ('[' + target_code + inside + gap + value +
                            tail_space + ']')
            return match.group(0)

        body = RECORD_RE.sub(replace_record, body)
        output.append(body + ending)

    return ''.join(output), counts


class App:
    def __init__(self, root):
        self.root = root
        root.title('KCL Dosya Duzenleyici')
        root.geometry('850x650')
        root.minsize(760, 560)
        self.source = tk.StringVar()
        self.destination = tk.StringVar()
        self.status = tk.StringVar(value='Duzenlenecek KCL dosyasini secin.')
        self.rule_vars = []

        tk.Label(root, text='KCL DOSYA DUZENLEYICI', font=('Arial', 15, 'bold')).pack(pady=10)
        top = tk.Frame(root)
        top.pack(fill='x', padx=12, pady=3)
        tk.Label(top, text='Kaynak dosya:', width=17, anchor='w').grid(row=0, column=0)
        tk.Entry(top, textvariable=self.source).grid(row=0, column=1, sticky='ew', padx=4)
        tk.Button(top, text='Gozat...', command=self.pick_source).grid(row=0, column=2)
        top.columnconfigure(1, weight=1)

        out = tk.Frame(root)
        out.pack(fill='x', padx=12, pady=3)
        tk.Label(out, text='Kaydedilecek dosya:', width=17, anchor='w').grid(row=0, column=0)
        tk.Entry(out, textvariable=self.destination).grid(row=0, column=1, sticky='ew', padx=4)
        tk.Button(out, text='Farkli kaydet...', command=self.pick_destination).grid(row=0, column=2)
        out.columnconfigure(1, weight=1)

        box = tk.LabelFrame(root, text='Duzenleme kurallari - istediginiz kadar satir ekleyebilirsiniz', padx=8, pady=6)
        box.pack(fill='both', expand=True, padx=12, pady=8)

        header = tk.Frame(box)
        header.pack(fill='x', padx=4)
        for col, label, width in ((0, 'Bulunacak kod', 22), (1, 'Yazilacak kod', 22), (2, 'Son deger (orn. 3.0)', 22)):
            tk.Label(header, text=label, font=('Arial', 9, 'bold'), width=width).grid(row=0, column=col, padx=3, pady=3)

        # Kaydirilabilir kurallar alani: uzun listelerde pencere tasmaz.
        area = tk.Frame(box)
        area.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(area, highlightthickness=0)
        scrollbar = tk.Scrollbar(area, orient='vertical', command=self.canvas.yview)
if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
