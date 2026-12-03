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

        area = tk.Frame(box)
        area.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(area, highlightthickness=0)
        scrollbar = tk.Scrollbar(area, orient='vertical', command=self.canvas.yview)
        self.rows_frame = tk.Frame(self.canvas)

        self.rows_frame.bind(
            '<Configure>',
            lambda event: self.canvas.configure(scrollregion=self.canvas.bbox('all'))
        )
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.rows_frame, anchor='nw'
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.bind(
            '<Configure>',
            lambda event: self.canvas.itemconfigure(self.canvas_window, width=event.width)
        )
        self.canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # Fare tekerlegi ile kural listesinde kaydirma.
        self.canvas.bind_all('<MouseWheel>', self._on_mousewheel)

        controls = tk.Frame(box)
        controls.pack(fill='x', pady=(6, 2))
        tk.Button(controls, text='+ Kural ekle', command=self.add_rule).pack(side='left')
        tk.Button(controls, text='Tum kurallari temizle', command=self.clear_rules).pack(side='left', padx=8)

        bottom = tk.Frame(root)
        bottom.pack(fill='x', padx=12, pady=8)
        tk.Button(
            bottom, text='DOSYAYI DUZENLE VE KAYDET',
            font=('Arial', 10, 'bold'), command=self.run
        ).pack(fill='x', ipady=7)

        tk.Label(
            root, textvariable=self.status, anchor='w',
            relief='sunken', padx=6, pady=5
        ).pack(fill='x', side='bottom')

        self.add_rule()

    def _on_mousewheel(self, event):
        if self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), 'units')

    def add_rule(self, source='', target='', value=''):
        row = tk.Frame(self.rows_frame)
        row.pack(fill='x', pady=2)

        source_var = tk.StringVar(value=source)
        target_var = tk.StringVar(value=target)
        value_var = tk.StringVar(value=value)

        tk.Entry(row, textvariable=source_var, width=24).grid(row=0, column=0, padx=3, sticky='ew')
        tk.Entry(row, textvariable=target_var, width=24).grid(row=0, column=1, padx=3, sticky='ew')
        tk.Entry(row, textvariable=value_var, width=24).grid(row=0, column=2, padx=3, sticky='ew')

        record = {
            'frame': row,
            'source': source_var,
            'target': target_var,
            'value': value_var
        }
        tk.Button(row, text='Sil', command=lambda item=record: self.remove_rule(item)).grid(row=0, column=3, padx=3)
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        row.columnconfigure(2, weight=1)
        self.rule_rows.append(record)
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)

    def remove_rule(self, record):
        if record in self.rule_rows:
            record['frame'].destroy()
            self.rule_rows.remove(record)

    def clear_rules(self):
        for record in self.rule_rows[:]:
            self.remove_rule(record)
        self.add_rule()

    def pick_source(self):
        path = filedialog.askopenfilename(
            title='Duzenlenecek KCL dosyasini secin',
            filetypes=[('KCL ve metin dosyalari', '*.kcl *.txt'), ('Tum dosyalar', '*.*')]
        )
        if path:
            self.source.set(path)
            if not self.destination.get().strip():
                base, ext = os.path.splitext(path)
                self.destination.set(base + '_duzenlenmis' + (ext or '.kcl'))

    def pick_destination(self):
        initial = self.destination.get().strip()
        if not initial and self.source.get().strip():
            base, ext = os.path.splitext(self.source.get().strip())
            initial = base + '_duzenlenmis' + (ext or '.kcl')

        path = filedialog.asksaveasfilename(
            title='Duzenlenmis dosyayi kaydet',
            initialfile=os.path.basename(initial) if initial else 'duzenlenmis.kcl',
            defaultextension='.kcl',
            filetypes=[('KCL dosyalari', '*.kcl'), ('Tum dosyalar', '*.*')]
        )
        if path:
            self.destination.set(path)

    def collect_rules(self):
        rules = []
        seen = set()

        for number, record in enumerate(self.rule_rows, 1):
            source = record['source'].get().strip()
            target = record['target'].get().strip()
            value = record['value'].get().strip()

            if not source and not target and not value:
                continue
            if not source or not target or not value:
                raise ValueError(
                    '{}. kural eksik. Bulunacak kod, yazilacak kod ve yeni deger alanlarini doldurun.'.format(number)
                )
            if not source.isdigit() or not target.isdigit():
                raise ValueError(
                    '{}. kuraldaki kod alanlari sadece rakamlardan olusmalidir.'.format(number)
