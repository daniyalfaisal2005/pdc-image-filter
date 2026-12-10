"""Tkinter frontend. Worker owns subprocesses; all widget updates stay on Tk's thread."""
import csv
import datetime
import json
import queue
import subprocess
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageOps, ImageTk
if __package__:
    from .theme import apply_theme
else:
    from theme import apply_theme

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from common import ROOT, ENGINE, LANCZOS, engine_args, image_files
from benchmark_workbook import BENCHMARK_CONFIGS, save_benchmark

class App:
    def __init__(self, root):
        self.root = root
        root.title('PDC • Parallel Image Filtering')
        root.geometry('1210x820'); root.minsize(960, 720)
        apply_theme(root)
        self.events = queue.Queue(); self.stop = threading.Event()
        self.busy = False; self.closing = False; self.files = []; self.worker = None
        self.filter = tk.StringVar(value='blur'); self.mode = tk.StringVar(value='parallel')
        self.blur_size = tk.StringVar(value='7×7')
        self.threads = tk.StringVar(value='4'); self.output = tk.StringVar(value=str(ROOT / 'outputs'))
        self.status = tk.StringVar(value='Select an image or folder to begin.')
        self.selection = tk.StringVar(value='No input selected')
        self.controls = []
        self.image_timings = {}
        outer = ttk.Frame(root, padding=(22, 16))
        outer.pack(fill='both', expand=True)
        outer.columnconfigure(1, weight=1)
        outer.rowconfigure(1, weight=1)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, columnspan=2, sticky='ew', pady=(0, 13))
        ttk.Label(header, text='Parallel Image Filtering', style='Title.TLabel').pack(anchor='w')

        sidebar = ttk.Frame(outer, style='Panel.TFrame', padding=14)
        sidebar.grid(row=1, column=0, sticky='ns', padx=(0, 14))
        ttk.Label(sidebar, text='Input', style='Section.TLabel').pack(anchor='w')
        bar = ttk.Frame(sidebar, style='Content.TFrame')
        bar.pack(fill='x', pady=(7, 4))
        self.button(bar, 'Select image', self.choose_image).pack(side='left', fill='x', expand=True)
        self.button(bar, 'Select folder', self.choose_folder).pack(side='left', fill='x', expand=True, padx=(6, 0))
        ttk.Label(sidebar, textvariable=self.selection, style='Muted.TLabel',
                  wraplength=222).pack(anchor='w', pady=(2, 10))
        ttk.Separator(sidebar).pack(fill='x', pady=(0, 10))
        ttk.Label(sidebar, text='Filter settings', style='Section.TLabel').pack(anchor='w')
        options = ttk.Frame(sidebar, style='Content.TFrame')
        options.pack(fill='x', pady=(5, 10))
        options.columnconfigure(1, weight=1)
        settings = [('Filter', self.filter, ('blur', 'sharpen', 'edge')),
                    ('Blur size', self.blur_size, ('3×3', '5×5', '7×7', '9×9')),
                    ('Mode', self.mode, ('sequential', 'parallel')),
                    ('Threads', self.threads, ('1', '2', '4'))]
        for row, (label, variable, values) in enumerate(settings):
            caption = ttk.Label(options, text=label, style='Muted.TLabel')
            caption.grid(row=row, column=0, sticky='w', padx=(0, 10), pady=3)
            box = ttk.Combobox(options, textvariable=variable, values=values, state='readonly', width=11)
            box.grid(row=row, column=1, sticky='ew', pady=3)
            self.controls.append(box)
            if variable is self.blur_size:
                self.blur_controls = (caption, box)
            if variable is self.threads:
                self.thread_box = box
        self.filter.trace_add('write', self.update_blur_control)
        self.filter.trace_add('write', self.refresh_timings)
        self.blur_size.trace_add('write', self.refresh_timings)
        self.mode.trace_add('write', lambda *_: self.update_thread_control())

        ttk.Label(sidebar, text='Save in', style='Muted.TLabel').pack(anchor='w')
        output_bar = ttk.Frame(sidebar, style='Content.TFrame')
        output_bar.pack(fill='x', pady=(4, 13))
        entry = ttk.Entry(output_bar, textvariable=self.output, width=15)
        entry.pack(side='left', fill='x', expand=True)
        entry.xview_moveto(1)
        self.controls.append(entry)
        self.button(output_bar, 'Browse', self.choose_output).pack(side='left', padx=(6, 0))

        actions = ttk.Frame(sidebar, style='Content.TFrame')
        actions.pack(fill='x')
        self.button(actions, 'Run filter', self.start, style='Primary.TButton').pack(fill='x')
        self.benchmark_button = self.button(actions, 'Benchmark', lambda: self.start(benchmark=True))
        self.benchmark_button.pack(fill='x', pady=(6, 0))
        self.benchmark_button.state(['disabled'])
        self.cancel_button = ttk.Button(actions, text='Cancel', command=self.cancel, state='disabled')
        self.cancel_button.pack(fill='x', pady=(6, 0))

        workspace = ttk.Frame(outer)
        workspace.grid(row=1, column=1, sticky='nsew')
        workspace.columnconfigure(0, weight=1)
        workspace.rowconfigure(0, weight=1)
        previews = ttk.Frame(workspace)
        previews.grid(row=0, column=0, sticky='nsew')
        previews.columnconfigure((0, 1), weight=1, uniform='preview')
        previews.rowconfigure(0, weight=1)
        self.preview_labels = []
        self.preview_images = [None, None]
        self.preview_jobs = [None, None]
        for col, (title, hint) in enumerate((('Original', 'Select an image or folder'),
                                             ('Filtered', 'Run a filter to see the result'))):
            panel = ttk.Frame(previews, style='Panel.TFrame', padding=10)
            panel.grid(row=0, column=col, sticky='nsew', padx=(0, 6) if col == 0 else (6, 0))
            panel.columnconfigure(0, weight=1)
            panel.rowconfigure(1, weight=1)
            panel.grid_propagate(False)
            ttk.Label(panel, text=title, style='Section.TLabel').grid(row=0, column=0, sticky='w', pady=(0, 8))
            label = ttk.Label(panel, text=hint, anchor='center', style='Preview.TLabel')
            label.grid(row=1, column=0, sticky='nsew')
            label.bind('<Configure>', lambda event, index=col: self.schedule_preview(index))
            self.preview_labels.append(label)

        self.timing_frame = ttk.Frame(workspace, style='Panel.TFrame', padding=(10, 8))
        self.timing_frame.grid(row=1, column=0, sticky='ew', pady=(12, 0))
        self.timing_frame.grid_remove()
        ttk.Label(self.timing_frame, text='Single-image timings', style='Section.TLabel').pack(anchor='w', pady=(0, 6))
        self.timing_table = ttk.Treeview(self.timing_frame,
                                        columns=('mode', 'threads', 'time', 'speedup'),
                                        show='headings', height=4, selectmode='none')
        for column, title, width in [('mode', 'Mode', 100), ('threads', 'Threads', 65),
                                     ('time', 'Filtering time (s)', 135), ('speedup', 'Speedup vs. serial', 140)]:
            self.timing_table.heading(column, text=title, anchor='w' if column == 'mode' else 'center')
            self.timing_table.column(column, width=width, minwidth=width, anchor='w' if column == 'mode' else 'center')
        self.timing_table.tag_configure('alternate', background='#19263A')
        self.timing_table.pack(fill='x')

        footer = ttk.Frame(outer)
        footer.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        self.progress = ttk.Progressbar(footer, mode='determinate')
        self.progress.pack(fill='x')
        self.status_label = ttk.Label(footer, textvariable=self.status, style='Status.TLabel', wraplength=900)
        self.status_label.pack(anchor='w', pady=(6, 0))
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(80, self.poll)

    def button(self, parent, title, command, *, style='TButton'):
        button = ttk.Button(parent, text=title, command=command, style=style)
        self.controls.append(button)
        return button

    def update_blur_control(self, *_):
        for widget in self.blur_controls:
            if self.filter.get() == 'blur':
                widget.grid()
            else:
                widget.grid_remove()

    def update_thread_control(self):
        self.thread_box.configure(state='disabled' if self.busy or self.mode.get() == 'sequential' else 'readonly')

    def preview(self, path, index):
        with Image.open(path) as image:
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((1600, 1100), LANCZOS)
        self.preview_images[index] = image
        self.draw_preview(index)

    def schedule_preview(self, index):
        if self.preview_images[index] is None:
            return
        if self.preview_jobs[index] is not None:
            self.root.after_cancel(self.preview_jobs[index])
        self.preview_jobs[index] = self.root.after(45, self.draw_preview, index)

    def draw_preview(self, index):
        if self.preview_jobs[index] is not None:
            self.root.after_cancel(self.preview_jobs[index])
            self.preview_jobs[index] = None
        image = self.preview_images[index]
        label = self.preview_labels[index]
        if image is None or min(label.winfo_width(), label.winfo_height()) < 2:
            return
        thumbnail = image.copy()
        thumbnail.thumbnail((label.winfo_width(), label.winfo_height()), LANCZOS)
        photo = ImageTk.PhotoImage(thumbnail)
        label.configure(image=photo, text='')
        label.image = photo

    def select(self, files):
        if not files:
            messagebox.showerror('No images', 'No PNG, JPEG, BMP or PNM images were found.'); return
        try:
            self.preview(files[0], 0)
        except Exception as error:
            messagebox.showerror('Preview failed', str(error)); return
        self.files = files
        self.update_benchmark_control()
        self.image_timings.clear()
        if len(files) == 1:
            self.timing_frame.grid()
        else:
            self.timing_frame.grid_remove()
        self.refresh_timings()
        self.selection.set(files[0].name if len(files) == 1 else f'{len(files)} images selected')
        self.preview_images[1] = None
        self.preview_labels[1].configure(image='', text='Run a filter to see the result')
        self.preview_labels[1].image = None

    def choose_image(self):
        path = filedialog.askopenfilename(initialdir=ROOT / 'data', filetypes=[('Images', '*.png *.jpg *.jpeg *.bmp *.ppm *.pgm')])
        if path: self.select([Path(path)])

    def choose_folder(self):
        folder = filedialog.askdirectory(initialdir=ROOT / 'data')
        if folder:
            try: self.select(image_files(folder))
            except OSError as error: messagebox.showerror('Folder error', str(error))

    def choose_output(self):
        folder = filedialog.askdirectory(initialdir=ROOT)
        if folder: self.output.set(folder)

    def set_busy(self, value):
        self.busy = value
        for control in self.controls:
            control.configure(state='disabled' if value else 'readonly' if isinstance(control, ttk.Combobox) else 'normal')
        self.cancel_button.configure(state='normal' if value else 'disabled')
        self.update_thread_control()
        self.update_benchmark_control()

    def update_benchmark_control(self):
        self.benchmark_button.configure(state='normal' if len(self.files) == 1 and not self.busy else 'disabled')

    def start(self, *, benchmark=False):
        if not self.files:
            messagebox.showerror('Input required', 'Select an image or folder first.'); return
        if benchmark and len(self.files) != 1:
            messagebox.showerror('One image required', 'Select one image to benchmark.'); return
        if not ENGINE.is_file():
            messagebox.showerror('Engine not built', 'Run make in the project folder first.'); return
        if not self.output.get().strip():
            messagebox.showerror('Output required', 'Choose an output folder.'); return
        prefix = 'benchmark' if benchmark else 'run'
        run_dir = Path(self.output.get()).expanduser() / datetime.datetime.now().strftime(f'{prefix}-%Y%m%d-%H%M%S-%f')
        try: run_dir.mkdir(parents=True, exist_ok=False)
        except OSError as error:
            messagebox.showerror('Output error', str(error)); return
        filter_name = self.filter.get()
        blur_size = self.selected_blur_size()
        config = (self.files.copy(), run_dir, filter_name, self.mode.get(), int(self.threads.get()), blur_size)
        self.stop.clear()
        self.set_busy(True)
        self.progress.configure(maximum=len(self.files), value=0)
        self.status.set('Processing…')
        comparison = self.image_timings.get((filter_name, blur_size), {}).copy() if benchmark else None
        self.worker = threading.Thread(target=self.process, args=config,
                                       kwargs={'comparison': comparison}, daemon=True)
        self.worker.start()

    def selected_blur_size(self):
        if self.filter.get() == 'blur':
            return int(self.blur_size.get().split('×')[0])
        return None

    def refresh_timings(self, *_):
        settings = (self.filter.get(), self.selected_blur_size())
        times = self.image_timings.get(settings, {})
        baseline = times.get(('sequential', 1))
        for item in self.timing_table.get_children():
            self.timing_table.delete(item)
        for index, (mode, threads) in enumerate(BENCHMARK_CONFIGS):
            seconds = times.get((mode, threads))
            time_text = f'{seconds:.6f}' if seconds is not None else '—'
            if seconds is None:
                speedup = '—'
            elif not baseline:
                speedup = 'Run serial first'
            else:
                speedup = f'{baseline/seconds:.2f}×' if seconds > 0 else '—'
            self.timing_table.insert('', 'end', values=('Serial' if mode == 'sequential' else 'OpenMP',
                                                        threads, time_text, speedup),
                                     tags=('alternate',) if index % 2 else ())

    def process(self, files, run_dir, filter_name, mode, threads, blur_size, *, comparison=None):
        process = None
        workbook = None
        try:
            output_suffix = f'blur_{blur_size}x{blur_size}' if blur_size else filter_name
            fields = ['input', 'output', 'filter', 'blur_size', 'mode', 'width', 'height', 'requested_threads',
                      'actual_threads', 'passes', 'filter_seconds', 'checksum', 'status']
            total = 0.0
            with (run_dir / 'timings.csv').open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                for index, source in enumerate(files, 1):
                    if self.stop.is_set():
                        break
                    target = run_dir / f'{index:03d}_{source.stem}_{output_suffix}.png'
                    command = engine_args(source, filter_name, mode, threads, output=target, blur_size=blur_size)
                    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    while True:
                        try:
                            stdout, stderr = process.communicate(timeout=.1)
                            break
                        except subprocess.TimeoutExpired:
                            if self.stop.is_set():
                                process.terminate()
                                try:
                                    process.communicate(timeout=2)
                                except subprocess.TimeoutExpired:
                                    process.kill()
                                    process.communicate()
                                break
                    if self.stop.is_set():
                        break
                    if process.returncode:
                        raise RuntimeError(f'{source.name}: {stderr.strip()}')
                    result = json.loads(stdout)
                    total += result['filter_seconds']
                    writer.writerow(dict(input=str(source), output=str(target), **result))
                    stream.flush()
                    # Wait for the UI to consume the image before starting the next.
                    acknowledged = threading.Event()
                    self.events.put(('image', (source, target, index, len(files), total, result, acknowledged)))
                    while not acknowledged.wait(.1):
                        if self.stop.is_set():
                            break
                    if comparison is not None and not self.stop.is_set():
                        comparison[result['mode'], result['actual_threads']] = result['filter_seconds']
                        workbook = run_dir / 'benchmark.xlsx'
                        save_benchmark(workbook, source.name, filter_name, blur_size, comparison)
                outcome = 'Cancelled' if self.stop.is_set() else 'Complete'
                destination = f'Excel: {workbook}' if workbook else f'Files: {run_dir}'
                self.events.put(('done', f'{outcome}. Filtering total: {total:.4f} s. {destination}'))
        except Exception as error:
            self.events.put(('error', str(error)))
        finally:
            if process is not None and process.poll() is None:
                process.kill()
                process.communicate()

    def poll(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == 'image':
                    source, target, index, count, total, result, acknowledged = payload
                    if count == 1:
                        settings = result['filter'], result.get('blur_size')
                        config = result['mode'], result['actual_threads']
                        self.image_timings.setdefault(settings, {})[config] = result['filter_seconds']
                        self.refresh_timings()
                    try:
                        self.preview(source, 0); self.preview(target, 1)
                        self.progress.configure(value=index)
                        self.status.set(f'{index}/{count}: {source.name} | Filtering total: {total:.4f} s')
                    except Exception as error:
                        self.status.set(f'Output saved; preview unavailable: {error}')
                    finally: acknowledged.set()
                elif kind == 'done': self.set_busy(False); self.status.set(payload)
                elif kind == 'error':
                    self.set_busy(False); self.status.set('Stopped after an error; completed outputs remain saved.')
                    if not self.closing: messagebox.showerror('Processing failed', payload)
        except queue.Empty: pass
        if self.closing and (self.worker is None or not self.worker.is_alive()):
            self.root.destroy(); return
        self.root.after(80, self.poll)

    def cancel(self):
        self.stop.set(); self.status.set('Cancelling…')

    def close(self):
        self.closing = True; self.stop.set()
        if not self.busy and (self.worker is None or not self.worker.is_alive()): self.root.destroy()

if __name__ == '__main__':
    window = tk.Tk(); App(window); window.mainloop()
