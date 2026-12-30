#!/usr/bin/env bash

## Rofi AO3 → Kindle
## Pede o link de uma fanfic, pergunta se deve enviar ao Kindle e notifica o resultado

ao3kindle="$HOME/scripts/ao3kindle.py"
theme="$HOME/.config/rofi/applets/pkgmanager.rasi"

yes=''
no=''

ask_link() {
  rofi \
    -dmenu \
    -theme "${theme}" \
    -theme-str 'window {width: 620px;}' \
    -theme-str 'mainbox {children: ["inputbar", "message"];}' \
    -theme-str 'inputbar {children: ["textbox-prompt-colon", "entry"];}' \
    -theme-str 'textbox-prompt-colon {str: "󰂺";}' \
    -theme-str 'entry {placeholder: "https://archiveofourown.org/works/…";}' \
    -theme-str 'message {border-radius: 0px 0px 15px 15px;}' \
    -p "AO3" \
    -mesg "Cole o link da fanfic  |  ↩ continuar  |  Esc cancelar" \
    </dev/null
}

# Os atalhos y e n saem com os códigos 10 e 11 do rofi
confirm_send() {
  printf '%s\n%s' "$yes" "$no" | rofi \
    -dmenu \
    -theme "${theme}" \
    -theme-str 'window {width: 380px;}' \
    -theme-str 'mainbox {children: ["message", "listview"];}' \
    -theme-str 'message {border-radius: 15px 15px 0px 0px; padding: 14px 18px;}' \
    -theme-str 'textbox {horizontal-align: 0.5; font: "Adwaita Sans 11";}' \
    -theme-str 'listview {columns: 2; lines: 1; spacing: 8px; padding: 12px;}' \
    -theme-str 'element {border-radius: 8px; padding: 12px 6px 22px 6px;}' \
    -theme-str 'element-text {horizontal-align: 0.5; font: "feather bold 32";}' \
    -kb-custom-1 "y" \
    -kb-custom-2 "n" \
    -p "Kindle" \
    -mesg "Enviar para o Kindle? (y/n)" \
    -no-custom
}

link=$(ask_link)
[[ -z "$link" ]] && exit 0

answer=$(confirm_send)
case "$?:$answer" in
10:* | "0:$yes")
  flag="-y"
  success="Fanfic enviada para o Kindle"
  ;;
11:* | "0:$no")
  flag="-n"
  success="EPUB salvo na BibliotecaCalibre"
  ;;
*) exit 0 ;;
esac

notify-send -t 4000 "AO3 → Kindle" "Baixando e convertendo..."

if error=$("$ao3kindle" "$flag" -- "$link" 2>&1 >/dev/null); then
  notify-send "AO3 → Kindle" "$success"
else
  notify-send -t 15000 "AO3 → Kindle" "$error"
fi
exit 0
