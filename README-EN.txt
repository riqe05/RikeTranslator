RIKE TRANSLATOR

The program's interface is in Portuguese. The Portuguese labels are kept
below in quotes, with their meaning.

1. Extract the zip and close any older version of Rike.
2. Run INSTALAR.bat (installer).
3. In TeamSpeak 3: Tools > Options > Addons > ClientQuery
   (keep it enabled) > Settings: copy the API key.
4. Open "Rike Translator.bat", paste the key in the "Ajustes" (Settings) tab
   and click "Iniciar" (Start).
   The first run downloads a few GB of models.

Hotkeys: Ctrl+Alt+S start/stop, Ctrl+Alt+R "what did they say?",
         Ctrl+Alt+H hide, Ctrl+Alt+M move the captions.
In CS2 use "fullscreen windowed" mode.
In TeamSpeak turn off the sound pack.

Files (history, dictionary, log): %USERPROFILE%\.rike-translator
With the Google option, the recognized text is sent to Google.
Models: Whisper (MIT) and NLLB-200 (CC BY-NC 4.0, non-commercial use).

VERSIONS
1.0 - first version
1.1 - installs outside the program folder (later versions don't reinstall); option to keep captions above the taskbar; version number in the window
1.2 - installer survives internet drops and skips the NVIDIA part on PCs without NVIDIA
1.3 - caption speed option
1.4 - caption background color
1.5 - caption transparency
1.6 - separate background transparency
1.7 - blue caption border removed; English README
