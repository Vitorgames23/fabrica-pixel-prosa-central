# Uso: source /home/box/tools/ativar.sh
# Pixel Prosa portable tools — NÃO injeta libs de AppImage no LD_LIBRARY_PATH global
# (wrappers individuais cuidam disso). Só /home/box/tools/lib (libfuse) é global.

export FERRAMENTAS=/home/box/tools
export RUSTUP_HOME=$FERRAMENTAS/rust/rustup
export CARGO_HOME=$FERRAMENTAS/rust/cargo
export NPM_CONFIG_PREFIX=$FERRAMENTAS/npm-global
export HF_HOME=$FERRAMENTAS/hf-cache
export JAVA_HOME=$FERRAMENTAS/jdk17
export ANDROID_HOME=/home/box/android-sdk
export PIPER_VOZ_PTBR=$FERRAMENTAS/piper-voices/pt_BR-faber-medium.onnx
export APPIMAGE_EXTRACT_AND_RUN=1
# Só libfuse portátil — nunca synfig/freecad/etc
export LD_LIBRARY_PATH=$FERRAMENTAS/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export PATH=$FERRAMENTAS/bin:$FERRAMENTAS/node-portable/bin:$NPM_CONFIG_PREFIX/bin:$CARGO_HOME/bin:$FERRAMENTAS/pyenv/bin:$JAVA_HOME/bin:$FERRAMENTAS/jadx:$FERRAMENTAS/cmake/bin:$FERRAMENTAS/haxe:$PATH

# Godot addons / CC0 assets / JS engines (referência para projetos)
export GODOT_ADDONS=$FERRAMENTAS/godot-addons
export ASSETS_CC0=$FERRAMENTAS/assets-cc0
export JS_ENGINES=$FERRAMENTAS/js-engines/node_modules
# fallback se prefix npm for lib/node_modules
[ -d "$FERRAMENTAS/js-engines/lib/node_modules" ] && export JS_ENGINES=$FERRAMENTAS/js-engines/lib/node_modules
export PIXEL_PROSA_TOOLS=$FERRAMENTAS

# RPG / estilo RPG Maker (alternativas gratuitas)
export EASYRPG_PLAYER=$FERRAMENTAS/easyrpg
export EASYRPG_TOOLS=$FERRAMENTAS/easyrpg-tools
export SOLARUS_HOME=$FERRAMENTAS/solarus
export OHRRPGCE_HOME=$FERRAMENTAS/ohrrpgce
export LPC_GENERATOR=$FERRAMENTAS/assets-cc0/lpc-generator

# Canal YouTube @Pixel-Prosa (pipeline de Shorts)
export CANALENV=/home/box/canalenv
export CANAL_PIPELINE=/home/box/tools/canal-pipeline
export U2NET_HOME=/home/box/models/rembg
export IMAGEIO_FFMPEG_EXE=/home/box/tools/ffmpeg/ffmpeg
export SDXS_MODEL=/home/box/models/sdxs-512-0.9
export CANAL_FONTS=/home/box/tools/fonts
export ASSETS_CC0_AUDIO=/home/box/tools/assets-cc0/audio
