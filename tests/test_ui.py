"""Abre a janela de verdade, passa por todas as telas e salva imagens em shots/."""
import os, sys, tempfile, pathlib, subprocess, time
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)  # se travar, mostra onde
os.environ["RIKE_DIR"] = tempfile.mkdtemp()
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import customtkinter as ctk
from rike.app import App, fit_to_screen, set_icon
from rike.pipeline import Caption
from rike.tooltip import Tooltip
from rike.history import Line
from types import SimpleNamespace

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
    app.running = True; app.set_listening(True); app.set_status("Ouvindo · atraso 0.5 s"); app.set_names("Conectado"); app.set_state("game", "Lendo · última 19:11", "on")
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
    app.show_tab("Ajustes"); shot("3-ajustes"); app.show_tab("Legenda"); shot("19-legenda"); assert app.sample.image
    # prévia da legenda muda na hora, sem jogar um exemplo por cima da tela
    app.overlay.clear(); before = app.sample.image; app.set_look("font_size", 22); assert app.sample.image is not before and not app.overlay.win.winfo_ismapped(); app.set_look("font_size", 17)
    # os dois botões de mover; o do jogo separa as legendas sozinho
    app.move_buttons["voice"].invoke(); assert app.overlay.moving and app.move_buttons["voice"].cget("text") == "Fixar aqui"; app.on_key("move"); assert not app.overlay.moving and app.move_buttons["voice"].cget("text") == "Mover legenda do TS3"
    app.move_buttons["game"].invoke(); assert app.game_overlay.moving and app.config["game_place"] == "separado"; app.move_buttons["game"].invoke(); assert not app.game_overlay.moving; app.set_game_place("junto")
    for group in ("Atalhos", "Chat", "Ajuda", "Geral"): app.show_settings(group); app.show_tab("Ajustes"); shot({"Atalhos": "33-aba-atalhos", "Chat": "34-aba-chat", "Ajuda": "35-aba-ajuda", "Geral": "3-ajustes"}[group]); assert app.settings_tab == group; app.show_tab("Chat do jogo"); shot("20-chat")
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
    assert app.selector; from rike.app import NICKS; NICKS.write_text("{}", encoding="utf-8")
    shot("16-marcar"); app.selector.finish([10, 20, 400, 300])
    for _ in range(5): root.update(); time.sleep(.05)
    assert app.config["chat_region"] == [10, 20, 400, 300] and app.config["game_chat"] and not NICKS.exists()
    for _ in range(400):  # a conferência da área roda sozinha, com o leitor de verdade
        root.update(); time.sleep(.05)
        if not app.checking: break
    assert not app.checking and "messages" in app.area_report, app.area_report; print("área:", app.area_report, flush=True)
    app.show_tab("Chat do jogo"); app.area_report = {"messages": [("[SAS] Kaptan", "gemi lazım, adaya gelin"), ("Ana", "we need more ships here")], "left": True, "right": False, "rows": 5, "numbered": True}
    app.show_tab("Chat do jogo"); shot("36-area"); from rike.pages import area_findings
    assert [good for _t, good in area_findings(app.area_report)] == [True, False, False] and area_findings({"messages": [1], "left": 0, "right": 0, "rows": 20, "numbered": True})[-1][1]
    assert not area_findings({"messages": []})[0][1] and not area_findings({"messages": [1], "numbered": False})[0][1] and not area_findings({"failed": True})[0][1]; app.area_report = None
    from rike.pipeline import Pipeline
    pipe = Pipeline(app.config, app.speakers, app.dictionary, None, Fake(), None, None)
    app.running = True
    for who, msg in (("[SAS] Barba Roja", "vamos a la isla con la flota"), ("[SAS] Mehmet", "yardım")):
        app.show_caption(app.session, pipe.process_game(who, msg))
    shot("17-chat-do-jogo")
    drawn = []; original = app.overlay.show; app.overlay.show = lambda *a: drawn.append(a[2])
    def arrive(text, chat, game):
        app.show_caption(app.session, Caption(9000 + len(app.entries), "Mehmet", text, True, 0.0, chat, game))
        assert app.entries[-1].text == text  # o histórico recebe sempre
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
    app.move_caption("game"); assert app.game_overlay.moving and not app.overlay.moving; shot("22-movendo")
    app.config["game_overlay_x"], app.config["game_overlay_bottom"] = 50, 200; app.game_overlay.draw()
    app.move_caption("game"); assert app.notice.cget("text")  # avisa que cobre o chat
    app.config["game_overlay_x"], app.config["game_overlay_bottom"] = 500, 700; app.move_caption("game"); app.move_caption("game"); assert not app.notice.cget("text")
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
    # chat geral do servidor
    app.show_caption(app.session, Caption(0, "Ana", "Alguém para a ilha?", True, 0, True, False, "Adaya gelen var mı?", "tr", "offline", general=True))
    assert app.entries[-1].icon == "✉ [Geral]" and app.entries[-1].name == "Ana" and "✉ [Geral] Ana" in app.history.text.get("1.0", "end") if app.tab == "Ao vivo" else True
    app.show_caption(app.session, Caption(0, "Mehmet", "Venha para o canal.", True, 0, True, False, "kanala gel", "tr", "offline", notice=True))
    assert app.entries[-1].icon == "✉ [Poke]" and app.entries[-1].marked
    app.show_tab("Ao vivo"); shot("30-geral")
    sent = []; app.pipeline = SimpleNamespace(push_chat=lambda *a: sent.append(a)); keep_running, app.running = app.running, True
    for on in (True, False): app.config["chat_general"] = on; app.on_chat(app.session, "Ana", "x", True); app.on_chat(app.session, "Ana", "y", False)
    assert sent == [("Ana", "x", True, False), ("Ana", "y", False, False), ("Ana", "y", False, False)], sent; app.config["chat_general"] = True; app.running = keep_running; app.pipeline = None
    # um timer de janela fechada não pode chamar a função de outra
    import tkinter
    names = {tkinter.Misc._register(root, lambda: None, needcleanup=0) for _ in range(50)}; assert len(names) == 50
    for name in names: root.tk.deletecommand(name)
    assert tkinter.Misc._register(root, lambda: None) not in names
    keep_running, app.running = app.running, True; app.chat_seen(app.session, False); assert app.states["game"][1] == "bad"; shot("37-fora-da-vista"); app.chat_seen(app.session, True); assert app.states["game"] == ("Lendo", "on"); app.running = keep_running
    # nick recortado do jogo
    from PIL import Image, ImageDraw
    nick = Image.new("RGBA", (160, 23), (0, 0, 0, 0)); ImageDraw.Draw(nick).rectangle((0, 4, 159, 18), fill="#e8c020"); nick.info.update(nick=40, unit=25)
    app.set_game_place("junto"); app.show_caption(app.session, Caption(0, "[A] Ana", "Venham para a ilha com os navios.", True, 0, True, True, "come", "en", "offline", ("64", "Ana"), picture=nick))
    pic = app.entries[-1]; assert app.overlay.pictures and app.history.images and app.history.text.dump("1.0", "end", image=True); shot("31-nick")
    app.config["split_live"] = True; app._lists(); shot("32-nick-dividido"); assert app.game_history.text.dump("1.0", "end", image=True); app.config["split_live"] = False; app._lists()
    fix = app.fix_nick(pic); fix.entry.delete(0, "end"); fix.entry.insert(0, "Ana"); fix.done(); assert pic.picture is None and not app.history.text.dump("1.0", "end", image=True)
    app.corrections.set_nick("64", "Ana", ""); app.config["background"] = "#f0f0f0"; app.overlay.replace(pic.key, "x", "y", nick); assert app.overlay.pictures[-1]; app.config["background"] = "#203040"
    # frases de Ao vivo: de novo, responder, corrigir, destacar
    from types import SimpleNamespace as NS
    from rike import engine
    def pump(n=12):
        for _ in range(n): root.update(); time.sleep(.05)
    app.show_tab("Ao vivo"); app.entries.clear(); app.config["mark"], app.config["mark_words"] = True, "Rike, munição"; app._lists()
    def say(name, text, source, language, game=False, who=(), n=[500]):
        n[0] += 1
        app.show_caption(app.session, Caption(n[0], name, text, True, .1, game, game, source, language, "offline", who)); return app.entries[-1]
    a = say("Mehmet", "A bala do lado direito acabou, irmão.", "Sağ tarafın mermisi bitti kardeşim.", "tr")
    b = say("[TUR] Kaptan", "Vamos para a ilha.", "xq vamos a la isla", "es", True, ("281", "sTaougC"))
    m = say("Veli", "Estou sem munição!", "Mermim yok!", "tr"); say("Ana", "Já está em português.", "x", "pt")
    # o nome só na primeira fala seguida; e volta quando outra pessoa fala
    def shown(line): return app.history.text.get(*app.history.text.tag_ranges(next(k for k, v in app.history.lines.items() if v is line)))
    one, two = say("Reis", "Primeira.", "Bir.", "tr"), say("Reis", "Segunda.", "İki.", "tr"); assert "Reis" in shown(one) and "Reis" not in shown(two) and "Segunda." in shown(two)
    app._rewrite(one); app._rewrite(two); assert "Reis" in shown(one) and "Reis" not in shown(two); three = say("Veli", "x", "y", "tr"); four = say("Reis", "z", "w", "tr"); assert "Reis" in shown(four)
    late = say("Reis", "z", "w", "tr"); late_one = Line("12:00", "Reis", "depois", at=late.at + 999); app._write(late_one); assert "Reis" in shown(late_one); pump(3); assert app.history.stripe.winfo_ismapped(); shot("38-agrupado")
    for line in (one, two, three, four, late): app.entries.remove(line)
    app._lists()
    say("Mehmet", "Vamos pelo lado direito, eles estão lá.", "Sağdan gidelim, oradalar.", "tr")
    assert m.marked and not a.marked; pump()
    h, t = app.history, app.history.text
    tag = lambda line: next(k for k, v in h.lines.items() if v is line)
    def point(line, again):
        begin, end = map(str, t.tag_ranges(tag(line))); spot = str(t.tag_nextrange("again", begin, end)[0]) if again else f"{end} - 8c"
        x, y, w, hh = t.bbox(spot); return NS(x=x + 2, y=y + hh // 2, x_root=t.winfo_rootx() + x, y_root=t.winfo_rooty() + y)
    assert not app.can_retry(app.entries[3]) and "↻" not in t.get(*t.tag_ranges(tag(app.entries[3])))
    calls = []; engine.google = lambda text, x, y: calls.append((text, x, y)) or "As balas da direita acabaram, irmão."
    e = point(a, True); h._moved(e); assert h.hover == tag(a); h._explain(h.hover); shot("25-frase"); assert h.balloon.win.winfo_ismapped()
    h._clicked(e); assert a.busy and "…" in t.get(*t.tag_ranges(tag(a))); pump()
    assert calls == [("Sağ tarafın mermisi bitti kardeşim.", "tr", "pt")] and a.text == "As balas da direita acabaram, irmão." and a.engine == "google"
    assert "As balas da direita" in t.get("1.0", "2.0") and "acabou" not in t.get("1.0", "end") and any("As balas" in c[2] for c in app.overlay.captions.values()) is (a.key in app.overlay.captions)
    app.translator = Fake(); h._clicked(point(a, True)); pump(); assert a.engine == "offline" and a.text.startswith("tr>pt:Sağ")  # volta para o PC
    app.retry(b); pump(); assert calls[-1] == ("porque vamos a la isla", "es", "pt") and b.engine == "google"
    def broken(*a): raise OSError("sem internet")
    engine.google = broken; before = a.text; app.retry(a); pump(); assert a.text == before and not a.busy and app.notice.cget("text")
    h._clicked(point(b, False)); assert app.reply_language == "Espanhol" == app.reply_menu.get()
    fix = app.fix_text(a); shot("26-corrigir"); fix.entry.delete(0, "end"); fix.entry.insert(0, "Acabou a munição da direita."); fix.done()
    assert a.text == "Acabou a munição da direita." and a.marked and pipe.translate("sağ tarafın mermisi bitti kardeşim", "tr") != (a.text, "")
    pipe.corrections = app.corrections; assert pipe.translate("sağ tarafın mermisi bitti kardeşim", "tr") == (a.text, "")
    fix = app.fix_nick(b); fix.entry.delete(0, "end"); fix.entry.insert(0, "[TUR] Reis"); fix.done()
    assert b.name == "[TUR] Reis" and app.corrections.nick("281", "sTaoug") == "[TUR] Reis" and "Reis" in t.get("1.0", "end") and "Kaptan" not in t.get("1.0", "end")
    lines = t.get("1.0", "end").strip().split("\n"); assert len(lines) == 5 and "Reis" in lines[1] and "last" in t.tag_names("5.30") and "last" not in t.tag_names("2.30"), lines
    fix = app.fix_text(a); fix.close(); app.corrections.set_phrase(a.source, "tr", "pt", ""); assert app.corrections.phrase(a.source, "tr", "pt") is None
    app.root.tk.call("set", "x", 1); opened = []; import tkinter; real = tkinter.Menu.tk_popup; tkinter.Menu.tk_popup = lambda self, *a: opened.append(self.index("end"))
    h._menu(point(b, False)); assert opened == [5], opened; tkinter.Menu.tk_popup = real
    app.toggle_split(); pump(); shot("27-dividido"); assert "Reis" in app.game_history.text.get("1.0", "end"); app.toggle_split(); pump()
    root.geometry("890x600"); pump(); right = app.split_button.winfo_rootx() + app.split_button.winfo_width(); print("botão", right, root.winfo_rootx() + root.winfo_width(), flush=True)
    assert right <= root.winfo_rootx() + root.winfo_width() and app.split_button.winfo_width() >= app.split_button.winfo_reqwidth() - 1; root.geometry("900x640")
    app.config["mark"] = False; app.reply.delete(0, "end")
    # atalhos à escolha
    app.settings_tab = "Atalhos"; app.show_tab("Ajustes"); app.capture_key("hide"); assert app.key_rows["hide"][0].cget("text").startswith("Aperte")
    if sys.platform != "win32":
        key = lambda sym, state: app._key_pressed(NS(keysym=sym, state=state))
        key("s", 12); assert app.capturing and app.notice.cget("text")  # já é de Iniciar
        key("k", 0); assert app.capturing
        key("k", 12); assert app.key_of("hide") == "Ctrl+Alt+K" and not app.capturing
        app.capture_key("hide"); key("BackSpace", 0); assert app.key_of("hide") == "" and app.key_rows["hide"][0].cget("text") == "Nenhum"
        app.capture_key("move"); app.show_tab("Ao vivo"); assert not app.capturing
    else: app.stop_capture()
    app.show_tab("Ajustes"); app.keys_busy({"move"}); assert app.key_rows["move"][1].cget("text")
    box = app.key_rows["start"][0].master.master; assert box is app.key_rows["hide"][0].master.master; pump(); box = box._parent_canvas; shot("28-atalhos"); app.keys_busy(set())
    # junto com o TeamSpeak
    did = []; app.running = False; app.toggle = lambda: (did.append("inicia"), setattr(app, "running", True)); app.stop = lambda: (did.append("para"), setattr(app, "running", False))
    app.teamspeak_seen(True); assert not did; app.config["auto_start"] = True; app.teamspeak = False
    for seen in (False, True, True): app.teamspeak_seen(seen)
    app.running = False; app.teamspeak_seen(True); assert did == ["inicia"]  # parou à mão: não insiste
    app.running = True; app.teamspeak_seen(False); assert did == ["inicia", "para"]
    app.running = True; app.teamspeak_seen(False); assert did == ["inicia", "para"]  # iniciou antes de abrir o TeamSpeak
    del app.toggle, app.stop; app.config["auto_start"] = False
    # atualizar com um botão
    from rike import update as updater
    app.show_update("9.9", "https://github.com/riqe05/RikeTranslator/releases", ("u", "h")); app.show_tab("Ao vivo"); shot("29-atualizar")
    closed = []; app.close = lambda: closed.append(1); keep = updater.install, updater.open_folder
    updater.install = lambda *a: a; updater.open_folder = closed.append
    app.install_update("9.9", "https://x", "u", "h"); pump(); assert closed == [("9.9", "u", "h"), 1], closed
    updater.install, updater.open_folder = keep; del app.close; app.updating = False; app.close_banner(app.update_banner); app.notice.configure(text="")
    app.running = False
    app.show_tab("Ajustes")
    from rike import app as app_module
    app.settings_tab = "Geral"; app.show_tab("Ajustes"); app.set("api_key", "CHAVE"); app.set("font_size", 25); app.set("language", "Russo")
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
    for _ in range(250): app._write(Line("12:00", "Mehmet", "x"))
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
        import ctypes
        from rike.hotkeys import DEFAULT_KEYS
        busy, hits = [], []
        listener = Listener(hits.append, DEFAULT_KEYS, busy.append); listener.start(); assert listener.ready.wait(3)
        def wait(check):
            for _ in range(60):
                root.update(); time.sleep(.05)
                if check(): return True
        first = busy[-1]; print("atalhos ocupados:", first, flush=True)
        rival_busy = []; rival = Listener(lambda a: None, {"start": "Ctrl+Alt+F7"}, rival_busy.append); rival.start(); rival.ready.wait(3); assert rival_busy == [set()]
        listener.apply({"start": "Ctrl+Alt+F7", "hide": "Ctrl+Shift+F8", "move": ""}); assert wait(lambda: busy[-1] == {"start"}), busy
        rival.apply({}); assert wait(lambda: len(rival_busy) == 2)
        listener.apply({"start": "Ctrl+Alt+F7", "hide": "Ctrl+Shift+F8"}); assert wait(lambda: busy[-1] == set() and len(busy) == 3), busy
        press = ctypes.windll.user32.keybd_event
        for code in (0x11, 0x12, 0x76): press(code, 0, 0, 0)
        for code in (0x76, 0x12, 0x11): press(code, 0, 2, 0)
        assert wait(lambda: hits == ["start"]), hits
        listener.apply({}); assert wait(lambda: len(busy) == 4)
        # escolher as teclas na tela, com o teclado de verdade
        app.hotkeys = listener; app.settings_tab = "Atalhos"; app.show_tab("Ajustes"); root.focus_force(); root.update(); app.capture_key("hide"); wait(lambda: False)
        if root.focus_displayof():
            for code in (0x11, 0x12, 0x4B): press(code, 0, 0, 0)
            for code in (0x4B, 0x12, 0x11): press(code, 0, 2, 0)
            assert wait(lambda: app.key_of("hide") == "Ctrl+Alt+K"), app.config["hotkeys"]; print("teclas escolhidas OK", flush=True)
    app.close()

def run():
    try:
        steps()
    except Exception:
        import traceback; errors.append(traceback.format_exc()); root.destroy()

root.after(600, run); root.mainloop()
print("erros:", errors, flush=True)
os._exit(1 if errors else 0)
