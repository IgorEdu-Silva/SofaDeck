#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
firefox_extension="/usr/share/mozilla/extensions/{ec8030f7-c20a-464f-9b0e-13a3a9e97384}/navegador@sofadeck.local.xpi"

remove_browser_integration() {
    rm -f "$HOME/.mozilla/native-messaging-hosts/org.sofadeck.host.json" \
        "$config/chromium/NativeMessagingHosts/org.sofadeck.host.json" \
        "$config/google-chrome/NativeMessagingHosts/org.sofadeck.host.json"
    if [[ -e "$firefox_extension" ]]; then
        sudo rm "$firefox_extension"
    fi
}

install_launcher() {
    mkdir -p "$HOME/.local/bin" "$data/applications"
    cat > "$HOME/.local/bin/sofadeck" <<LAUNCHER
#!/bin/sh
export PYTHONPATH="$root"
exec python3 -m sofadeck "\$@"
LAUNCHER
    chmod +x "$HOME/.local/bin/sofadeck"
    cat > "$data/applications/sofadeck.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=SofaDeck
Exec=$HOME/.local/bin/sofadeck
Icon=$root/sofadeck/sofadeck.svg
Categories=Utility;
DESKTOP
}

remove_browser_integration
install_launcher

echo "Instalado."
