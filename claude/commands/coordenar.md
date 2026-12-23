---
description: Coordena agentes em worktrees do herdr para resolver issues do GitHub
argument-hint: <issue> [issue...]
disable-model-invocation: true
---

Coordene a resolução das issues `$ARGUMENTS` do repositório atual. Você coordena e revisa; quem implementa são os agentes.

Se nenhuma issue for informada, mostre o uso `/coordenar <issue> [issue...]` e pare. Carregue a skill `herdr` antes de começar. Se `HERDR_ENV` não for `1`, avise que é preciso rodar dentro de um pane do herdr e pare.

## Regras

- No máximo 2 agentes simultâneos, um por issue, cada um no próprio worktree.
- Nunca ponha dois agentes no mesmo módulo ao mesmo tempo.
- Nunca faça merge sem aprovação explícita do usuário para aquela PR.
- Se um agente ficar `blocked`, mostre a pergunta ao usuário. Não responda por ele.
- Só remova worktrees criados nesta execução, depois do merge, e nunca com `--force`.

## 1. Planejar

Leia cada issue com `gh issue view`. Identifique dependências, módulos afetados e, para cada uma, uma implementação similar já mergeada. Mostre a ordem, o modelo de cada agente (`opus` para mudança de comportamento, `sonnet` para trabalho mecânico) e espere a confirmação do usuário.

## 2. Executar cada issue

1. Atualize as referências com `git fetch` e crie o worktree com `herdr worktree create --cwd "$PWD" --branch <tipo>/issue-<n> --base origin/<branch padrão> --no-focus`.
2. Leia o ID do pane na resposta JSON. Não deduza IDs.
3. Inicie o agente com `herdr agent start issue-<n> --kind claude --pane <id> -- --model <modelo>`.
4. Envie a tarefa com `herdr agent prompt issue-<n> "<tarefa>"`, incluindo:
   - objetivo e critérios de aceite;
   - a implementação de referência e os primeiros arquivos a ler;
   - o módulo ao qual a mudança deve se limitar;
   - a instrução de escrever testes, rodar só os testes afetados e fazer commit na própria branch, sem push.
5. Acompanhe com `herdr agent wait issue-<n>` e leia o resultado com `herdr agent read`.

## 3. Revisar e integrar

Quando um agente terminar:

1. Revise o diff da branch contra a base e os critérios de aceite. Devolva problemas ao mesmo agente.
2. Faça push da branch, abra a PR e acompanhe o CI.
3. Com o CI verde, apresente um resumo com o link e peça a aprovação do merge.
4. Após o merge, peça aos agentes ativos que atualizem suas branches com a base e inicie a próxima issue liberada.

Integre cada PR assim que estiver pronta, sem acumular merges para o final. Ao terminar, liste as PRs, o que ficou pendente e os worktrees ainda abertos.
