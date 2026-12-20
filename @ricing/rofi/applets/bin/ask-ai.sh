#!/usr/bin/env bash

## Author  : Raiane Oliveira
## Github  : @raiane-oliveira
#
## Applets : Quick questions to Claude (via ask_ai.sh)

theme="$HOME/.config/rofi/launchers/type-6/style-5.rasi"
ask_ai="$HOME/dotfiles/scripts/ask_ai.sh"

answer_max_lines=18
answer_wrap_width=102

# Cada entrada do histórico é um arquivo nomeado pelo timestamp: 1ª linha é a pergunta, o resto é a resposta
history_dir="${XDG_CACHE_HOME:-$HOME/.cache}/rofi-ask-ai/history"
history_limit=5
history_marker="󰋚  "

hints="<tt><b>Ctrl+Y</b></tt>  Copiar resposta
<tt><b>Ctrl+N</b></tt>  Nova pergunta
<tt><b>Esc   </b></tt>  Fechar

<tt><b>j/k   </b></tt>  Rolar"

# Converte o markdown básico da resposta em pango markup, renderizado pelas linhas do rofi (-markup-rows)
markdown_to_pango() {
  sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' \
    -e 's/\*\*\([^*]*\)\*\*/<b>\1<\/b>/g' \
    -e 's/`\([^`]*\)`/<tt>\1<\/tt>/g' \
    -e 's/\*\([^* ][^*]*\)\*/<i>\1<\/i>/g' \
    -e 's/^#\+ \+\(.*\)$/<b>\1<\/b>/' \
    -e 's/^\( *\)[-*] /\1• /'
}

history_files() {
  [[ -d "$history_dir" ]] || return 0
  find "$history_dir" -maxdepth 1 -type f -printf '%f\n' | sort -rn | sed "s|^|$history_dir/|"
}

prune_history() {
  history_files | tail -n +"$((history_limit + 1))" | xargs -r rm -f --
}

save_history() {
  local question="$1" answer="$2"
  [[ -z "$answer" ]] && return
  mkdir -p "$history_dir"
  printf '%s\n%s\n' "$question" "$answer" >"$history_dir/$(date +%s%N)"
  prune_history
}

# Imprime o arquivo do histórico cuja pergunta é exibida como $1 na lista do rofi
find_history_entry() {
  local selected="${1#"$history_marker"}" file
  while read -r file; do
    if [[ "$(head -n 1 "$file")" == "$selected" ]]; then
      printf '%s' "$file"
      return 0
    fi
  done < <(history_files)
  return 1
}

# Enter envia o texto digitado mesmo quando ele coincide com uma pergunta do histórico;
# só o clique (ou Ctrl+Enter) abre uma entrada do histórico
ask_question() {
  local placeholder="${1:-Pergunte algo...}" entries
  entries="$(history_files | xargs -r -I{} head -n 1 {} | sed "s/^/$history_marker/")"

  local children='"inputbar", "dummy"'
  [[ -n "$entries" ]] && children='"inputbar", "listview"'

  printf '%s' "$entries" | rofi -theme "$theme" -dmenu -i -p "Claude" \
    -kb-accept-custom "Return,KP_Enter" -kb-accept-entry "Control+Return" \
    -me-select-entry "" -me-accept-entry "MousePrimary" \
    -theme-str 'window { width: 600px; }' \
    -theme-str 'mainbox { children: [ "imagebox" ]; }' \
    -theme-str "imagebox { spacing: 15px; children: [ $children ]; background-image: url('~/.config/rofi/images/e.jpg', width); }" \
    -theme-str "listview { lines: $history_limit; fixed-height: false; spacing: 5px; }" \
    -theme-str 'element { padding: 6px 10px; }' \
    -theme-str 'element selected.normal { background-color: @background-alt; }' \
    -theme-str 'element-icon { enabled: false; }' \
    -theme-str 'textbox-prompt-colon { str: "󰧑"; }' \
    -theme-str "entry { placeholder: \"$placeholder\"; }"
}

# A resposta vai na listview porque é o único elemento do rofi com rolagem; as ações ficam em atalhos
# (exit codes 10 e 11 de kb-custom-1..2)
show_answer() {
  local answer="$1"
  printf '%s\n' "$answer" | fmt -s -w "$answer_wrap_width" -g "$((answer_wrap_width - 3))" | markdown_to_pango |
    rofi -theme "$theme" -dmenu -no-custom -markup-rows -p "Resposta" -mesg "$hints" \
      -kb-custom-1 "Control+y" -kb-custom-2 "Control+n" \
      -theme-str 'window { width: 1100px; }' \
      -theme-str 'mainbox { children: [ "answerbox", "listbox" ]; }' \
      -theme-str 'answerbox { orientation: vertical; spacing: 20px; padding: 20px; width: 800px; expand: false; background-color: transparent; children: [ "inputbar", "listview" ]; }' \
      -theme-str 'listbox { children: [ "message" ]; }' \
      -theme-str 'message { expand: true; }' \
      -theme-str 'inputbar { children: [ "textbox-prompt-colon", "prompt" ]; }' \
      -theme-str 'textbox-prompt-colon { str: "󰧑"; }' \
      -theme-str 'prompt { background-color: inherit; text-color: inherit; }' \
      -theme-str 'textbox { expand: true; vertical-align: 0.0; padding: 15px 15px 25px 15px; }' \
      -theme-str "listview { lines: $answer_max_lines; fixed-height: false; scrollbar: true; spacing: 0px; padding: 15px; border-radius: 10px; background-color: @background-alt; }" \
      -theme-str 'scrollbar { handle-width: 4px; handle-color: @selected; background-color: transparent; }' \
      -theme-str 'element { padding: 2px 0px; border-radius: 0px; }' \
      -theme-str 'element selected.normal { background-color: transparent; }' \
      -theme-str 'element-icon { enabled: false; }' \
      >/dev/null
  return $?
}

run_question() {
  notify-send -t 3000 "Claude" "Pensando..."
  "$ask_ai" --quiet --no-save "$1"
}

main() {
  local question answer history_entry

  prune_history

  while true; do
    question="$(ask_question)"
    [[ -z "$question" ]] && exit 0

    if [[ "$question" == "$history_marker"* ]] && history_entry="$(find_history_entry "$question")"; then
      answer="$(tail -n +2 "$history_entry")"
    else
      answer="$(run_question "$question")"
      save_history "$question" "$answer"
    fi

    show_answer "$answer"
    case $? in
    10)
      printf '%s' "$answer" | wl-copy
      notify-send -t 2000 "Claude" "Resposta copiada"
      exit 0
      ;;
    11) ;;
    *) exit 0 ;;
    esac
  done
}

main
