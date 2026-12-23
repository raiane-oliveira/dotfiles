#!/usr/bin/env python3
"""Remove uma palavra ou frase das mensagens de commit do branch atual.

A busca é literal e diferencia maiúsculas de minúsculas. Somente o texto
informado é removido; espaços e quebras de linha ao redor são mantidos.
"""

import argparse
import os
import subprocess
import sys
import time

# Refs de "git replace" fariam o git devolver um conteúdo diferente do objeto real.
os.environ["GIT_NO_REPLACE_OBJECTS"] = "1"


def git(*args, stdin=None):
    result = subprocess.run(["git", *args], input=stdin, stdout=subprocess.PIPE)
    if result.returncode:
        sys.exit(f"Erro: 'git {args[0]}' falhou.")
    return result.stdout


def read_commits(shas):
    data = git("cat-file", "--batch", stdin=b"".join(sha + b"\n" for sha in shas))
    pos = 0
    for sha in shas:
        header_end = data.index(b"\n", pos)
        size = int(data[pos:header_end].split()[2])
        start = header_end + 1
        headers, _, message = data[start : start + size].partition(b"\n\n")
        yield sha, headers, message
        pos = start + size + 1


def rewrite_headers(headers, new_shas):
    lines = []
    in_signature = False
    for line in headers.split(b"\n"):
        if line.startswith(b" "):
            if in_signature:
                continue
        else:
            key, _, value = line.partition(b" ")
            # A assinatura cobre o conteúdo original e fica inválida após a reescrita.
            in_signature = key in (b"gpgsig", b"gpgsig-sha256")
            if in_signature:
                continue
            if key == b"parent":
                line = b"parent " + new_shas.get(value, value)
        lines.append(line)
    return b"\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("texto", help="palavra ou frase a remover")
    parser.add_argument(
        "-n", "--dry-run", action="store_true", help="só lista os commits afetados"
    )
    parser.add_argument("-y", "--yes", action="store_true", help="não pede confirmação")
    args = parser.parse_args()

    phrase = os.fsencode(args.texto)
    if not phrase.strip():
        parser.error("o texto não pode ser vazio")

    if git("rev-parse", "--is-shallow-repository").strip() == b"true":
        sys.exit("Erro: clone raso. Rode 'git fetch --unshallow' antes.")

    branch = git("symbolic-ref", "HEAD").strip().decode()
    old_head = git("rev-parse", "--verify", "HEAD").strip()
    shas = git("rev-list", "--topo-order", "--reverse", old_head.decode()).split()
    commits = list(read_commits(shas))

    matches = [(sha, msg) for sha, _, msg in commits if phrase in msg]
    if not matches:
        print("Nenhum commit contém o texto informado.")
        return

    for sha, message in matches:
        subject = message.lstrip().split(b"\n", 1)[0].decode(errors="replace")
        print(f"{sha[:10].decode()}  {subject}")
    print(f"\n{len(matches)} commit(s) contêm o texto.")

    empty = [sha for sha, msg in matches if not msg.replace(phrase, b"").strip()]
    if empty:
        names = ", ".join(sha[:10].decode() for sha in empty)
        sys.exit(f"Erro: estes commits ficariam sem mensagem: {names}")

    if args.dry_run:
        return

    if not args.yes:
        print("Os hashes desses commits e de todos os seus descendentes vão mudar.")
        try:
            answer = input("Reescrever o histórico? [s/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("s", "sim"):
            sys.exit("Cancelado.")

    new_shas = {}
    for sha, headers, message in commits:
        parents = [
            line[7:] for line in headers.split(b"\n") if line.startswith(b"parent ")
        ]
        if phrase not in message and not any(p in new_shas for p in parents):
            continue
        content = (
            rewrite_headers(headers, new_shas)
            + b"\n\n"
            + message.replace(phrase, b"")
        )
        new_shas[sha] = git(
            "hash-object", "-t", "commit", "-w", "--stdin", stdin=content
        ).strip()

    backup = f"refs/backup/strip-message-{time.strftime('%Y%m%d-%H%M%S')}"
    old = old_head.decode()
    git("update-ref", backup, old, "")
    git("update-ref", "-m", "strip-message", branch, new_shas[old_head].decode(), old)

    print(f"{len(new_shas)} commit(s) reescrito(s) em {branch}.")
    print(f"Para desfazer: git update-ref {branch} {backup}")


if __name__ == "__main__":
    main()
