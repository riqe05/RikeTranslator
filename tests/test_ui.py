"""Abre a janela de verdade, passa por todas as telas e salva imagens em shots/."""
import os, sys, tempfile, pathlib, subprocess, time
os.environ["RIKE_DIR"] = tempfile.mkdtemp()
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import customtkinter as ctk
from rike.app import App, fit_to_screen
from rike.pipeline import Caption

SHOTS = ROOT / "shots"; SHOTS.mkdir(exist_ok=True)
if sys.platform == "win32":
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
ctk.deactivate_automatic_dpi_awareness(); ctk.set_appearance_mode("dark")
root = ctk.CTk(); fit_to_screen(root)
errors = []
root.report_callback_exception = lambda kind, value, tb: errors.append(repr(value))
app = App(root)

def shot(name):
    for _ in range(12):
        root.update(); time.sleep(.05)
    if sys.platform == "win32":
        from PIL import ImageGrab
        ImageGrab.grab().save(SHOTS / f"{name}.png")
    else:
        subprocess.run(["import", "-window", "root", str(SHOTS / f"{name}.png")], check=True)

def steps():
    root.geometry("+0+0")
    for name in ("Mehmet", "Veli"): app.add_person(name)
    app.running = True; app.set_listening(True); app.set_status("Ouvindo o TeamSpeak. Atraso: 0.5 s")
    app.config["overlay_x"], app.config["overlay_bottom"] = 660, 420
    app.config["overlay_width"] = 620
    app.show_caption(0, Caption(1, "Mehmet", "Vamos pelo lado direito, eles estão no ponto B agora.", True, .4))
    app.show_caption(0, Caption(2, "Veli", "Espera, estou sem munição.", True, .5))
    app.show_caption(0, Caption(0, "Mehmet", "Mensagem do chat: vou na frente.", True, 0, True))
    shot("1-historico"); o = app.overlay; print("legenda", o.win.winfo_height(), o.win.winfo_reqheight(), o.back.winfo_height(), o.canvas.bbox("all"))
    app.show_tab("Pessoas"); shot("2-pessoas")
    app.show_tab("Ajustes"); shot("3-ajustes")
    app.set_look("background_transparency", 50); app.set_background("#203040")
    app.show_update("2.1", "https://github.com/riqe05/RikeTranslator/releases"); app.show_error(); shot("4-avisos")
    app.close_banner(app.error_banner); app.close_banner(app.update_banner)
    app.running = False
    app.on_key("reply"); shot("5-caixinha"); app.popup.close()
    class Fake:
        def translate(self, text, a, b, engine): return f"{a}>{b}:{text}"
    app.translator = Fake(); app.show_tab("Histórico")
    app.reply.insert(0, "vou pelo meio"); app.send_reply()
    for _ in range(20): root.update(); time.sleep(.05)
    assert root.clipboard_get() == "pt>tr:vou pelo meio", root.clipboard_get()
    shot("6-copiado")
    app.on_key("reply"); app.popup.entry.insert(0, "boa"); app.popup.send()
    for _ in range(40): root.update(); time.sleep(.05)
    assert app.popup.win is None and root.clipboard_get() == "pt>tr:boa"
    app.open_wizard(); app.wizard.win.geometry("+250+0"); shot("7-assistente-1")
    for n in (8, 9, 10, 11):
        app.wizard.forward(); shot(f"{n}-assistente-{n - 6}")
    app.wizard.caption_arrived(); app.wizard.forward()
    assert app.config["wizard_done"] and app.wizard is None
    from rike import app as app_module
    app.show_tab("Ajustes"); app.set("api_key", "CHAVE"); app.set("font_size", 25); app.set("language", "Russo")
    app.people["Veli"].set(True); app._save_ignored()
    app_module.messagebox.askyesno = lambda *a, **k: False
    app.reset_settings()
    assert app.config["font_size"] == 25
    app_module.messagebox.askyesno = lambda *a, **k: True
    app.reset_settings()
    for _ in range(10): root.update(); time.sleep(.05)
    c = app.config
    assert (c["font_size"], c["language"], c["ignored"], c["api_key"], c["wizard_done"]) == (17, "Turco", [], "CHAVE", True)
    assert app.reply_language == "Turco" and not app.people["Veli"].get()
    [w for w in app.pages.winfo_children()[0].winfo_children() if w.winfo_class() == "Canvas"][0].yview_moveto(1); shot("15-redefinido")
    app.set_ui_language("en")
    for _ in range(10): root.update(); time.sleep(.05)
    shot("12-english"); app.show_tab("Ajustes"); shot("13-english-settings")
    app.open_wizard(); app.wizard.win.geometry("+260+0"); app.wizard.forward(); app.wizard.forward(); shot("14-english-wizard"); app.wizard.close()
    app.config["tray"] = True; app.apply_tray()
    print("bandeja", "ok" if app.tray else "indisponivel", flush=True)
    if sys.platform == "win32":
        assert app.tray
        app.set_listening(False); app.on_close(); root.update()
        assert root.state() == "withdrawn"; app.on_tray("open"); root.update(); assert root.state() == "normal"
        from rike.hotkeys import Listener
        listener = Listener(lambda a: None); listener.start(); listener.set_enabled("reply", False); listener.set_enabled("reply", True)
        assert listener.ready.is_set()
    app.close()

def run():
    try:
        steps()
    except Exception:
        import traceback; errors.append(traceback.format_exc()); root.destroy()

root.after(600, run); root.mainloop()
print("erros:", errors, flush=True)
os._exit(1 if errors else 0)
