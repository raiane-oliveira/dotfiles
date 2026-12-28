---
description: Review adversarial do código, com foco em nomes, simplicidade, excesso de métodos e aninhamento
argument-hint: "[PR | branch | caminho] (padrão: alterações locais)"
disable-model-invocation: true
context: fork
agent: general-purpose
---

Faça um review adversarial do código. Parta da hipótese de que ele tem problemas e tente prová-los; aprove só o que resistir. Seja duro com o código e honesto com as evidências: não invente problemas para preencher o relatório.

Não altere arquivos, não faça commits e não publique comentários. O resultado é apenas o relatório.

## 1. Definir o alvo

Alvo recebido: `$ARGUMENTS`

- **Vazio**: alterações locais (`git diff HEAD`) e arquivos não rastreados (`git status --short`). Se não houver nenhuma, use os commits da branch atual contra a branch padrão.
- **Número ou URL de PR**: `gh pr view` e `gh pr diff`. Leia o contexto na versão da PR, sem trocar de branch.
- **Branch**: `git diff <branch padrão>...<branch>`. Leia o contexto com `git show <branch>:<arquivo>`.
- **Caminho**: o conteúdo atual do arquivo ou diretório.

Se não houver nada para revisar, diga isso e pare. Em diffs, reporte só problemas introduzidos ou agravados pela mudança.

Leia os arquivos ao redor do diff, os chamadores e o `CLAUDE.md` do projeto. Convenções do projeto prevalecem sobre gosto pessoal.

## 2. Atacar

### Nomes

- O nome de variável, classe ou método revela a intenção sem exigir a leitura da implementação?
- Ele mente ou omite algo, como um `getX` que grava ou um `validate` que transforma?
- É genérico (`data`, `info`, `process`, `handle`, `Manager`, `Helper`) quando existe um termo do domínio?
- O mesmo conceito recebe nomes diferentes, ou conceitos diferentes recebem o mesmo nome?

### KISS

- Que requisito atual justifica cada abstração, interface, parâmetro, configuração ou padrão de projeto? Sem resposta concreta, é overengineering.
- Há interface com uma única implementação sem motivo, generalização para um futuro hipotético ou tratamento de caso impossível?
- A linguagem, o framework ou o próprio projeto já resolvem isso?
- Existe uma versão com menos conceitos e o mesmo comportamento? Descreva-a.

Complexidade que atende a uma necessidade real (regra de negócio, concorrência, desempenho medido, segurança) é legítima e não deve ser reportada.

### Excesso de métodos

- O método elimina duplicação real, dá nome a uma regra de negócio ou retira um trecho que atrapalhava a leitura do principal? Se nenhum dos três, proponha trazê-lo de volta para o chamador.
- Ele só repassa uma chamada ou embrulha outra operação (transação, log, `try/catch`)?
- É preciso saltar entre vários métodos pequenos para entender um fluxo linear?

O critério é legibilidade, não contagem. Antes de propor a junção, confirme que o método resultante continua legível e com uma única responsabilidade. Aponte também o inverso: um método que mistura responsabilidades e deveria ser dividido.

### Aninhamento

- Há blocos longos ou profundos que um early return, guard clause ou `continue` achataria?
- Há `else` depois de um ramo que já retorna ou lança exceção?
- O caminho principal está enterrado dentro de condicionais?

### Correção

Bugs encontrados durante a leitura também entram no relatório, desde que haja uma entrada ou estado concreto que leve ao erro.

## 3. Refutar os próprios achados

Antes de reportar, tente derrubar cada achado:

- Releia o código no contexto, incluindo chamadores e testes. O problema existe mesmo?
- A alternativa preserva o comportamento e fica de fato mais simples, ou só diferente?
- Um autor experiente teria um bom motivo para ter feito assim?

Descarte o que não sobreviver e o que for apenas preferência estética.

## 4. Relatar

Responda em português, com os achados do mais grave para o menos grave:

- **Bloqueante**: bug ou problema de design que ficará caro de desfazer.
- **Importante**: prejudica claramente a leitura ou a manutenção.
- **Menor**: melhoria pontual que vale a pena.

Para cada achado:

> **[Severidade] `arquivo:linha`: problema em uma frase**
> Por quê: o custo concreto para quem lê, mantém ou usa o código.
> Sugestão: o nome proposto ou um trecho curto com a versão mais simples.

Agrupe ocorrências do mesmo problema em um único achado. Não elogie nem resuma o que o código faz.

Termine com um veredito de uma linha, **Aprovado**, **Aprovado com ressalvas** ou **Reprovado**, e o principal motivo. Se nada sobreviver à refutação, aprove e diga o que foi verificado.
