#!/usr/bin/python3
"""Baixa uma fanfic do AO3 em HTML, converte em EPUB e, se desejado, envia ao Kindle."""

import argparse
import getpass
import json
import re
import shutil
import smtplib
import subprocess
import sys
import tempfile
import time
from email.message import EmailMessage
from html import unescape
from pathlib import Path

BROWSER = "helium-browser"
CONFIG = Path.home() / ".config/ao3kindle/config.json"
LIBRARY = Path.home() / "BibliotecaCalibre"
SECRET = ["service", "ao3kindle"]
WORK_URL = re.compile(r"(?:archiveofourown\.org|ao3\.org)/(?:collections/[^/\s]+/)?works/(\d+)")
CHAPTER_HEADINGS = "//h:h2[re:test(@class, 'heading')]"
LANGUAGES = {
    "English": "en",
    "Português brasileiro": "pt-BR",
    "Português europeu": "pt-PT",
    "Español": "es",
    "Français": "fr",
    "Deutsch": "de",
    "Italiano": "it",
    "Polski": "pl",
    "Русский": "ru",
    "日本語": "ja",
    "한국어": "ko",
    "中文-普通话 國語": "zh",
}
MAX_ATTACHMENT = 18 * 1024 * 1024  # base64 aumenta o anexo em ~37% e o Gmail aceita 25 MB


def ask(question, default=""):
    suffix = f" [{default}]" if default else ""
    return input(f"{question}{suffix}: ").strip() or default


def ask_yes_no(question):
    while True:
        answer = input(f"{question} (y/n): ").strip().lower()
        if answer in ("y", "yes", "s", "sim"):
            return True
        if answer in ("n", "no", "nao", "não"):
            return False


def smtp_login(config, password):
    server = smtplib.SMTP(config["host"], config["port"], timeout=60)
    try:
        server.starttls()
        server.login(config["sender"], password)
    except BaseException:
        server.close()
        raise
    return server


def configure():
    config = {
        "sender": ask("Seu e-mail (remetente aprovado na Amazon)"),
        "kindle": ask("E-mail do seu Kindle (...@kindle.com)"),
        "host": ask("Servidor SMTP", "smtp.gmail.com"),
        "port": int(ask("Porta SMTP (STARTTLS)", "587")),
    }
    if "@" not in config["sender"] or "@" not in config["kindle"]:
        sys.exit("Erro: endereço de e-mail inválido.")
    password = getpass.getpass("Senha de app (não aparece ao digitar): ")
    if config["host"] == "smtp.gmail.com":
        password = "".join(password.split())

    print("Testando o login...")
    smtp_login(config, password).quit()

    subprocess.run(
        ["secret-tool", "store", "--label=ao3kindle", *SECRET],
        input=password, text=True, check=True,
    )
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(config, indent=2))
    print("Tudo certo! Configuração salva.")


def load_credentials():
    lookup = subprocess.run(["secret-tool", "lookup", *SECRET], capture_output=True, text=True)
    if not CONFIG.exists() or not lookup.stdout:
        sys.exit("O envio ainda não foi configurado. Rode: ao3kindle --configurar")
    return json.loads(CONFIG.read_text()), lookup.stdout.rstrip("\n")


def work_id_of(html):
    match = WORK_URL.search(html)
    return match and match[1]


def close_download_window(work_id):
    # O modo --app do Helium dá à janela uma classe derivada do endereço aberto.
    window_class = f"chrome-archiveofourown.org__downloads_{work_id}_work.html-"
    try:
        clients = json.loads(subprocess.check_output(["hyprctl", "clients", "-j"]))
    except (OSError, ValueError, subprocess.CalledProcessError):
        return
    for window in clients:
        if window["class"].startswith(window_class):
            selector = f'{{ window = "address:{window["address"]}" }}'
            subprocess.run(
                ["hyprctl", "dispatch", f"hl.dsp.window.close({selector})"],
                stdout=subprocess.DEVNULL,
            )


def download(work_id, folder, timeout):
    # O AO3 bloqueia downloads feitos por programas, então quem baixa é o navegador.
    before = {path: path.stat().st_mtime_ns for path in folder.glob("*.html")}
    # Sem XDG_SESSION_TYPE, como nos serviços do systemd, o Helium abriria em X11 com outra classe.
    subprocess.Popen(
        [
            BROWSER, "--ozone-platform=wayland",
            f"--app=https://archiveofourown.org/downloads/{work_id}/work.html",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )
    print(f"Download aberto no Helium. Aguardando o arquivo em {folder}...")

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for path in folder.glob("*.html"):
            try:
                if before.get(path) == path.stat().st_mtime_ns:
                    continue
                html = path.read_text(encoding="utf-8", errors="replace")
            except FileNotFoundError:
                continue
            if "</html>" in html[-200:] and work_id_of(html) == work_id:
                close_download_window(work_id)
                return path
        time.sleep(1)
    sys.exit(
        "Erro: o arquivo não chegou. Veja se o navegador mostrou algum aviso do AO3.\n"
        "Se você baixar o HTML manualmente, rode: ao3kindle --html ARQUIVO"
    )


def read_metadata(html):
    def text(fragment):
        return " ".join(unescape(re.sub(r"<[^>]+>", "", fragment)).split())

    title = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    byline = re.search(r'<div class="byline">(.*?)</div>', html, re.S)
    language = re.search(r"<dt>Language:</dt>\s*<dd>(.*?)</dd>", html, re.S)
    authors = re.findall(r'<a rel="author"[^>]*>(.*?)</a>', byline[1], re.S) if byline else []
    return {
        "title": text(title[1]) if title else "Sem título",
        "authors": " & ".join(text(author).replace("&", "&&") for author in authors) or "Anonymous",
        "language": LANGUAGES.get(text(language[1]) if language else "", "und"),
    }


def convert(html_path, temp):
    html = html_path.read_text(encoding="utf-8", errors="replace")
    metadata = read_metadata(html)
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", f"{metadata['title']} - {metadata['authors']}")
    epub = LIBRARY / f"{name[:80].strip(' .')}.epub"

    print(f"Convertendo: {metadata['title']} ({metadata['authors']})")
    # O nome deste arquivo vai para dentro do EPUB, e o Kindle pode perder o índice
    # se houver espaços no nome ou se um item apontar para um título oculto.
    source = temp / "fanfic.html"
    source.write_text(
        re.sub(r"\.toc-heading\s*\{\s*display:\s*none;?\s*\}", ".toc-heading { text-align: center; }", html),
        encoding="utf-8",
    )
    result = subprocess.run(
        [
            "ebook-convert", source, epub,
            "--output-profile=kindle",
            f"--chapter={CHAPTER_HEADINGS}",
            f"--level1-toc={CHAPTER_HEADINGS}",
            "--epub-inline-toc",
            "--toc-title=Capítulos",
            f"--title={metadata['title']}",
            f"--authors={metadata['authors']}",
            f"--language={metadata['language']}",
        ],
        capture_output=True, text=True,
    )
    if result.returncode:
        sys.exit(f"Erro na conversão:\n{result.stdout[-2000:]}{result.stderr[-2000:]}")
    print(f"EPUB salvo em: {epub}")
    return epub


def send(epub, config, password):
    if epub.stat().st_size > MAX_ATTACHMENT:
        sys.exit("Erro: o EPUB é grande demais para enviar por e-mail.")
    message = EmailMessage()
    message["From"] = config["sender"]
    message["To"] = config["kindle"]
    message["Subject"] = epub.stem
    message.set_content("Enviado por ao3kindle.")
    message.add_attachment(
        epub.read_bytes(), maintype="application", subtype="epub+zip", filename=epub.name
    )
    print(f"Enviando para {config['kindle']}...")
    with smtp_login(config, password) as server:
        server.send_message(message)
    print("Enviado! Deve aparecer no Kindle em alguns minutos.")


def main():
    parser = argparse.ArgumentParser(prog="ao3kindle", description=__doc__)
    parser.add_argument("link", nargs="?", help="link da fanfic no AO3")
    parser.add_argument("--html", type=Path, metavar="ARQUIVO", help="usa um HTML do AO3 já baixado")
    parser.add_argument("--configurar", action="store_true", help="configura o envio por e-mail")
    parser.add_argument("--espera", type=int, default=180, metavar="SEGUNDOS",
                        help="tempo máximo de espera pelo download (padrão: 180)")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("-y", "--enviar", dest="send", action="store_true", default=None,
                        help="envia ao Kindle sem perguntar")
    choice.add_argument("-n", "--nao-enviar", dest="send", action="store_false",
                        help="não envia e não pergunta")
    args = parser.parse_args()

    if args.configurar:
        return configure()
    if args.html:
        if not args.html.is_file():
            sys.exit(f"Erro: arquivo não encontrado: {args.html}")
    else:
        work_id = work_id_of(args.link or ask("Link da fanfic"))
        if not work_id:
            sys.exit("Erro: link inválido. Exemplo: https://archiveofourown.org/works/12345")

    should_send = ask_yes_no("Enviar para o Kindle?") if args.send is None else args.send
    credentials = load_credentials() if should_send else None

    with tempfile.TemporaryDirectory(prefix="ao3kindle-") as temp:
        temp = Path(temp)
        html_path = args.html
        if not html_path:
            folder = Path(subprocess.check_output(["xdg-user-dir", "DOWNLOAD"], text=True).strip())
            html_path = shutil.move(download(work_id, folder, args.espera), temp / "original.html")
        epub = convert(html_path, temp)
    if credentials:
        send(epub, *credentials)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nCancelado.")
    except smtplib.SMTPAuthenticationError:
        sys.exit("Erro: login recusado. No Gmail, use uma senha de app, não a senha normal.")
    except (smtplib.SMTPException, OSError) as error:
        sys.exit(f"Erro: {error}")
