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

# Ferramentas novas no disco raiz (28/11/2026). /home/box e /workspace
# compartilham o mesmo disco cheio; binários grandes desta rodada ficam em /opt/tools
# e pacotes apt em /. Podem sumir num reset do box; a cópia portátil em ~/tools permanece.
export PIXEL_PROSA_OPT_TOOLS=/opt/tools

# Android SDK já instalado — entra no PATH (adb, apksigner, sdkmanager, zipalign, aapt)
if [ -d "$ANDROID_HOME/build-tools" ]; then
  _bt=$(ls -1 "$ANDROID_HOME/build-tools" 2>/dev/null | sort -V | tail -1)
  [ -n "$_bt" ] && export ANDROID_BUILD_TOOLS="$ANDROID_HOME/build-tools/$_bt"
fi
if [ -d "$ANDROID_HOME/ndk" ]; then
  _ndk=$(ls -1 "$ANDROID_HOME/ndk" 2>/dev/null | sort -V | tail -1)
  [ -n "$_ndk" ] && export ANDROID_NDK_HOME="$ANDROID_HOME/ndk/$_ndk"
fi

export PATH=$FERRAMENTAS/bin:/opt/tools/bin:/opt/tools/npm-global/bin:$FERRAMENTAS/node-portable/bin:$NPM_CONFIG_PREFIX/bin:$CARGO_HOME/bin:$FERRAMENTAS/pyenv/bin:$JAVA_HOME/bin:$FERRAMENTAS/jadx/jadx/bin:$FERRAMENTAS/cmake/bin:$FERRAMENTAS/haxe${ANDROID_HOME:+:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin}${ANDROID_BUILD_TOOLS:+:$ANDROID_BUILD_TOOLS}:$PATH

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
