#!/data/data/com.termux/files/usr/bin/bash
# ═══════════════════════════════════════════════
#   AndroMate APK Builder
#   Termux me ye chalao APK banane ke liye
# ═══════════════════════════════════════════════

set -e
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'

echo -e "${CYAN}"
echo "╔══════════════════════════════════════════╗"
echo "║   AndroMate APK Builder                 ║"
echo "╚══════════════════════════════════════════╝"
echo -e "${NC}"

echo -e "${GREEN}[1/6]${NC} System packages install kar raha hoon..."
pkg install -y python git wget unzip openjdk-17 aapt

echo -e "${GREEN}[2/6]${NC} Python packages install kar raha hoon..."
pip install --upgrade buildozer cython virtualenv

echo -e "${GREEN}[3/6]${NC} Android SDK check kar raha hoon..."
if [ ! -d "$HOME/.buildozer" ]; then
    echo -e "${YELLOW}[INFO] Pehli baar hai — buildozer SDK download karega (~500MB)${NC}"
fi

echo -e "${GREEN}[4/6]${NC} Project folder me ja raha hoon..."
cd "$(dirname "$0")"

echo -e "${GREEN}[5/6]${NC} APK build ho raha hai... (20-30 min lag sakte hain pehli baar)${NC}"
buildozer android debug

echo -e "${GREEN}[6/6]${NC} APK copy kar raha hoon..."
APK=$(find bin/ -name "*.apk" | head -1)
if [ -n "$APK" ]; then
    cp "$APK" /sdcard/Download/AndroMate.apk
    echo -e "${CYAN}"
    echo "╔══════════════════════════════════════════╗"
    echo "║  ✅ APK Ready!                           ║"
    echo "║  📂 /sdcard/Download/AndroMate.apk       ║"
    echo "╚══════════════════════════════════════════╝"
    echo -e "${NC}"
else
    echo -e "${RED}[ERROR] APK nahi bana! Log dekho upar.${NC}"
fi
