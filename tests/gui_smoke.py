"""Real Tk event-loop integration smoke test, runnable with xvfb-run on Linux."""
import sys
import tempfile
import time
from pathlib import Path
import tkinter as tk
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gui'))
from app import App, ROOT

def main():
    with tempfile.TemporaryDirectory() as tmp:
        window=tk.Tk(); app=App(window)
        app.output.set(tmp)
        app.select(sorted((ROOT/'data'/'demo').glob('*.png')))
        assert len(app.files)==3
        app.filter.set('edge'); app.start()
        deadline=time.monotonic()+60
        while app.busy and time.monotonic()<deadline:
            window.update(); time.sleep(.02)
        assert not app.busy,'GUI job did not finish'
        assert app.status.get().startswith('Complete'),app.status.get()
        assert len(list(Path(tmp).glob('*/*.png')))==3
        assert len(list(Path(tmp).glob('*/timings.csv')))==1
        # A second run must work without recreating the window.
        app.mode.set('sequential'); app.filter.set('blur'); app.start()
        deadline=time.monotonic()+60
        while app.busy and time.monotonic()<deadline:
            window.update(); time.sleep(.02)
        assert app.status.get().startswith('Complete'),app.status.get()
        assert len(list(Path(tmp).glob('*/*.png')))==6
        window.destroy()
    print('GUI smoke passed: actual Tk widgets, batch jobs, previews and repeated runs.')

if __name__=='__main__':main()
