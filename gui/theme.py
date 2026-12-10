"""Dark desktop palette and widget styles for the filtering workspace."""
from tkinter import ttk

BACKGROUND = '#0D1421'
PANEL = '#151F30'
SURFACE = '#101928'
BORDER = '#2B3C54'
TEXT = '#EEF4FB'
MUTED = '#A6B7CC'
ACCENT = '#63E3C8'


def apply_theme(root):
    root.configure(background=BACKGROUND)
    style = ttk.Style(root)
    style.theme_use('clam')

    style.configure('.', font=('TkDefaultFont', 10), background=BACKGROUND, foreground=TEXT)
    style.configure('Panel.TFrame', background=PANEL, bordercolor=BORDER,
                    borderwidth=1, relief='solid')
    style.configure('Content.TFrame', background=PANEL)
    style.configure('Panel.TLabel', background=PANEL, foreground=TEXT)
    style.configure('Muted.TLabel', background=PANEL, foreground=MUTED)
    style.configure('Title.TLabel', font=('TkDefaultFont', 24, 'bold'))
    style.configure('Section.TLabel', background=PANEL, font=('TkDefaultFont', 12, 'bold'))
    style.configure('Status.TLabel', foreground=MUTED)
    style.configure('Preview.TLabel', background=SURFACE, foreground=MUTED,
                    borderwidth=0, padding=0)
    style.configure('TSeparator', background=BORDER)

    style.configure('TButton', background='#22334B', foreground=TEXT, bordercolor=BORDER,
                    lightcolor='#22334B', darkcolor='#22334B', padding=(10, 7),
                    focusthickness=1, focuscolor=ACCENT)
    style.map('TButton', background=[('disabled', '#1B2638'), ('pressed', '#314963'), ('active', '#2A415C')],
              foreground=[('disabled', '#77889F')])
    style.configure('Primary.TButton', background=ACCENT, foreground='#09251F',
                    bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT,
                    font=('TkDefaultFont', 10, 'bold'), focuscolor='#09251F')
    style.map('Primary.TButton', background=[('disabled', '#1B2638'), ('pressed', '#47BFA9'), ('active', '#8DEDE0')],
              foreground=[('disabled', '#77889F')])

    for name in ('TEntry', 'TCombobox'):
        style.configure(name, foreground=TEXT, fieldbackground=SURFACE, background='#22334B',
                        bordercolor=BORDER, lightcolor=SURFACE, darkcolor=SURFACE,
                        arrowcolor=TEXT, insertcolor=TEXT, padding=(7, 5))
        style.map(name, fieldbackground=[('disabled', PANEL), ('readonly', SURFACE)],
                  foreground=[('disabled', '#77889F'), ('readonly', TEXT)],
                  bordercolor=[('focus', ACCENT)])
    root.option_add('*TCombobox*Listbox.background', SURFACE)
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', '#244C57')
    root.option_add('*TCombobox*Listbox.selectForeground', TEXT)

    style.configure('Treeview', background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                    borderwidth=0, rowheight=28)
    style.map('Treeview', background=[('selected', '#244C57')], foreground=[('selected', TEXT)])
    style.configure('Treeview.Heading', background='#22334B', foreground=TEXT,
                    bordercolor='#22334B', padding=(8, 6), font=('TkDefaultFont', 9, 'bold'))
    style.map('Treeview.Heading', background=[('active', '#22334B')])
    style.configure('Horizontal.TProgressbar', background=ACCENT, troughcolor=SURFACE,
                    bordercolor=SURFACE, lightcolor=ACCENT, darkcolor=ACCENT, thickness=5)
