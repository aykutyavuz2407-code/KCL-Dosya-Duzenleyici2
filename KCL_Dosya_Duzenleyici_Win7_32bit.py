# -*- coding: utf-8 -*-
"""KCL Dosya Duzenleyici - Windows 7 32-bit uyumlu kaynak kodu."""

import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox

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

    for line in text.splitlines(True):
        if line.endswith('\r\n'):
            body, ending = line[:-2], '\r\n'
        elif line.endswith('\n') or line.endswith('\r'):
            body, ending = line[:-1], line[-1]
        else:
            body, ending = line, ''

        def replace_record(match):
            old_code, inside, gap, old_value, tail_space = match.groups()
            for i, (source_code, target_code, new_value) in enumerate(rules):
                if old_code == source_code:
                    if old_code != target_code or old_value != new_value:
                        counts[i] += 1
                    return '[' + target_code + inside + gap + new_value + tail_space + ']'
            return match.group(0)

        output.append(RECORD_RE.sub(replace_record, body) + ending)

    return ''.join(output), counts


class App:
    def __init__(self, root):
        self.root = root
        self.root.title('KCL Dosya Duzenleyici')
        self.root.geometry('900x680')
        self.root.minsize(760, 520)

        self.source = tk.StringVar()
        self.destination = tk.StringVar()
        self.status = tk.StringVar(value='Once duzenlenecek KCL dosyasini secin.')
        self.rule_rows = []

        tk.Label(
            root, text='KCL DOSYA DUZENLEYICI',
            font=('Arial', 15, 'bold')
        ).pack(pady=10)

        top = tk.Frame(root)
        top.pack(fill='x', padx=12, pady=4)
        tk.Label(top, text='Kaynak dosya:', width=17, anchor='w').grid(row=0, column=0)
        tk.Entry(top, textvariable=self.source).grid(row=0, column=1, sticky='ew', padx=4)
        tk.Button(top, text='Gozat...', command=self.pick_source).grid(row=0, column=2)
        top.columnconfigure(1, weight=1)

        out = tk.Frame(root)
        out.pack(fill='x', padx=12, pady=4)
        tk.Label(out, text='Kaydedilecek dosya:', width=17, anchor='w').grid(row=0, column=0)
        tk.Entry(out, textvariable=self.destination).grid(row=0, column=1, sticky='ew', padx=4)
        tk.Button(out, text='Farkli kaydet...', command=self.pick_destination).grid(row=0, column=2)
        out.columnconfigure(1, weight=1)

        box = tk.LabelFrame(
            root,
            text='Duzenleme kurallari - istediginiz kadar satir ekleyebilirsiniz',
            padx=8, pady=6
        )
        box.pack(fill='both', expand=True, padx=12, pady=8)

        header = tk.Frame(box)
        header.pack(fill='x', padx=4)
        tk.Label(header, text='Bulunacak kod', font=('Arial', 9, 'bold'), width=22).grid(row=0, column=0, padx=3, pady=3)
        tk.Label(header, text='Yazilacak kod', font=('Arial', 9, 'bold'), width=22).grid(row=0, column=1, padx=3, pady=3)
        tk.Label(header, text='Yeni deger (orn. 3.0)', font=('Arial', 9, 'bold'), width=22).grid(row=0, column=2, padx=3, pady=3)
        tk.Label(header, text='Sil', font=('Arial', 9, 'bold'), width=7).grid(row=0, column=3, padx=3, pady=3)
if __name__ == '__main__':
    root = tk.Tk()
    app = App(root)
    root.mainloop()
