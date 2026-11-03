# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.24.2",
#     "z3-solver",
# ]
# ///

import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##TP1.1 - JOGO DA VIDA COM ESPAÇO DE ESTADOS FINITO
    * [Miguel Gonçalves] ([110879])
    * [Tiago Du] ([112235])
    """)
    return


@app.cell
def _():
    import marimo as mo
    import random

    return mo, random


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Jogo da Vida como Máquina de Estados Finita

    ## Problema

    O Jogo da Vida de Conway é um autómato celular. Neste problema as regras
    são modificadas para usar um espaço de estados finito:

    * Existe uma grelha de $N \times N$ células booleanas (morta $=0$, viva
      $=1$), com $N > 16$, a que chamamos células **normais**.
    * No estado inicial só estão vivas as células normais com $i, j \le 3$.
      O **estado de erro** é aquele em que todas as células normais estão
      mortas.
    * Existem $2N+1$ células **iniciais** (um dos índices é $0$), com valores
      constantes gerados aleatoriamente com probabilidade $1/2$ de estarem
      vivas, e $2N+3$ células **finais** (um dos índices é $N+1$), constantemente
      mortas.
    * As células normais seguem a regra **B3|S23**: uma célula nasce com
      exatamente 3 vizinhos vivos e sobrevive com 2 ou 3. Duas células são
      vizinhas sse $\max(|i_0-i_1|, |j_0-j_1|) = 1$.

    Pretende-se construir uma FSM que represente o autómato, em duas
    interpretações das transições, e verificar duas propriedades:

    1. Nunca se alcança o estado de erro.
    2. Nenhuma célula normal está permanentemente morta ou permanentemente viva.

    ## Abordagem

    **Estado.** Um estado é a valuação das $N^2$ células normais. As células
    iniciais são variáveis livres no estado inicial e **constantes** ao longo da
    execução, e as finais nunca precisam de ser guardadas porque valem sempre $0$.
    Deixar as iniciais livres modela o sorteio aleatório: se existir uma
    escolha delas que viole uma propriedade, existe um contra-exemplo.

    **Duas relações de transição.** O parâmetro `MODO` seleciona uma delas:

    * `"async"`: em cada transição **uma e só uma** célula normal muda de
      valor. A célula escolhida tem de ser uma que, pela regra, queira mudar.
      Se nenhuma quiser mudar, o estado repete-se, para a relação ser total.
    * `"sync"`: **todas** as células normais mudam em simultâneo, segundo a regra.

    **Verificação.** Usa-se *Bounded Model Checking* com o Z3. Desdobra-se a
    relação de transição até $k$ passos e pergunta-se ao solver se existe uma
    execução que atinja um estado indesejado. A profundidade $k$ aumenta
    passo a passo, por isso o primeiro contra-exemplo encontrado é o mais curto.

    **Contadores.** A regra precisa de saber quantos vizinhos estão vivos. Em
    vez de restrições aritméticas, que tornam o Z3 muito lento, usa-se um
    contador unário só com `And` e `Or`.

    ## Correspondência com o enunciado

    | Requisito | Nome neste notebook |
    |---|---|
    | a) estado, células normais, iniciais e finais | `NORMAIS`, `INICIAIS`, `FINAIS`, `estado_inicial` |
    | a) regra B3\|S23 e vizinhança | `regra`, `vizinhas`, `proximo_valor` |
    | a.i) transição assíncrona | `sucessores(..., "async")`, `trans` (BMC) |
    | a.ii) transição síncrona | `sucessores(..., "sync")`, `trans` (BMC) |
    | parâmetro que seleciona a relação | `MODO` |
    | b.i) nunca se alcança o erro | `erro`, `bmc` |
    | b.ii) células nunca permanentemente mortas/vivas | `bmc`, `contra_exemplos` |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Parâmetros

    Todos os parâmetros do modelo ficam num único sítio.

    * `N`: dimensão da grelha (o enunciado exige $N > 16$).
    * `MODO`: `"async"` (uma célula por transição) ou `"sync"` (todas em simultâneo).
      É o parâmetro pedido no enunciado para selecionar a relação de transição.
    * `K`: profundidade máxima do BMC.
    * `TIMEOUT_MS`: limite de tempo por chamada ao solver, em milissegundos.
    """)
    return


@app.cell
def _():
    N = 17
    MODO = "async"  # "async" | "sync"
    K = 12
    TIMEOUT_MS = 60000

    assert N > 16
    assert MODO in ("async", "sync")
    return K, MODO, N, TIMEOUT_MS


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Geometria da grelha

    Os índices vão de $0$ a $N+1$. Fica assim:

    * **normais**: $1 \le i,j \le N$ ($N^2$ células);
    * **iniciais**: $i=0$ ou $j=0$, com o outro índice em $[0, N]$ ($2N+1$ células);
    * **finais**: algum índice igual a $N+1$ ($2N+3$ células).

    Os três grupos cobrem a moldura da grelha sem se sobreporem. A função
    `vizinhas` devolve as 8 células a distância de Chebyshev 1, que são as que
    entram na contagem da regra.
    """)
    return


@app.cell
def _(N):
    NORMAIS = [(i, j) for i in range(1, N + 1) for j in range(1, N + 1)]
    INICIAIS = [
        (i, j) for i in range(N + 1) for j in range(N + 1) if i == 0 or j == 0
    ]
    FINAIS = [
        (i, j) for i in range(N + 2) for j in range(N + 2) if i == N + 1 or j == N + 1
    ]

    def vizinhas(i, j):
        return [
            (a, b)
            for a in (i - 1, i, i + 1)
            for b in (j - 1, j, j + 1)
            if (a, b) != (i, j)
        ]

    return FINAIS, INICIAIS, NORMAIS, vizinhas


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Regra B3|S23 e estado inicial

    * `regra(viva, n)`: devolve o próximo valor de uma célula, dado o valor atual
      e o número `n` de vizinhos vivos. Nasce com $n=3$; sobrevive com $n \in \{2,3\}$.
    * `valor(est, ini, c)`: lê qualquer célula $(i,j)$ com $0 \le i,j \le N+1$.
      As finais valem sempre `False`, as iniciais vêm do dicionário `ini`
      (constante) e as normais vêm do estado `est`.
    * `proximo_valor`: aplica a regra a uma célula normal.
    * `estado_inicial`: só estão vivas as normais com $i,j \le 3$.
    * `erro`: o estado de erro é aquele em que todas as normais estão mortas.
    """)
    return


@app.cell
def _(N, NORMAIS, vizinhas):
    def regra(viva, n):
        return n == 3 or (viva and n in (2, 3))

    def valor(est, ini, c):
        i, j = c
        if i == N + 1 or j == N + 1:
            return False  # finais
        if i == 0 or j == 0:
            return ini[c]  # iniciais
        return est[c]  # normais

    def proximo_valor(est, ini, c):
        n = sum(valor(est, ini, v) for v in vizinhas(*c))
        return regra(est[c], n)

    def estado_inicial():
        return {c: (c[0] <= 3 and c[1] <= 3) for c in NORMAIS}

    def erro(est):
        return not any(est.values())

    return erro, estado_inicial, proximo_valor, regra


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Relação de transição

    `sucessores(est, ini, modo)` devolve a lista de todos os estados seguintes
    possíveis. É aqui que o parâmetro `modo` escolhe entre as duas interpretações.

    * **`"sync"`**: a relação é determinista. Calcula-se `proximo_valor` para
      todas as células e devolve-se um único estado.
    * **`"async"`**: calcula-se quais as células cujo valor *mudaria*
      (`mudam`) e gera-se um sucessor por cada uma, em que só essa célula
      muda. A relação é não determinista. Se `mudam` for vazio, o estado é um
      ponto fixo e devolve-se ele próprio, o que torna a relação total.
    """)
    return


@app.cell
def _(NORMAIS, proximo_valor):
    def sucessores(est, ini, modo):
        prox = {c: proximo_valor(est, ini, c) for c in NORMAIS}
        if modo == "sync":
            return [prox]
        mudam = [c for c in NORMAIS if prox[c] != est[c]]
        if not mudam:
            return [dict(est)]
        saida = []
        for c in mudam:
            e = dict(est)
            e[c] = prox[c]
            saida.append(e)
        return saida

    return (sucessores,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Testes ao modelo

    Verifica-se que:

    * a geometria tem $N^2$ normais, $2N+1$ iniciais e $2N+3$ finais, sem sobreposições;
    * a regra B3|S23 dá o resultado esperado para todas as combinações
      (valor atual, número de vizinhos);
    * no modo `"async"` cada sucessor difere do estado em **exatamente uma** célula;
    * no modo `"sync"` existe **um único** sucessor, e é o que se obtém mudando todas;
    * a relação é total: um ponto fixo tem como sucessor ele próprio.
    """)
    return


@app.cell
def _(
    FINAIS,
    INICIAIS,
    N,
    NORMAIS,
    estado_inicial,
    mo,
    proximo_valor,
    random,
    regra,
    sucessores,
):
    _rng = random.Random(0)
    _ini = {c: _rng.random() < 0.5 for c in INICIAIS}
    _e0 = estado_inicial()

    _geom = (
        len(NORMAIS) == N * N
        and len(INICIAIS) == 2 * N + 1
        and len(FINAIS) == 2 * N + 3
        and not (set(NORMAIS) & set(INICIAIS))
        and not (set(NORMAIS) & set(FINAIS))
        and not (set(INICIAIS) & set(FINAIS))
    )
    _regra = all(
        regra(bool(v), n) == ((n == 3) or (v == 1 and n == 2))
        for v in (0, 1)
        for n in range(9)
    )
    _async = all(
        sum(s[c] != _e0[c] for c in NORMAIS) == 1
        for s in sucessores(_e0, _ini, "async")
    )
    _sync_l = sucessores(_e0, _ini, "sync")
    _sync = len(_sync_l) == 1 and all(
        _sync_l[0][c] == proximo_valor(_e0, _ini, c) for c in NORMAIS
    )
    _morto = {c: False for c in NORMAIS}
    _zero = {c: False for c in INICIAIS}
    _total = sucessores(_morto, _zero, "async") == [_morto]

    mo.md(
        "\n".join(
            [
                f"- geometria ($N^2$, $2N+1$, $2N+3$, sem sobreposições): **{_geom}**",
                f"- regra B3|S23 (18 casos): **{_regra}**",
                f"- `async`: cada sucessor muda exatamente uma célula: **{_async}**",
                f"- `sync`: um único sucessor, igual ao cálculo célula a célula: **{_sync}**",
                f"- relação total (ponto fixo repete-se): **{_total}**",
            ]
        )
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Contra-exemplos por simulação

    Antes de usar o solver, mostram-se contra-exemplos concretos, obtidos com o
    modelo executável acima. Servem para confirmar mais tarde o resultado do BMC.

    * **b.i, modo `async`**: com a fronteira toda morta, a sequência de 9
      mortes $(1,2),(2,1),(1,1),(2,3),(2,2),(1,3),(3,1),(3,2),(3,3)$ leva ao
      estado de erro. Em cada passo verifica-se que a célula escolhida está de
      facto autorizada a mudar.
    * **b.i, modo `sync`**: com só a célula inicial $(0,4)$ viva, o estado de
      erro é atingido ao fim de 7 passos.
    * **b.ii, permanentemente viva**: com só $(2,0)$ viva, a célula $(3,3)$ nunca
      morre.
    * **b.ii, permanentemente morta**: com a fronteira toda morta, a célula
      $(N,N)$ nunca nasce.

    Em modo `sync` a execução é determinista, por isso detetam-se ciclos e
    pára-se na primeira repetição.
    """)
    return


@app.cell
def _(
    INICIAIS,
    N,
    NORMAIS,
    erro,
    estado_inicial,
    proximo_valor,
    sucessores,
):
    def contra_exemplos():
        res = {}

        # b.i async
        ini = {c: False for c in INICIAIS}
        est = estado_inicial()
        ordem = [(1, 2), (2, 1), (1, 1), (2, 3), (2, 2), (1, 3), (3, 1), (3, 2), (3, 3)]
        valida = True
        for c in ordem:
            valida = valida and proximo_valor(est, ini, c) != est[c]
            alvo = dict(est)
            alvo[c] = not est[c]
            valida = valida and alvo in sucessores(est, ini, "async")
            est = alvo
        res["async_erro"] = (valida and erro(est), len(ordem))

        # b.i sync
        ini = {c: c == (0, 4) for c in INICIAIS}
        est = estado_inicial()
        t = 0
        while not erro(est) and t < 50:
            est = sucessores(est, ini, "sync")[0]
            t += 1
        res["sync_erro"] = (erro(est), t)

        # b.ii sync, permanentemente viva
        ini = {c: c == (2, 0) for c in INICIAIS}
        est = estado_inicial()
        vistos = set()
        sempre = {c: True for c in NORMAIS}
        while tuple(sorted(est.items())) not in vistos:
            vistos.add(tuple(sorted(est.items())))
            for c in NORMAIS:
                sempre[c] = sempre[c] and est[c]
            est = sucessores(est, ini, "sync")[0]
        res["sync_viva"] = [c for c in NORMAIS if sempre[c]]

        # b.ii sync, permanentemente morta
        ini = {c: False for c in INICIAIS}
        est = estado_inicial()
        vistos = set()
        alguma = {c: False for c in NORMAIS}
        while tuple(sorted(est.items())) not in vistos:
            vistos.add(tuple(sorted(est.items())))
            for c in NORMAIS:
                alguma[c] = alguma[c] or est[c]
            est = sucessores(est, ini, "sync")[0]
        res["sync_morta"] = not alguma[(N, N)]
        return res

    return (contra_exemplos,)


@app.cell
def _(contra_exemplos, mo):
    _r = contra_exemplos()
    mo.md(
        "\n".join(
            [
                f"- b.i `async`: erro alcançado após **{_r['async_erro'][1]}** transições: **{_r['async_erro'][0]}**",
                f"- b.i `sync`: erro alcançado no passo **{_r['sync_erro'][1]}**: **{_r['sync_erro'][0]}**",
                f"- b.ii `sync`: células permanentemente vivas com só $(2,0)$ viva: **{_r['sync_viva']}**",
                f"- b.ii `sync`: $(N,N)$ permanentemente morta com a fronteira morta: **{_r['sync_morta']}**",
            ]
        )
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Verificação com BMC (Z3)

    ### Contador unário

    `contador_ge(lits, AND, OR, TRUE)` recebe os 8 literais dos vizinhos e
    devolve `ge`, em que `ge[k]` significa "pelo menos $k$ vizinhos vivos".
    Constrói-se somando um literal de cada vez: com o novo literal $x$,
    $ge'_k = ge_k \lor (ge_{k-1} \land x)$. Só usa `And` e `Or`, por isso
    passa diretamente a SAT. Depois, "exatamente 3" é $ge_3 \land \lnot ge_4$ e
    "exatamente 2" é $ge_2 \land \lnot ge_3$. As operações são passadas como
    argumentos para se poder testar a lógica com booleanos normais de Python.

    ### Variáveis e restrições

    * `S[t][c]`: valor da célula normal `c` no instante `t`.
    * `ini[c]`: células iniciais, uma só variável por célula, **partilhada por
      todos os instantes** (são constantes). O Z3 escolhe-as livremente.
    * Instante $0$: só estão vivas as normais com $i,j \le 3$.
    * `prox(s, c)`: o valor que a regra B3|S23 dá à célula `c` no estado `s`.

    ### Relação de transição `trans`

    * **`sync`**: `s2[c] == prox(s, c)` para todas as células.
    * **`async`**: usam-se variáveis auxiliares `esc[c]` ("a célula `c` é a
      escolhida") e `pre[c]` ("alguma célula até `c` foi escolhida"), por
      ordem fixa das células. Impõe-se:
        * só pode ser escolhida uma célula que queira mudar;
        * no máximo uma escolhida (se `esc[c]` então não havia nenhuma antes);
        * pelo menos uma, se alguma célula quiser mudar; senão o estado
          repete-se (ponto fixo);
        * a escolhida recebe `prox`; as outras mantêm o valor.

    ### BMC incremental

    `verificar` cria todas as variáveis até `kmax`, e para $k=0,1,\dots$
    acrescenta a transição $k-1 \to k$ e pergunta se, nesse instante, o alvo é
    satisfazível. Se sim, o contra-exemplo é o mais curto. Se o solver
    esgotar o tempo, o resultado é inconclusivo.

    ### Propriedades verificadas

    * **b.i**: o alvo é "todas as normais mortas" (estado de erro).
    * **b.ii**: para um conjunto de células, procura-se uma execução onde a
      célula está viva (prova que **não** está permanentemente morta) e outra
      onde está morta (prova que **não** está permanentemente viva).
    """)
    return


@app.cell
def _(INICIAIS, N, NORMAIS, vizinhas):
    def contador_ge(lits, AND, OR, TRUE, cap=4):
        ge = [TRUE] + [None] * cap  # None representa "falso"
        for x in lits:
            novo = list(ge)
            for k in range(1, cap + 1):
                via = AND(ge[k - 1], x) if ge[k - 1] is not None else None
                if ge[k] is None:
                    novo[k] = via
                elif via is None:
                    novo[k] = ge[k]
                else:
                    novo[k] = OR(ge[k], via)
            ge = novo
        return ge

    def bmc(modo, kmax, timeout_ms):
        from z3 import And, Bool, BoolVal, Implies, Not, Or, Solver, sat, unknown

        TRUE, FALSE = BoolVal(True), BoolVal(False)
        ini = {c: Bool(f"ini_{c[0]}_{c[1]}") for c in INICIAIS}

        def val(s, c):
            i, j = c
            if i == N + 1 or j == N + 1:
                return FALSE
            if i == 0 or j == 0:
                return ini[c]
            return s[c]

        def prox(s, c):
            ge = contador_ge([val(s, v) for v in vizinhas(*c)], And, Or, TRUE)
            n3 = And(ge[3], Not(ge[4]))
            n2 = And(ge[2], Not(ge[3]))
            return Or(n3, And(s[c], n2))

        def trans(s, s2, t):
            p = {c: prox(s, c) for c in NORMAIS}
            if modo == "sync":
                return [s2[c] == p[c] for c in NORMAIS]
            esc = {c: Bool(f"esc_{c[0]}_{c[1]}_t{t}") for c in NORMAIS}
            pre = {c: Bool(f"pre_{c[0]}_{c[1]}_t{t}") for c in NORMAIS}
            cl, ant = [], None
            for c in NORMAIS:
                cl.append(Implies(esc[c], p[c] != s[c]))
                if ant is None:
                    cl.append(pre[c] == esc[c])
                else:
                    cl.append(pre[c] == Or(pre[ant], esc[c]))
                    cl.append(Implies(esc[c], Not(pre[ant])))
                ant = c
            alguma = Or(*[p[c] != s[c] for c in NORMAIS])
            cl.append(Implies(alguma, pre[ant]))
            for c in NORMAIS:
                cl.append(s2[c] == Or(And(esc[c], p[c]), And(Not(esc[c]), s[c])))
            return cl

        def verificar(nome, alvo):
            S = [
                {c: Bool(f"s_{c[0]}_{c[1]}_t{t}") for c in NORMAIS}
                for t in range(kmax + 1)
            ]
            sol = Solver()
            sol.set("timeout", timeout_ms)
            for c in NORMAIS:
                sol.add(S[0][c] == BoolVal(c[0] <= 3 and c[1] <= 3))
            for k in range(kmax + 1):
                if k > 0:
                    sol.add(*trans(S[k - 1], S[k], k - 1))
                sol.push()
                sol.add(alvo(S[k]))
                r = sol.check()
                if r == sat:
                    return (nome, "encontrado", k)
                sol.pop()
                if r == unknown:
                    return (nome, "tempo esgotado", k)
            return (nome, "não encontrado", kmax)

        resultados = [
            verificar(
                "b.i: alcança-se o estado de erro?",
                lambda s: And(*[Not(s[c]) for c in NORMAIS]),
            )
        ]
        for c in [(1, 1), (3, 3), (N, N)]:
            resultados.append(
                verificar(f"b.ii: {c} alguma vez viva?", lambda s, c=c: s[c])
            )
            resultados.append(
                verificar(f"b.ii: {c} alguma vez morta?", lambda s, c=c: Not(s[c]))
            )
        return resultados

    return bmc, contador_ge


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Teste do contador

    O contador é a parte mais delicada da codificação, por isso testa-se de
    forma exaustiva, sem Z3: para as $2^8 = 256$ combinações de vizinhos e
    para os dois valores da célula, o resultado tem de coincidir com a `regra`.
    """)
    return


@app.cell
def _(contador_ge, mo, regra):
    import itertools

    _erros = 0
    for _bits in itertools.product([False, True], repeat=8):
        _ge = contador_ge(list(_bits), lambda a, b: a and b, lambda a, b: a or b, True)
        _n = sum(_bits)
        _n3 = bool(_ge[3]) and not bool(_ge[4])
        _n2 = bool(_ge[2]) and not bool(_ge[3])
        for _viva in (False, True):
            if (_n3 or (_viva and _n2)) != regra(_viva, _n):
                _erros += 1
    mo.md(f"Combinações em que o contador difere da regra: **{_erros}** (de 512)")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Execução do BMC

    O BMC pode demorar, por isso só corre quando se carrega no botão. Corre
    com o `MODO` definido nos parâmetros, e para o outro modo basta mudar
    esse parâmetro e voltar a carregar.
    """)
    return


@app.cell
def _(mo):
    botao = mo.ui.run_button(label="Correr BMC com Z3")
    botao
    return (botao,)


@app.cell
def _(K, MODO, TIMEOUT_MS, bmc, botao, mo):
    mo.stop(not botao.value, mo.md("*Carrega no botão para correr o BMC.*"))
    _res = bmc(MODO, K, TIMEOUT_MS)
    _linhas = "\n".join(f"| {n} | {r} | {k} |" for n, r, k in _res)
    mo.md(
        f"**Modo `{MODO}`**, $k \\le {K}$\n\n"
        "| Propriedade | Resultado | Passos |\n|---|---|---|\n" + _linhas
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Como ler os resultados

    Cada linha diz se o Z3 **encontrou** uma execução que atinge o alvo.

    * **b.i, "encontrado"**: o estado de erro é alcançável, logo a propriedade
      "nunca se alcança o estado de erro" é **falsa**. O número de passos é o
      comprimento do caminho mais curto. Em `sync` o Z3 encontrou 3 passos,
      menos do que os 7 do contra-exemplo da simulação, porque escolhe as
      células iniciais da forma mais favorável.
    * **b.ii, "viva? encontrado"**: existe um estado alcançável onde a célula
      está viva, logo **não** está permanentemente morta.
    * **b.ii, "morta? encontrado"**: existe um estado alcançável onde a célula
      está morta, logo **não** está permanentemente viva.
    * **"não encontrado até k"**: só significa que não existe tal execução
      em $k$ passos. Não prova que a célula é permanentemente morta ou viva.
      É o que acontece com $(N,N)$ viva para $k=12$: na simulação, $(N,N)$
      chega a ficar viva, mas só a partir do passo 65 nas amostras testadas.
    * **"tempo esgotado"**: resultado inconclusivo.

    ## Conclusões e limitações

    * **b.i é falsa** nas duas interpretações: o estado de erro é alcançável.
    * **b.ii é falsa** no modo `sync`: com a fronteira toda morta, $(N,N)$ fica
      permanentemente morta, e com só $(2,0)$ viva, $(3,3)$ fica permanentemente viva.
    * A propriedade b.ii foi verificada como **alcançabilidade**
      ("existe um estado alcançável onde a célula está viva/morta"). Uma
      leitura em lógica temporal (`G`, `F`, "permanentemente") exige procurar
      ciclos (*lassos*) nas execuções, o que este BMC não faz.
    * Como as células iniciais são livres, os contra-exemplos valem para
      **alguma** escolha delas. Se o enunciado pretender **qualquer** escolha,
      o resultado de b.ii pode mudar.
    """)
    return


if __name__ == "__main__":
    app.run()