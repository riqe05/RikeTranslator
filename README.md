# RikeTranslator

Legendas traduzidas em tempo real para quem fala no TeamSpeak 3, por cima do jogo.

- Ouve **só o áudio do TeamSpeak**, não o som do jogo.
- Legenda de até 3 linhas, com o nome de quem está falando.
- Vários idiomas, com tradução no próprio PC ou pelo Google.
- Traduz também o chat do TeamSpeak e o chat do jogo (área marcada na tela, com dicionário pirata).
- No chat do jogo, os nicks aparecem iguais, com símbolos e emojis, e dá para usar o Google só nos chats.
- A resposta rápida mostra a tradução enquanto você digita.
- Histórico, dicionário do grupo e resposta rápida, inclusive por atalho durante o jogo.
- App em português ou inglês, com opção de continuar em segundo plano.
- Em Ao vivo dá para ver a frase original, traduzir de novo, responder com um clique e corrigir traduções e nicks.
- Atalhos à escolha, destaque de palavras e atualização com um botão.
- Posição, cor, transparência e velocidade da legenda ajustáveis.
- Modo leve para PCs mais fracos.

## Como instalar

1. Baixe o arquivo `RikeTranslator` em [Releases](../../releases/latest) (não o "Source code") e extraia.
2. Rode `INSTALAR.bat`.
3. Abra `RikeTranslator.bat`. O assistente mostra como copiar a chave do ClientQuery e testar a legenda.

Já usa a 1.1 ou mais nova? Basta abrir o `RikeTranslator.bat`; ele instala o que faltar.

Precisa de Windows 10 atualizado ou 11 e do TeamSpeak 3. Placa NVIDIA é recomendada.
Na primeira vez são baixados alguns GB de modelos.

## Privacidade e uso

Com o Google na Tradução, o texto reconhecido, o dos chats e o que você digita na resposta são enviados ao Google.
Com "Usar o Google nos chats", só o texto dos chats é enviado.
O chat do jogo é lido no próprio PC; a imagem da tela não é enviada nem guardada.
Modelos: Whisper (MIT) e NLLB-200 (CC BY-NC 4.0, **uso não comercial**).

Instruções em inglês: [README-EN.txt](README-EN.txt).
