"""Abre a janela de verdade, passa por todas as telas e salva imagens em shots/."""
import os, sys, tempfile, pathlib, subprocess, time
import faulthandler; faulthandler.dump_traceback_later(120, exit=True)  # se travar, mostra onde
os.environ["RIKE_DIR"] = tempfile.mkdtemp()
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import customtkinter as ctk
from rike.app import App, fit_to_screen, set_icon
from rike.pipeline import Caption
from rike.tooltip import Tooltip

SHOTS = ROOT / "shots"; SHOTS.mkdir(exist_ok=True)
if sys.platform == "win32":
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
ctk.deactivate_automatic_dpi_awareness(); ctk.set_appearance_mode("dark")
root = ctk.CTk(); fit_to_screen(root); set_icon(root)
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
    app.config["overlay_x"], app.config["overlay_bottom"] = 300, root.winfo_screenheight() - 60
    app.config["overlay_width"] = 620
    app.show_caption(0, Caption(1, "Mehmet", "Vamos pelo lado direito, eles estão no ponto B agora.", True, .4))
    app.show_caption(0, Caption(2, "Veli", "Espera, estou sem munição.", True, .5))
    app.show_caption(0, Caption(0, "Mehmet", "Mensagem do chat: vou na frente.", True, 0, True))
    shot("1-historico"); o = app.overlay; print("legenda", o.win.winfo_height(), o.win.winfo_reqheight(), o.back.winfo_height(), o.canvas.bbox("all"))
    app.add_person("Um apelido bem comprido de TeamSpeak ~ [TR] ~ Kaptan"); app.set_person_language("Veli", "Espanhol")
    app.reply.insert(0, "rascunho"); app.show_tab("Pessoas"); shot("2-pessoas"); app.show_tab("Ao vivo")
    assert app.reply.get() == "rascunho"; app.reply.delete(0, "end")  # trocar de tela não apaga a resposta
    assert app.config["people_languages"] == {"Veli": "Espanhol"}
    app.set_person_language("Mehmet", "Russo"); app.set_person_language("Mehmet", "Padrão")
    assert app.config["people_languages"] == {"Veli": "Espanhol"}
    app.show_tab("Ajustes"); shot("3-ajustes"); app.show_tab("Legenda"); shot("19-legenda"); app.show_tab("Chat do jogo"); shot("20-chat")
    app.set_look("background_transparency", 50); app.show_tab("Legenda"); app.set_background("#203040"); app.show_tab("Ao vivo")
    app.show_update("9.9", "https://github.com/riqe05/RikeTranslator/releases"); app.show_error(); shot("4-avisos")
    app.close_banner(app.error_banner); app.close_banner(app.update_banner)
    app.running = False
    app.on_key("reply"); shot("5-caixinha"); app.popup.close()
    class Fake:
        def translate(self, text, a, b, engine, final=True): return f"{a}>{b}:{text}"
    app.translator = Fake(); app.show_tab("Ao vivo")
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
    from rike import theme
    picked = []; menu = theme.menu(root, ["Turco", "Russo"], "Turco", picked.append)
    menu._dropdown_callback("Russo"); assert not picked and menu.get() == "Turco"  # sem clique, ignora
    menu.opened = True; menu._dropdown_callback("Russo"); assert picked == ["Russo"]; menu.destroy()
    app.translator = Fake(); app.show_tab("Ao vivo")
    app.reply.focus_force(); app.reply.insert(0, "precisamos de ajuda na ilha"); app.live.refresh()
    app.on_key("reply"); app.popup.entry.insert(0, "precisamos de ajuda na ilha"); app.popup.live.refresh()
    for _ in range(30): root.update(); time.sleep(.05)
    assert app.live.cached("precisamos de ajuda na ilha") == "pt>tr:precisamos de ajuda na ilha"
    assert app.popup.live.box.winfo_ismapped()
    shot("15-ao-vivo"); app.popup.close()
    app.send_reply(); assert root.clipboard_get() == "pt>tr:precisamos de ajuda na ilha"
    assert not app.live.box.winfo_ismapped()
    app.reply.insert(0, "rapido"); app.live.refresh(); app.send_reply()  # Enter antes de a prévia aparecer
    for _ in range(30): root.update(); time.sleep(.05)
    assert root.clipboard_get() == "pt>tr:rapido" and not app.live.box.winfo_ismapped()
    import gc, threading
    from tkinter import font as tkfont
    assert not gc.isenabled()
    for _ in range(300):  # travava quando a limpeza caia dentro da thread
        loop = [tkfont.Font(root, size=9)]; loop.append(loop)
        threading.Thread(target=lambda: [[] for _ in range(3000)], daemon=True).start()
    root.update()
    app.select_area()
    for _ in range(20): root.update(); time.sleep(.05)
    assert app.selector
    shot("16-marcar"); app.selector.finish([10, 20, 400, 300])
    for _ in range(5): root.update(); time.sleep(.05)
    assert app.config["chat_region"] == [10, 20, 400, 300] and app.config["game_chat"]
    from rike.pipeline import Pipeline
    pipe = Pipeline(app.config, app.speakers, app.dictionary, None, Fake(), None, None)
    app.running = True
    for who, msg in (("[SAS] Barba Roja", "vamos a la isla con la flota"), ("[SAS] Mehmet", "yardım")):
        app.show_caption(app.session, pipe.process_game(who, msg))
    shot("17-chat-do-jogo")
    drawn = []; original = app.overlay.show; app.overlay.show = lambda *a: drawn.append(a[2])
    def arrive(text, chat, game):
        app.show_caption(app.session, Caption(9000 + len(app.entries), "Mehmet", text, True, 0.0, chat, game))
        assert app.entries[-1][2] == text  # o histórico recebe sempre
    app.set_game_place("historico")
    arrive("jogo 1", True, True); arrive("ts 1", True, False); arrive("voz 1", False, False)
    app.set_game_place("junto"); app.set("chat_history_only", True)
    arrive("jogo 2", True, True); arrive("ts 2", True, False); arrive("voz 2", False, False)
    assert drawn == ["ts 1", "voz 1", "jogo 2", "voz 2"], drawn
    app.overlay.show = original; app.set("chat_history_only", False)
    # legenda do chat em outro lugar e Ao vivo dividido
    app.show_tab("Chat do jogo"); app.set_game_place("separado"); app.set("chat_region", [0, 0, 400, 300])
    app.overlay.captions.clear()
    arrive("Vou na frente.", False, False); arrive("Mais navios!", True, True)
    assert [c[2] for c in app.overlay.captions.values()] == ["Vou na frente."] and [c[2] for c in app.game_overlay.captions.values()] == ["Mais navios!"]
    shot("21-separado"); assert app.game_overlay.win.winfo_ismapped() and app.overlay.win.winfo_ismapped()
    app.move_game_caption(); assert app.game_overlay.moving and not app.overlay.moving; shot("22-movendo")
    app.config["game_overlay_x"], app.config["game_overlay_bottom"] = 50, 200; app.game_overlay.draw()
    app.move_game_caption(); assert app.notice.cget("text")  # avisa que cobre o chat
    app.config["game_overlay_x"], app.config["game_overlay_bottom"] = 500, 700; app.move_game_caption(); app.move_game_caption(); assert not app.notice.cget("text")
    app.on_key("hide"); assert not app.game_overlay.win.winfo_ismapped() and not app.overlay.win.winfo_ismapped(); app.on_key("hide")
    app.show_tab("Ao vivo"); app.toggle_split(); root.update()
    for n in range(3): arrive(f"Precisamos de ajuda na ilha do norte, tem uma frota chegando {n}", True, True); arrive(f"Estou indo {n}", False, False)
    shot("23-dividido")
    left, right = app.history.text.get("1.0", "end"), app.game_history.text.get("1.0", "end")
    assert "Estou indo 2" in left and "frota" not in left and "frota chegando 2" in right and "Estou indo" not in right
    app.panes.sash_place(0, int(app.panes.winfo_width() * .35), 1); app._keep_line(); assert .33 < app.config["split_ratio"] < .37
    root.geometry("1000x640"); shot("24-dividido-largo"); root.geometry("900x640")
    print("linha", app.panes.sash_coord(0), app.panes.winfo_width(), app.config["split_ratio"], flush=True)
    assert .33 < app.panes.sash_coord(0)[0] / app.panes.winfo_width() < .37
    app.toggle_split(); assert app.history is app.game_history and "frota chegando 2" in app.history.text.get("1.0", "end")
    app.set_game_place("junto"); root.update(); assert not app.game_overlay.win.winfo_ismapped()
    app.running = False
    app.show_tab("Ajustes")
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
    assert c["chat_region"] is None and not c["game_chat"] and not c["chat_history_only"] and c["game_place"] == "junto"
    app.show_tab("Ajustes")
    shot("18-redefinido")
    # modo leve: trocar pede outros modelos no próximo Iniciar
    asked = []; app.load_models = lambda then: asked.append(app.config["light_mode"]); app.translator = Fake()
    app.start = lambda: asked.append("start")
    app.set("light_mode", True); app.toggle(); app.set("light_mode", False); app.toggle()
    assert asked == [True, "start"], asked
    del app.load_models, app.start
    for _ in range(250): app._write("12:00", "Mehmet", "x", "")
    tip = Tooltip(app.start_button, lambda: "Balão"); tip.show(); root.update(); assert tip.win.winfo_ismapped(); tip.hide()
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
