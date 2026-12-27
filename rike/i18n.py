"""Textos do app em português (padrão) e inglês. A chave é sempre o texto em português."""

language = "pt"

EN = {
    "Turco": "Turkish", "Inglês": "English", "Russo": "Russian", "Espanhol": "Spanish", "Alemão": "German",
    "Polonês": "Polish", "Árabe": "Arabic", "Francês": "French", "Italiano": "Italian", "Automático": "Automatic",
    "No meu PC": "On my PC", "Google (reserva no PC)": "Google (PC as backup)",
    "Rápida": "Fast", "Equilibrada": "Balanced", "Precisa": "Accurate",
    "Iniciar": "Start", "Parar": "Stop", "Ouvir em": "Listen in", "Tradução": "Translation", "Velocidade": "Speed",
    "Histórico": "History", "Pessoas": "People", "Ajustes": "Settings",
    "Parado.": "Stopped.", "Pronto.": "Ready.",
    "Ouvindo o TeamSpeak.": "Listening to TeamSpeak.",
    "Ouvindo o TeamSpeak. Atraso: {delay} s": "Listening to TeamSpeak. Delay: {delay} s",
    "Abra o TeamSpeak 3. Aguardando...": "Open TeamSpeak 3. Waiting...",
    "Falha na captura: {e}": "Capture failed: {e}",
    "Falha ao traduzir: {e}": "Translation failed: {e}",
    "Carregando os modelos. Na primeira vez são alguns GB de download...":
        "Loading the models. The first time downloads a few GB...",
    "Não consegui carregar os modelos: {e}": "Could not load the models: {e}",
    "Aviso: placa NVIDIA não encontrada, vai ficar lento.": "Warning: no NVIDIA card found, it will be slow.",
    "Nomes e chat desligados: falta a chave do ClientQuery (Ajustes).":
        "Names and chat are off: the ClientQuery key is missing (Settings).",
    "O TeamSpeak recusou a chave do ClientQuery. Confira em Ajustes.":
        "TeamSpeak refused the ClientQuery key. Check it in Settings.",
    "Sem nomes: ative o plugin ClientQuery no TeamSpeak. Tentando de novo...":
        "No names: enable the ClientQuery plugin in TeamSpeak. Retrying...",
    "Conectado ao TeamSpeak: mostrando os nomes.": "Connected to TeamSpeak: showing names.",
    "Resposta rápida: escreva em português e aperte Enter para copiar a tradução":
        "Quick reply: type in English and press Enter to copy the translation",
    "Escreva aqui…": "Type here…",
    "Copiado! Cole no chat com Ctrl+V": "Copied! Paste it in the chat with Ctrl+V",
    "Não consegui traduzir a resposta: {e}": "Could not translate the reply: {e}",
    "Traduzindo...": "Translating...",
    "As pessoas aparecem aqui quando os nomes estiverem ligados.\nEscolha o idioma de cada uma. "
    "Padrão é o de \"Ouvir em\".\nMarque quem você NÃO quer legendar.":
        "People show up here once names are on.\nPick each person's language. Default is the one in \"Listen in\"."
        "\nMark who you do NOT want captions for.",
    "ignorar": "ignore",
    "Geral": "General", "Legenda": "Captions", "Ajuda": "Help",
    "Idioma do app": "App language",
    "Chave do ClientQuery": "ClientQuery key",
    "Vale a partir do próximo Iniciar.": "Applies the next time you press Start.",
    "Chat do TeamSpeak só no histórico, sem legenda": "TeamSpeak chat in history only, no captions",
    "Chat do jogo só no histórico, sem legenda": "Game chat in history only, no captions",
    "Traduzir o chat do TeamSpeak (canal e privado)": "Translate TeamSpeak chat (channel and private)",
    "Ativar resposta rápida por atalho (Ctrl+Alt+T)": "Enable quick reply hotkey (Ctrl+Alt+T)",
    "Ao fechar no X, continuar em segundo plano": "Keep running in the background when closed with X",
    "Tamanho da letra": "Font size", "Legenda some após (s)": "Caption disappears after (s)",
    "Cor do fundo": "Background color", "Escolher": "Choose", "Padrão": "Default",
    "Cor do fundo da legenda": "Caption background color",
    "Transparência geral (%)": "Overall transparency (%)", "Transparência do fundo (%)": "Background transparency (%)",
    "Legenda sempre acima de tudo, inclusive da barra de tarefas": "Keep captions above everything, taskbar included",
    "Mover legenda": "Move captions", "Dicionário": "Dictionary", "Pasta do histórico": "History folder",
    "Abrir assistente": "Open setup assistant", "Copiar registro de erro": "Copy error log",
    "Chat do jogo": "Game chat", "Marcar área do chat": "Select chat area", "Área do chat marcada.": "Chat area saved.",
    "Traduzir o chat do jogo (lê a área marcada na tela)": "Translate game chat (reads the selected screen area)",
    "Deixe o chat aberto e a legenda fora dessa área.": "Keep the chat open and the captions outside that area.",
    "Não consegui ler o chat do jogo: {e}": "Could not read the game chat: {e}",
    "Arraste em volta das mensagens do chat do jogo. Esc cancela.": "Drag around the game chat messages. Esc cancels.",
    "Enter para copiar": "Press Enter to copy", "Não consegui mostrar a prévia.": "Could not show the preview.",
    "{language} · traduzindo enquanto você digita": "{language} · translating as you type",
    "A prévia aparece depois que os modelos carregarem (aperte Iniciar).":
        "The preview shows up once the models are loaded (press Start).",
    "Redefinir": "Reset", "Ajustes redefinidos.": "Settings reset.",
    "Voltar todos os ajustes ao padrão?\n\nA chave, o idioma do app, o histórico e o dicionário são mantidos.":
        "Restore all settings to default?\n\nThe key, app language, history and dictionary are kept.",
    "Registro copiado. Cole na conversa com Ctrl+V.": "Log copied. Paste it with Ctrl+V.",
    "Atalhos: Ctrl+Alt+S iniciar/parar · R o que ele disse? · H esconder · M mover · T responder":
        "Hotkeys: Ctrl+Alt+S start/stop · R what did they say? · H hide · M move · T reply",
    "Algo deu errado.": "Something went wrong.",
    "Versão {v} disponível": "Version {v} is available", "Baixar": "Download",
    "Arraste para mover. Use a roda do mouse para a largura.": "Drag to move. Use the mouse wheel for width.",
    "Exemplo": "Example", "Assim vai ficar a legenda.": "This is how captions will look.",
    "Responder em": "Reply in", "Enter copia · Esc fecha": "Enter copies · Esc closes",
    "Abrir": "Open", "Iniciar/Parar": "Start/Stop", "Sair": "Quit",
    "O RikeTranslator já está aberto. Veja o ícone perto do relógio.":
        "RikeTranslator is already running. Check the icon near the clock.",
    # assistente
    "Assistente de primeira vez": "Setup assistant", "Passo {n} de {total}": "Step {n} of {total}",
    "1. Abra o TeamSpeak 3": "1. Open TeamSpeak 3", "TeamSpeak encontrado.": "TeamSpeak found.",
    "TeamSpeak não encontrado. Abra o programa.": "TeamSpeak not found. Open it.",
    "2. Abra as opções do TeamSpeak": "2. Open TeamSpeak options",
    "No menu Ferramentas (Tools), clique em Opções (Options), no número 1.":
        "In the Tools menu, click Options (number 1).",
    "3. Abra o ClientQuery": "3. Open ClientQuery",
    "Clique em Complementos (Addons) (2). No ClientQuery, confira se está ativado (Enabled) (3) "
    "e clique em Configurações (Settings) (4).":
        "Click Addons (2). In ClientQuery, make sure it says Enabled (3) and click Settings (4).",
    "4. Copie a chave": "4. Copy the key",
    "Selecione a chave em API Key (5), copie com Ctrl+C e cole no campo abaixo com Ctrl+V.":
        "Select the key in API Key (5), copy it with Ctrl+C and paste it below with Ctrl+V.",
    "Testar chave": "Test key", "Chave aceita.": "Key accepted.", "Chave recusada.": "Key refused.",
    "Não consegui falar com o ClientQuery. Ele está ativado?": "Could not reach ClientQuery. Is it enabled?",
    "Cole a chave primeiro.": "Paste the key first.",
    "5. Teste a legenda": "5. Test the captions",
    "Aperte Iniciar e peça para alguém falar no seu canal.": "Press Start and ask someone to talk in your channel.",
    "Funcionou! A legenda apareceu.": "It works! A caption showed up.",
    "Voltar": "Back", "Avançar": "Next", "Concluir": "Finish", "Pular": "Skip",
}


def set_language(code: str) -> None:
    global language
    language = code if code in ("pt", "en") else "pt"


def tr(text: str, **values) -> str:
    if language == "en":
        text = EN.get(text, text)
    return text.format(**values) if values else text
