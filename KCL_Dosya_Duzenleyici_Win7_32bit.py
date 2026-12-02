# -*- coding: utf-8 -*-
"""KCL Dosya Duzenleyici - Windows 7 32-bit icin kaynak kodu."""
import re
import os
import tkinter as tk
from tkinter import filedialog, messagebox

# Satirin basindaki tam [KOD( ... ) DEGER] kaydini yakalar.
# [16( ile eslesir; [116( veya metin icindeki 16 ile eslesmez.
RECORD_RE = re.compile(
    r'^([ \t]*)\[(\d+)(\([^]\r\n]*\))([ \t]+)'
    r'([-+]?(?:\d+(?:\.\d*)?|\.\d+))([ \t]*)\](.*)$'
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
        match = RECORD_RE.match(body)
        if not match:
            output.append(line)
            continue
        indent, old_code, inside, gap, old_value, tail_space, rest = match.groups()
        for i, (source_code, target_code, value) in enumerate(rules):
            if old_code == source_code:
                if old_code != target_code or old_value != value:
                    counts[i] += 1
                body = (indent + '[' + target_code + inside + gap + value +
                        tail_space + ']' + rest)
                break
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
        self.rows_frame = tk.Frame(self.canvas)
        self.rows_frame.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas_window = self.canvas.create_window((0, 0), window=self.rows_frame, anchor='nw')
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(self.canvas_window, width=e.width))
        self.canvas.bind_all('<MouseWheel>', self.on_mousewheel)

        defaults = [('11', '16', '3.0'), ('16', '16', '3.0'),
                    ('20', '20', '4.0'), ('27', '27', '5.0'), ('30', '30', '5.0'),
                    ('36', '36', ''), ('42', '42', ''), ('52', '52', '')]
        for values in defaults:
            self.add_rule(values)

        controls = tk.Frame(box)
        controls.pack(fill='x', pady=(6, 0))
        tk.Button(controls, text='+ Yeni kod satiri ekle', command=self.add_rule).pack(side='left', padx=4)
        tk.Button(controls, text='Son satiri sil', command=self.remove_rule).pack(side='left', padx=4)

        tk.Label(root, text='Ornek: [16(133.6/  0.0) 5.00]  ->  [16(133.6/  0.0) 3.0]',
                 anchor='w').pack(fill='x', padx=16, pady=(2, 0))
        tk.Label(root, text='Yalnizca satir basindaki tam [kod( kaydi degisir. Dosyanin baska yerindeki ayni sayilar etkilenmez.\n'
                            'Bosluklar, koordinatlar ve satir sonlari korunur. Orijinal dosyanin uzerine yazilmaz.',
                 justify='left', fg='#444').pack(anchor='w', padx=16, pady=5)
        tk.Button(root, text='DOSYAYI DUZENLE', command=self.run,
                  font=('Arial', 11, 'bold'), height=2).pack(fill='x', padx=12, pady=6)
        tk.Label(root, textvariable=self.status, justify='left', wraplength=810,
                 fg='#164b25').pack(anchor='w', padx=14, pady=4)

    def on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), 'units')

    def add_rule(self, values=('', '', '')):
        row = tk.Frame(self.rows_frame)
        row.pack(fill='x', padx=4)
        row_vars = []
        for col, val in enumerate(values):
            var = tk.StringVar(value=val)
            tk.Entry(row, textvariable=var, width=22, justify='center').grid(row=0, column=col, padx=3, pady=2, sticky='ew')
            row_vars.append(var)
        self.rule_vars.append((row, row_vars))
        self.canvas.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))
        self.canvas.yview_moveto(1.0)

    def remove_rule(self):
        if not self.rule_vars:
            return
        row, vars_ = self.rule_vars.pop()
        row.destroy()

    def pick_source(self):
        path = filedialog.askopenfilename(title='KCL dosyasi sec',
            filetypes=[('KCL dosyalari', '*.kcl'), ('Tum dosyalar', '*.*')])
        if path:
            self.source.set(path)
            base, ext = os.path.splitext(path)
            self.destination.set(base + '_duzenlenmis' + ext)

    def pick_destination(self):
        path = filedialog.asksaveasfilename(title='Duzenlenmis dosyayi kaydet',
            initialfile=os.path.basename(self.destination.get() or 'duzenlenmis.kcl'),
            defaultextension='.kcl', filetypes=[('KCL dosyalari', '*.kcl'), ('Tum dosyalar', '*.*')])
        if path:
            self.destination.set(path)

    def run(self):
        src, dst = self.source.get().strip(), self.destination.get().strip()
        if not os.path.isfile(src):
            messagebox.showerror('Hata', 'Lutfen gecerli bir KCL kaynak dosyasi secin.')
            return
        if not dst:
            messagebox.showerror('Hata', 'Kayit dosyasini belirtin.')
            return
        if os.path.abspath(src) == os.path.abspath(dst):
            messagebox.showerror('Hata', 'Kaynak dosyanin uzerine yazilamaz. Baska dosya adi secin.')
            return
        rules = []
        try:
            for row, vars_ in self.rule_vars:
                source_code, target_code, value = [v.get().strip() for v in vars_]
                # Son degeri bos olan opsiyonel satirlar henuz kullanilmaz.
                if not source_code and not target_code and not value:
                    continue
                if source_code and target_code and not value:
                    continue
                if not (source_code.isdigit() and target_code.isdigit()):
                    raise ValueError('Kod alanlari yalnizca rakamlardan olusmalidir.')
                if not NUMBER_RE.match(value):
                    raise ValueError('Son deger sayisal olmali. Ornek: 3.0')
                rules.append((source_code, target_code, value))
            if not rules:
                raise ValueError('En az bir duzenleme kurali girin.')
            raw = open(src, 'rb').read()
            original, encoding = decode_file(raw)
            changed, counts = process_text(original, rules)
            with open(dst, 'wb') as f:
                f.write(changed.encode(encoding))
            details = []
            for i, rule in enumerate(rules):
                details.append('[%s( -> [%s( : %d kayit' % (rule[0], rule[1], counts[i]))
            msg = 'Islem tamamlandi.\n\n' + '\n'.join(details) + '\n\nDosya: ' + dst
            self.status.set(msg)
            messagebox.showinfo('Tamamlandi', msg)
        except Exception as exc:
            messagebox.showerror('Hata', str(exc))


if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
