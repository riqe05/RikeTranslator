"""Textos do app em português (padrão) e inglês. A chave é sempre o texto em português."""

language = "pt"

EN = {
    "Turco": "Turkish", "Inglês": "English", "Russo": "Russian", "Espanhol": "Spanish", "Alemão": "German",
    "Polonês": "Polish", "Árabe": "Arabic", "Francês": "French", "Italiano": "Italian", "Automático": "Automatic",
    "No meu PC": "On my PC", "Google": "Google", "Português": "Portuguese",
    "Rápida": "Fast", "Equilibrada": "Balanced", "Precisa": "Accurate",
    "Iniciar": "Start", "Parar": "Stop", "Ouvir em": "Listen in", "Tradução": "Translation", "Velocidade": "Speed",
    "Pessoas": "People", "Ajustes": "Settings",
    "Pronto.": "Ready.",
    "Falha na captura: {e}": "Capture failed: {e}",
    "Falha ao traduzir: {e}": "Translation failed: {e}",
    "Carregando os modelos. Na primeira vez são alguns GB de download...":
        "Loading the models. The first time downloads a few GB...",
    "Não consegui carregar os modelos: {e}": "Could not load the models: {e}",
    "Nomes e chat desligados: falta a chave do ClientQuery (Ajustes).":
        "Names and chat are off: the ClientQuery key is missing (Settings).",
    "O TeamSpeak recusou a chave do ClientQuery. Confira em Ajustes.":
        "TeamSpeak refused the ClientQuery key. Check it in Settings.",
    "Sem nomes: ative o plugin ClientQuery no TeamSpeak. Tentando de novo...":
        "No names: enable the ClientQuery plugin in TeamSpeak. Retrying...",
    "Conectado": "Connected", "Conectando…": "Connecting…", "Desligado": "Off", "Parado": "Stopped",
    "Ouvindo": "Listening", "Ouvindo · atraso {delay} s": "Listening · {delay} s delay",
    "Abra o TeamSpeak 3": "Open TeamSpeak 3",
    "Voz do TS3": "TS3 voice", "Nomes do TS3": "TS3 names",
    "Lendo": "Reading", "Lendo · última {hour}": "Reading · last {hour}", "Procurando o chat…": "Looking for the chat…",
    "Fora da vista: não dá para ler": "Out of view: cannot read it", "Falta marcar a área": "No area selected",
    "Não consegui ler: {e}": "Could not read: {e}",
    "Resposta rápida: escreva em português e aperte Enter para copiar a tradução":
        "Quick reply: type in English and press Enter to copy the translation",
    "Escreva aqui…": "Type here…",
    "Copiado! Cole no chat com Ctrl+V": "Copied! Paste it in the chat with Ctrl+V",
    "Não consegui traduzir a resposta: {e}": "Could not translate the reply: {e}",
    "Traduzindo...": "Translating...",
    "ignorar": "ignore",
    "Idioma do app": "App language",
    "Chave do ClientQuery": "ClientQuery key",
    "Traduzir o chat do TeamSpeak (canal, privado e poke)": "Translate TeamSpeak chat (channel, private and poke)",
    "Ao fechar no X, continuar em segundo plano": "Keep running in the background when closed with X",
    "Tamanho da letra": "Font size", "Legenda some após (s)": "Caption disappears after (s)",
    "Cor do fundo": "Background color", "Escolher": "Choose", "Padrão": "Default",
    "Cor do fundo da legenda": "Caption background color",
    "Transparência geral (%)": "Overall transparency (%)", "Transparência do fundo (%)": "Background transparency (%)",
    "Dicionário": "Dictionary", "Pasta do histórico": "History folder",
    "Abrir assistente": "Open setup assistant", "Copiar registro de erro": "Copy error log",
    "Chat do jogo": "Game chat", "Marcar área do chat": "Select chat area", "Área do chat marcada.": "Chat area saved.",
    "Arraste em volta das mensagens do chat do jogo. Esc cancela.": "Drag around the game chat messages. Esc cancels.",
    "Enter para copiar": "Press Enter to copy", "Não consegui mostrar a prévia.": "Could not show the preview.",
    "A prévia aparece depois que os modelos carregarem (aperte Iniciar).":
        "The preview shows up once the models are loaded (press Start).",
    "Redefinir": "Reset", "Ajustes redefinidos.": "Settings reset.",
    "Voltar todos os ajustes ao padrão?\n\nA chave, o idioma do app, o histórico, o dicionário e as correções são mantidos.":
        "Restore all settings to default?\n\nThe key, app language, history, dictionary and corrections are kept.",
    "Registro copiado. Cole na conversa com Ctrl+V.": "Log copied. Paste it with Ctrl+V.",
    "Algo deu errado.": "Something went wrong.",
    "Versão {v} disponível": "Version {v} is available", "Baixar": "Download",
    "Arraste para mover. Use a roda do mouse para a largura.": "Drag to move. Use the mouse wheel for width.",
    "Exemplo": "Example", "Assim vai ficar a legenda.": "This is how captions will look.",
    "Responder em": "Reply in", "Enter copia · Esc fecha": "Enter copies · Esc closes",
    "Abrir": "Open", "Iniciar/Parar": "Start/Stop", "Sair": "Quit",
    "O RikeTranslator já está aberto. Veja o ícone perto do relógio.":
        "RikeTranslator is already running. Check the icon near the clock.",
    # menu e telas
    "Ao vivo": "Live", "Legenda": "Captions", "Ajuda": "Help", "Arquivos": "Files",
    "Chat do TeamSpeak": "TeamSpeak chat", "versão {v}": "version {v}",
    "O que as pessoas disserem aparece aqui.\nAperte Iniciar para começar.":
        "What people say shows up here.\nPress Start to begin.",
    "O app descobre o idioma a cada frase. Pode errar em frases curtas.":
        "The app detects the language of each sentence. It can miss on short ones.",
    "Idioma que as pessoas falam no TeamSpeak. Dá para mudar por pessoa em Pessoas.":
        "Language spoken on TeamSpeak. You can change it per person in People.",
    "Traduz sem internet. Nada sai do computador.": "Translates offline. Nothing leaves your computer.",
    "Traduz as frases prontas pela internet; se ela falhar, o PC assume. Alivia o PC, mas o texto é "
    "enviado ao Google.":
        "Translates finished sentences online; your PC takes over if that fails. Lighter on the PC, but the text "
        "is sent to Google.",
    "Mostra a legenda mais cedo. Pode cortar frases no meio e usa mais o PC.":
        "Shows captions sooner. It may split sentences and uses more of the PC.",
    "Meio-termo entre rapidez e tradução boa.": "Balance between speed and a good translation.",
    "Espera a pessoa terminar de falar. Traduz melhor, mas demora mais.":
        "Waits for the person to finish. Better translation, but slower.",
    "As pessoas aparecem aqui quando os nomes estiverem ligados. Escolha o idioma de cada uma; "
    "Padrão usa o de \"Ouvir em\". Ligue \"ignorar\" para não legendar alguém.":
        "People show up here once names are on. Pick each person's language; Default uses the one in "
        "\"Listen in\". Turn on \"ignore\" to skip someone.",
    "Aumente se estiver difícil de ler durante o jogo.": "Increase it if captions are hard to read while playing.",
    "Quantos segundos cada frase fica na tela.": "How many seconds each sentence stays on screen.",
    "Padrão volta para o fundo escuro original.": "Default restores the original dark background.",
    "Deixa a legenda inteira mais transparente, letra e fundo.": "Fades the whole caption, text and background.",
    "Só o fundo. Em 100 fica apenas o texto.": "Background only. At 100 just the text remains.",
    "Legenda sempre acima de tudo": "Keep captions above everything",
    "Fica por cima de todas as janelas e também da barra de tarefas.": "Stays over every window and the taskbar.",
    "Mover legenda do TS3": "Move TS3 captions", "Mover legenda do chat do jogo": "Move game chat captions",
    "Fixar aqui": "Lock here",
    "Arraste no jogo; a roda do mouse muda a largura. Cada legenda guarda o seu lugar.":
        "Drag it over the game; the mouse wheel changes the width. Each caption keeps its own place.",
    "Vamos pelo lado direito.": "Let's take the right side.", "Mais navios na ilha!": "More ships to the island!",
    "Traduzir o chat do jogo": "Translate game chat",
    "Lê as mensagens na área marcada da tela, em inglês, espanhol e turco. "
    "Deixe o chat aberto e a legenda fora dessa área.":
        "Reads messages in the selected screen area, in English, Spanish and Turkish. "
        "Keep the chat open and the captions outside that area.",
    "Marque o chat inteiro, começando antes do número. Quanto mais alta a área, menos mensagens se perdem.":
        "Select the whole chat, starting before the number. The taller the area, the fewer messages are missed.",
    "Conferindo a área…": "Checking the area…", "Conferir de novo": "Check again", "A área está boa.": "The area looks good.",
    "Não consegui conferir a área. Tente marcar de novo.": "Could not check the area. Try selecting it again.",
    "Não achei mensagens aqui. Deixe o chat do jogo aberto e sem janelas por cima, e marque de novo.":
        "No messages found here. Keep the game chat open with no windows over it, and select it again.",
    "Li 1 mensagem.": "Read 1 message.", "Li {n} mensagens.": "Read {n} messages.",
    "Está cortando o começo das linhas. Comece mais à esquerda, antes do número.":
        "It cuts the start of the lines. Begin further left, before the number.",
    "Está cortando o fim das linhas. Vá mais para a direita.": "It cuts the end of the lines. Go further right.",
    "Cabem só umas {n} linhas. Com o chat rápido, algumas passam sem ser lidas. Se der, marque uma área mais alta.":
        "Only about {n} lines fit. When the chat is fast, some go by unread. If you can, select a taller area.",
    "Geral": "General", "Chat": "Chat",
    "Usar o Google nos chats": "Use Google for chats",
    "Entende bem melhor gírias e abreviações. O texto dos chats do jogo e do TeamSpeak é enviado ao Google; "
    "a voz continua no tradutor escolhido em Ao vivo.":
        "Understands slang and abbreviations much better. Game and TeamSpeak chat text is sent to Google; "
        "voice keeps the translator chosen in Live.",
    "Abrir Chat do jogo": "Open Game chat",
    "A área da tela, os nicks e o lugar da legenda ficam na tela Chat do jogo.":
        "The screen area, nicknames and caption place are on the Game chat page.",
    "Só no histórico, sem legenda": "History only, no captions",
    "As mensagens aparecem só em Ao vivo, e a legenda fica livre para a voz.":
        "Messages show up only in Live, leaving the captions for voice.",
    "Modo leve (para PCs mais fracos)": "Light mode (for slower PCs)",
    "Pesa menos no PC e no jogo. A tradução fica mais simples e a legenda só aparece no fim da frase. "
    "Na primeira vez baixa modelos menores. Vale a partir do próximo Iniciar.":
        "Lighter on the PC and the game. Translation is simpler and captions only show when the sentence ends. "
        "Downloads smaller models the first time. Applies the next time you press Start.",
    "Em inglês, as legendas também saem em inglês.": "In English, captions are translated into English too.",
    "Liga os nomes de quem fala e o chat do TeamSpeak. Vale a partir do próximo Iniciar.":
        "Turns on speaker names and TeamSpeak chat. Applies the next time you press Start.",
    "Resposta rápida por atalho": "Quick reply hotkey",
    "Abre uma caixinha em cima do jogo para escrever e copiar a tradução.":
        "Opens a small box over the game to type and copy the translation.",
    "O app fica perto do relógio e continua legendando.": "The app stays near the clock and keeps captioning.",
    "Traduzir também o chat geral do servidor": "Also translate the server-wide chat", "[Geral]": "[Server]", "[Anúncio]": "[Alert]",
    "Só o que as pessoas escrevem, com [Geral] antes do nome. Desligue se vier mensagem demais.":
        "Only what people type, with [Server] before the name. Turn it off if there are too many messages.",
    "Mostra também a tradução do que as pessoas escrevem. O poke aparece em destaque.": "Also shows a translation of what people type. Pokes are highlighted.",
    "Corrija palavras que saem erradas. Uma por linha: errado=certo.": "Fix wrong words. One per line: wrong=right.",
    "Abre as conversas traduzidas, um arquivo por dia.": "Opens the translated conversations, one file per day.",
    "Refaz o passo a passo da primeira vez, com imagens.": "Repeats the first-time walkthrough, with pictures.",
    "Copia os detalhes para pedir ajuda, sem a chave nem as conversas.":
        "Copies details to ask for help, without your key or conversations.",
    "Volta os ajustes ao padrão. Mantém a chave, o histórico, o dicionário e as correções.":
        "Restores default settings. Keeps the key, history, dictionary and corrections.",
    "Sem placa NVIDIA.": "No NVIDIA card.",
    "Sem placa NVIDIA. Se ficar lento, ligue o Modo leve em Ajustes.":
        "No NVIDIA card. If it is slow, turn on Light mode in Settings.",
    "Jogador {n}": "Player {n}", "Dividir TS3 / Jogo": "Split TS3 / Game", "Juntar TS3 / Jogo": "Merge TS3 / Game", "⚓ Chat do jogo": "⚓ Game chat", "TeamSpeak": "TeamSpeak",
    "Mostra tudo na mesma lista.": "Shows everything in one list.",
    "Mostra o TeamSpeak de um lado e o chat do jogo do outro.": "Shows TeamSpeak on one side and game chat on the other.",
    "As falas e o chat do TeamSpeak aparecem aqui.": "TeamSpeak voice and chat show up here.",
    "Ligue a leitura em Chat do jogo para ver as mensagens aqui.": "Turn on Game chat reading to see messages here.",
    "Onde mostrar a tradução": "Where to show the translation",
    "Junto com a voz": "With voice", "Em outro lugar": "Somewhere else", "Só no histórico": "History only",
    "As mensagens do jogo entram na mesma legenda das falas.": "Game messages share the voice captions.",
    "O chat do jogo ganha uma legenda só dele. Letra, cor e transparência são as mesmas da tela Legenda.":
        "Game chat gets its own captions. Font, color and transparency follow the Captions page.",
    "Essa legenda está em cima da área do chat. Mude de lugar para o app conseguir ler as mensagens.":
        "These captions cover the chat area. Move them so the app can read the messages.",
    # frases de Ao vivo
    "Clique para responder · botão direito para corrigir": "Click to reply · right-click to correct",
    "Traduzir novamente com o Google": "Translate again with Google",
    "Traduzir novamente no meu PC": "Translate again on my PC",
    "A tradução saiu igual.": "The translation came out the same.",
    "Não consegui traduzir de novo. Confira a internet.": "Could not translate again. Check your internet.",
    "Respondendo a {name} em {language}.": "Replying to {name} in {language}.",
    "Responder em {language}": "Reply in {language}", "Corrigir tradução…": "Correct translation…",
    "Corrigir nick…": "Correct nickname…", "Copiar tradução": "Copy translation",
    "Copiar frase original": "Copy original sentence", "Copiado!": "Copied!",
    "Corrigir tradução": "Correct translation", "Corrigir nick": "Correct nickname",
    "Quando essa mesma frase for ouvida ou lida de novo, o app usa a sua tradução.":
        "When this same sentence is heard or read again, the app uses your translation.",
    "Pronto. Essa frase vai sair sempre assim.": "Done. This sentence will always come out like that.",
    "O app lembra do nick pelo número do jogador no chat.": "The app remembers the nickname by the player's chat number.",
    "Nick corrigido.": "Nickname corrected.",
    "Salvar": "Save", "Cancelar": "Cancel", "Esquecer correção": "Forget correction",
    "Mostrar os nicks iguais aos do jogo": "Show nicknames exactly as in the game",
    "Usa o nick recortado da tela, com símbolos e emojis. Desligado, mostra em letras comuns.":
        "Uses the nickname cut from the screen, with symbols and emojis. When off, plain letters are shown.",
    # atalhos, destaques e atualização
    "Atalhos": "Hotkeys", "Iniciar ou parar": "Start or stop", "O que ele disse?": "What did they say?",
    "Esconder a legenda": "Hide the captions", "Mover a legenda": "Move the captions", "Responder": "Reply",
    "Clique num atalho e aperte as teclas novas, com Ctrl ou Alt. Esc cancela e Backspace deixa sem atalho.":
        "Click a hotkey and press the new keys, with Ctrl or Alt. Esc cancels and Backspace leaves it empty.",
    "Aperte as teclas…": "Press the keys…", "Nenhum": "None",
    "Já é de outro programa.": "Used by another program.",
    "{keys} já está em: {name}.": "{keys} is already used for: {name}.",
    "Iniciar e parar junto com o TeamSpeak": "Start and stop with TeamSpeak",
    "A legenda liga sozinha quando o TeamSpeak abre e para quando ele fecha. O app precisa estar aberto.":
        "Captions turn on when TeamSpeak opens and stop when it closes. The app must be open.",
    "Destaques": "Highlights", "Destacar frases com estas palavras": "Highlight sentences with these words",
    "A frase aparece em laranja, na legenda e em Ao vivo.": "The sentence shows up in orange, in the captions and in Live.",
    "Seu nick e palavras": "Your nickname and words", "Exemplo: Rike, ajuda, ilha": "Example: Rike, help, island",
    "Separe por vírgula. Vale para a tradução e para a frase original.":
        "Separate with commas. Checks both the translation and the original sentence.",
    "Atualizar": "Update", "Baixando a versão {v}...": "Downloading version {v}...",
    "Não consegui atualizar sozinho. Abri a página para você baixar.":
        "Could not update automatically. I opened the page so you can download it.",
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
