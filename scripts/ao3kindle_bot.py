#!/usr/bin/python3 -B
"""Bot do Telegram que recebe links do AO3 e roda o ao3kindle neste computador."""

import argparse
import getpass
import json
import re
import secrets
import subprocess
import sys
import time
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

from ao3kindle import work_id_of

AO3KINDLE = Path(__file__).resolve().with_name("ao3kindle.py")
CONFIG = Path.home() / ".config/ao3kindle/telegram.json"
SECRET = ["service", "ao3kindle-telegram"]
SERVICE = "ao3kindle-bot.service"
POLL_SECONDS = 50
API_ERRORS = (OSError, HTTPException, ValueError)


def call(token, method, **params):
    request = Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(params).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=POLL_SECONDS + 20) as response:
        return json.load(response)["result"]


def updates(token):
    offset = 0
    while True:
        try:
            batch = call(token, "getUpdates", offset=offset, timeout=POLL_SECONDS,
                         allowed_updates=["message", "callback_query"])
        except API_ERRORS as error:
            print(f"Falha ao consultar o Telegram: {error}", file=sys.stderr, flush=True)
            time.sleep(10)
            continue
        for update in batch:
            offset = update["update_id"] + 1
            yield update


def configure():
    subprocess.run(["systemctl", "--user", "stop", SERVICE], check=True)
    token = getpass.getpass("Token do @BotFather (não aparece ao digitar): ").strip()
    if not re.fullmatch(r"\d+:[\w-]+", token, re.ASCII):
        sys.exit("Erro: isso não parece um token do Telegram.")
    try:
        bot = call(token, "getMe")["username"]
    except API_ERRORS as error:
        sys.exit(f"Erro: o Telegram não aceitou o token ({error}).")

    # O código garante que só quem está neste terminal consiga se vincular ao bot.
    code = secrets.token_hex(8)
    print(f"\nNo celular, envie esta mensagem para @{bot}:\n\n    /start {code}\n")
    print(f"Ou abra: https://t.me/{bot}?start={code}\n\nAguardando...")
    for update in updates(token):
        message = update.get("message", {})
        if message.get("text") == f"/start {code}" and message["chat"]["type"] == "private":
            break

    subprocess.run(
        ["secret-tool", "store", "--label=ao3kindle (Telegram)", *SECRET],
        input=token, text=True, check=True,
    )
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps({"user_id": message["from"]["id"]}))
    call(token, "sendMessage", chat_id=message["chat"]["id"],
         text="Tudo certo! Agora é só me enviar o link de uma fanfic do AO3.")
    subprocess.run(["systemctl", "--user", "restart", SERVICE], check=True)
    print("Conta vinculada e bot iniciado.")


def run_ao3kindle(work_id, send):
    try:
        result = subprocess.run(
            [AO3KINDLE, "-y" if send else "-n", f"https://archiveofourown.org/works/{work_id}"],
            capture_output=True, text=True, timeout=900,
        )
    except subprocess.TimeoutExpired:
        return "❌ Erro: o processo demorou demais e foi interrompido."
    if result.returncode:
        return f"❌ {result.stderr.strip()[-1000:] or 'Erro desconhecido.'}"
    title = re.search(r"^Convertendo: (.*)$", result.stdout, re.M)[1]
    return f"✅ {title}\n" + ("Enviada para o Kindle." if send else "EPUB salvo no computador.")


def handle_message(token, message):
    work_id = work_id_of(message.get("text", ""))
    if not work_id:
        call(token, "sendMessage", chat_id=message["chat"]["id"],
             text="Envie o link de uma fanfic, como https://archiveofourown.org/works/12345")
        return
    call(
        token, "sendMessage", chat_id=message["chat"]["id"], text="Enviar para o Kindle?",
        reply_parameters={"message_id": message["message_id"], "allow_sending_without_reply": True},
        reply_markup={"inline_keyboard": [[
            {"text": "Sim", "callback_data": f"y:{work_id}"},
            {"text": "Não", "callback_data": f"n:{work_id}"},
        ]]},
    )


def handle_choice(token, query, answered):
    try:
        call(token, "answerCallbackQuery", callback_query_id=query["id"])
    except API_ERRORS:
        pass  # O Telegram recusa a confirmação de toques antigos, mas o pedido ainda vale.

    question = {"chat_id": query["message"]["chat"]["id"], "message_id": query["message"]["message_id"]}
    if question["message_id"] in answered:
        return
    answered.add(question["message_id"])
    choice, work_id = query["data"].split(":")
    call(token, "editMessageText", **question, text="⏳ Baixando e convertendo...")
    call(token, "editMessageText", **question, text=run_ao3kindle(work_id, choice == "y"))


def serve():
    lookup = subprocess.run(["secret-tool", "lookup", *SECRET], capture_output=True, text=True)
    token = lookup.stdout.strip()
    if not CONFIG.exists() or not token:
        sys.exit("Bot não configurado ou chaveiro bloqueado. Rode: ao3kindle-bot --configurar")
    user_id = json.loads(CONFIG.read_text())["user_id"]

    answered = set()
    for update in updates(token):
        event = update.get("message") or update.get("callback_query")
        if not event or event.get("from", {}).get("id") != user_id:
            continue
        try:
            if "callback_query" in update:
                handle_choice(token, event, answered)
            elif event["chat"]["type"] == "private":
                handle_message(token, event)
        except API_ERRORS as error:
            print(f"Falha ao responder: {error}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="ao3kindle-bot", description=__doc__)
    parser.add_argument("--configurar", action="store_true", help="vincula o bot à sua conta do Telegram")
    try:
        configure() if parser.parse_args().configurar else serve()
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nCancelado.")
