import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # TP2 - Exercício 1 - "Game of Life"
    * Miguel de Matos Poço Cabral Gonçalves (A110879)
    * Tiago Du (A112235)

    Importamos o marimo, o módulo `random` e as funções do Z3. Os parâmetros do problema são:

    * **N**: dimensão da grelha de células normais (o enunciado exige $N > 16$);
    * **MODO**: escolhe a relação de transição da FSM, `'sincrono'` ou `'assincrono'`;
    * **SEMENTE**: semente do gerador aleatório das células iniciais, para os resultados serem reprodutíveis.
    """)
    return


@app.cell
def _():
    import marimo as mo
    import random
    from z3 import (Bool, BoolVal, Int, Solver, And, Or, Not, If, Sum,
                    is_true, sat, unsat)

    N = 17
    MODO = 'sincrono'   # 'sincrono' ou 'assincrono'
    SEMENTE = 2026
    return (
        And,
        Bool,
        BoolVal,
        If,
        Int,
        MODO,
        N,
        Not,
        Or,
        SEMENTE,
        Solver,
        Sum,
        is_true,
        mo,
        random,
        sat,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Alínea (a) - Construção da FSM

    ### 1. As células
    A grelha tem índices de $0$ a $N+1$ e três tipos de células:

    * **normais**: $1 \le i, j \le N$, são as únicas que mudam de estado;
    * **iniciais** ($2N+1$ células): um dos índices é $0$ e o outro está entre $0$ e $N$. O seu valor é sorteado no início, com probabilidade $1/2$ de estarem vivas, e depois nunca muda;
    * **finais** ($2N+3$ células): um dos índices é $N+1$ e não são iniciais. Estão sempre mortas.

    ### 2. Estado, estado inicial e estado de erro
    * **Estado**: o valor (`Bool`, viva = `True`) de cada uma das $N^2$ células normais. As iniciais e as finais são constantes e não fazem parte do estado.
    * **Estado inicial**: estão vivas apenas as células normais com $i, j \le 3$.
    * **Estado de erro**: todas as células normais estão mortas.

    ### 3. Regra B3/S23
    Cada célula tem 8 vizinhos, as células a distância $\max(|i_0 - i_1|, |j_0 - j_1|) = 1$. Seja $v$ o número de vizinhos vivos. O novo valor da célula é

    $$
    v = 3 \;\vee\; (\text{viva} \wedge v = 2)
    $$

    ### 4. Relação de transição
    O parâmetro `MODO` escolhe uma de duas relações:

    * **síncrona**: todas as células normais passam ao valor dado pela regra, ao mesmo tempo;
    * **assíncrona**: uma e só uma célula normal muda de valor. É escolhida de forma não determinista entre as células cuja regra manda mudar. Para isso, cada estado tem uma variável `sel` que indica qual é a célula escolhida. Se nenhuma célula puder mudar (configuração estável), o estado mantém-se, para que haja sempre um estado seguinte.
    """)
    return


@app.cell
def _(And, Bool, BoolVal, If, Int, MODO, N, Not, Or, SEMENTE, Sum, random):
    #células normais, iniciais e finais (com as quantidades pedidas no enunciado)
    CELULAS = [(i, j) for i in range(1, N + 1) for j in range(1, N + 1)]
    INICIAIS = [(0, j) for j in range(0, N + 1)] + [(i, 0) for i in range(1, N + 1)]
    FINAIS = [(N + 1, j) for j in range(0, N + 2)] + [(i, N + 1) for i in range(0, N + 1)]
    assert len(CELULAS) == N * N and len(INICIAIS) == 2 * N + 1 and len(FINAIS) == 2 * N + 3

    #valores das células iniciais: sorteados com probabilidade 1/2 e constantes a partir daqui
    _rng = random.Random(SEMENTE)
    BORDA = {c: BoolVal(_rng.random() < 0.5) for c in INICIAIS}

    #os 8 vizinhos de cada célula normal
    VIZINHOS = {(i, j): [(i + di, j + dj) for di in (-1, 0, 1) for dj in (-1, 0, 1) if (di, dj) != (0, 0)]
                for (i, j) in CELULAS}

    #declaração das variáveis de estado: uma Bool por célula normal e o seletor da transição assíncrona
    def declare(k):
        s = {c: Bool(f'c_{k}_{c[0]}_{c[1]}') for c in CELULAS}
        s['sel'] = Int(f'sel_{k}')
        return s

    #valor de qualquer célula da grelha: normal (variável), inicial (constante sorteada) ou final (morta)
    def valor(s, i, j):
        if 1 <= i <= N and 1 <= j <= N:
            return s[(i, j)]
        if (i, j) in BORDA:
            return BORDA[(i, j)]
        return BoolVal(False)

    #estado inicial: só as células com i, j <= 3 estão vivas
    def init(s):
        return And([s[c] if (c[0] <= 3 and c[1] <= 3) else Not(s[c]) for c in CELULAS])

    #estado de erro: todas as células normais estão mortas
    def erro(s):
        return And([Not(s[c]) for c in CELULAS])

    #regra B3/S23: novo valor da célula c a partir do estado s
    def regra(s, c):
        v = Sum([If(valor(s, *w), 1, 0) for w in VIZINHOS[c]])
        return Or(v == 3, And(s[c], v == 2))

    #transição síncrona: todas as células normais são atualizadas ao mesmo tempo
    def trans_sinc(s, p):
        return And([p[c] == regra(s, c) for c in CELULAS])

    #transição assíncrona: só a célula escolhida por sel é atualizada, e tem de mudar de valor
    def trans_assinc(s, p):
        novo = {c: regra(s, c) for c in CELULAS}
        #a célula escolhida recebe o valor da regra, as outras ficam iguais
        atualiza = And([p[c] == If(s['sel'] == k, novo[c], s[c]) for k, c in enumerate(CELULAS)])
        #a célula escolhida muda mesmo de valor
        muda = Or([And(s['sel'] == k, novo[c] != s[c]) for k, c in enumerate(CELULAS)])
        #ou nenhuma célula pode mudar, e o estado mantém-se
        estavel = And([novo[c] == s[c] for c in CELULAS])
        return And(atualiza, Or(muda, estavel))

    #relação de transição selecionada pelo parâmetro MODO
    TRANS = {'sincrono': trans_sinc, 'assincrono': trans_assinc}
    trans = TRANS[MODO]
    return (
        BORDA,
        CELULAS,
        declare,
        erro,
        init,
        trans,
        trans_assinc,
        trans_sinc,
        valor,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Teste do modelo

    Para confirmar que a FSM se comporta como esperado, simulamos os primeiros passos a partir do estado inicial, no modo escolhido em `MODO`. Cada grelha inclui a moldura: a linha e a coluna $0$ (células iniciais) e a linha e a coluna $N+1$ (células finais). `#` é uma célula viva e `.` uma célula morta.
    """)
    return


@app.cell
def _(MODO, N, Solver, declare, init, is_true, sat, trans, valor):
    #desenha a grelha completa (com a moldura) de um estado s, com os valores do modelo m
    def grelha(m, s):
        linhas = []
        for i in range(N + 2):
            linhas.append(''.join('#' if is_true(m.eval(valor(s, i, j), model_completion=True)) else '.'
                                  for j in range(N + 2)))
        return '\n'.join(linhas)

    #imprime os estados de um traço lado a lado, 4 por linha, para ocupar menos espaço
    def mostra_traco(m, tr, por_linha=4):
        grelhas = [grelha(m, s).split('\n') for s in tr]
        for inicio in range(0, len(grelhas), por_linha):
            bloco = grelhas[inicio:inicio + por_linha]
            #cabeçalho com o número de cada estado
            print('   '.join(f'estado {inicio + k}'.ljust(N + 2) for k in range(len(bloco))))
            #junta as linhas das grelhas lado a lado
            for linha in zip(*bloco):
                print('   '.join(linha))
            print()

    #simula alguns passos da FSM a partir do estado inicial
    def simula(passos):
        tr = [declare(f'sim{t}') for t in range(passos + 1)]
        sol = Solver()
        sol.add(init(tr[0]))
        for t in range(passos):
            sol.add(trans(tr[t], tr[t + 1]))
        if sol.check() != sat:
            print('Não foi encontrada nenhuma execução.')
            return
        mostra_traco(sol.model(), tr)

    print(f'Modo: {MODO}')
    simula(3)
    return (mostra_traco,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Alínea (b) - Propriedades

    **k-indução.** Para provar que uma propriedade $\varphi$ vale em todos os estados atingíveis usamos k-indução:

    - **Caso base:** $\varphi$ vale nos primeiros $k$ estados de qualquer execução que comece no estado inicial. Se falhar, há uma execução real que viola $\varphi$ (contra-exemplo).
    - **Passo:** se $\varphi$ vale em $k$ estados consecutivos, vale no seguinte. Se falhar, o contra-exemplo pode partir de estados inatingíveis e o resultado é inconclusivo.

    Com um $k$ grande, o caso base funciona como *bounded model checking*: procura uma execução de até $k$ estados que viole a propriedade.
    """)
    return


@app.cell
def _(Not, Or, Solver, declare, mostra_traco, sat):
    #verifica por k-indução se a propriedade inv vale em todos os estados atingíveis
    def kinducao(init, trans, inv, k):
        #caso base: execução de k estados, a começar no estado inicial, onde a propriedade falha
        s = Solver()
        tr = [declare(f'b{t}') for t in range(k)]
        s.add(init(tr[0]))
        for t in range(k - 1):
            s.add(trans(tr[t], tr[t + 1]))
        s.add(Or([Not(inv(e)) for e in tr]))
        if s.check() == sat:
            print(f'k = {k}: falha no caso base. Contra-exemplo:')
            mostra_traco(s.model(), tr)
            return 'base'

        #passo: k estados seguidos onde a propriedade vale, seguidos de um onde falha
        s = Solver()
        tr = [declare(f'p{t}') for t in range(k + 1)]
        for t in range(k):
            s.add(inv(tr[t]))
            s.add(trans(tr[t], tr[t + 1]))
        s.add(Not(inv(tr[k])))
        if s.check() == sat:
            print(f'k = {k}: falha no passo. Últimos dois estados do contra-exemplo:')
            mostra_traco(s.model(), tr[-2:])
            return 'passo'

        print(f'k = {k}: propriedade provada.')
        return 'provado'

    return (kinducao,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### (b.i) Nunca se alcança o estado de erro

    **Modo síncrono.** A transição síncrona é **determinista**: a partir do estado inicial há uma única execução. Como o número de estados é finito, essa execução acaba por repetir um estado e, a partir daí, entra num ciclo. Por isso calculamos a execução passo a passo com o Z3 até encontrar um estado repetido. Nesse momento conhecemos **todos** os estados atingíveis, e basta ver se algum é o estado de erro. Isto é uma prova completa, e não apenas um teste.

    **Modo assíncrono.** A transição assíncrona não é determinista, por isso aplicamos a k-indução à propriedade $\neg\,\text{erro}$. O caso base com $k$ grande procura uma ordem de atualizações que mate todas as células.
    """)
    return


@app.cell
def _(BORDA, BoolVal, CELULAS, N, Solver, declare, is_true, trans_sinc):
    #calcula a única execução do modo síncrono até encontrar um estado repetido
    def trajetoria(max_passos=20000):
        s, p = declare('ta'), declare('tb')
        sol = Solver()
        sol.add(trans_sinc(s, p))
        atual = tuple(c[0] <= 3 and c[1] <= 3 for c in CELULAS)
        estados = [atual]
        visto = {atual: 0}
        for _ in range(max_passos):
            #fixa o estado atual e pede ao Z3 o estado seguinte
            sol.push()
            sol.add([s[c] == BoolVal(v) for c, v in zip(CELULAS, atual)])
            sol.check()
            m = sol.model()
            atual = tuple(is_true(m.eval(p[c], model_completion=True)) for c in CELULAS)
            sol.pop()
            #se o estado já apareceu, a execução entrou num ciclo
            if atual in visto:
                return estados, visto[atual]
            visto[atual] = len(estados)
            estados.append(atual)
        return estados, None

    #desenha a grelha de um estado guardado como tuplo
    def grelha_tuplo(st):
        vivo = dict(zip(CELULAS, st))
        linhas = []
        for i in range(N + 2):
            linhas.append(''.join(
                '#' if (vivo[(i, j)] if (i, j) in vivo else is_true(BORDA.get((i, j), BoolVal(False)))) else '.'
                for j in range(N + 2)))
        return '\n'.join(linhas)

    estados_sinc, inicio_ciclo = trajetoria()
    #primeiro passo em que todas as células normais estão mortas (None se nunca acontece)
    erro_sinc = next((t for t, st in enumerate(estados_sinc) if not any(st)), None)

    print('Modo síncrono:')
    print(f'estados distintos atingidos: {len(estados_sinc)}')
    if inicio_ciclo is None:
        print('não foi encontrado um ciclo dentro do limite de passos (resultado inconclusivo)')
    else:
        print(f'a execução entra num ciclo no estado {inicio_ciclo}, com período {len(estados_sinc) - inicio_ciclo}')
    if erro_sinc is not None:
        print(f'o estado de erro é atingido no passo {erro_sinc}')
    elif inicio_ciclo is not None:
        print('o estado de erro nunca é atingido')
    print()
    print('primeiro estado do ciclo:' if inicio_ciclo is not None else 'último estado calculado:')
    print(grelha_tuplo(estados_sinc[inicio_ciclo if inicio_ciclo is not None else -1]))
    return erro_sinc, estados_sinc, inicio_ciclo


@app.cell
def _(Not, erro, init, kinducao, trans_assinc):
    #número de estados do caso base: matar as 9 células iniciais exige pelo menos 9 transições
    K_ERRO = 14
    print('Modo assíncrono:')
    res_erro_assinc = kinducao(init, trans_assinc, lambda s: Not(erro(s)), K_ERRO)
    return K_ERRO, res_erro_assinc


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### (b.ii) Nenhuma célula normal está permanentemente morta ou permanentemente viva

    **Interpretação.** Uma célula $c$ está *permanentemente morta* numa execução se está morta em todos os estados dessa execução ($G\,\neg c$), e *permanentemente viva* se está sempre viva ($G\,c$). A propriedade afirma que isto não acontece para nenhuma célula, em nenhuma execução. Um contra-exemplo é uma execução **infinita** e uma célula com valor constante ao longo dela. Consideramos também a leitura mais fraca "a partir de certo instante" ($F\,G\,\neg c$ ou $F\,G\,c$).

    **Modo síncrono.** Reutilizamos a execução completa calculada em (b.i): sabemos que células nunca mudam ao longo de toda a execução e quais ficam constantes dentro do ciclo final.

    **Modo assíncrono.** Uma execução infinita num sistema finito pode sempre ser apresentada como um **laço**: um caminho $s_0, \dots, s_K$ a partir do estado inicial em que $s_K = s_t$ para algum $t < K$, e que depois se repete para sempre. Pedimos ao Z3 um laço com até $K$ transições em que alguma célula tenha sempre o mesmo valor.
    """)
    return


@app.cell
def _(CELULAS, estados_sinc, inicio_ciclo):
    #estados do ciclo final (vazio se não foi encontrado ciclo)
    _ciclo = estados_sinc[inicio_ciclo:] if inicio_ciclo is not None else []

    #células constantes ao longo de toda a execução
    sempre_mortas = [c for k, c in enumerate(CELULAS) if not any(st[k] for st in estados_sinc)]
    sempre_vivas = [c for k, c in enumerate(CELULAS) if all(st[k] for st in estados_sinc)]
    #células constantes a partir do início do ciclo
    fim_mortas = [c for k, c in enumerate(CELULAS) if _ciclo and not any(st[k] for st in _ciclo)]
    fim_vivas = [c for k, c in enumerate(CELULAS) if _ciclo and all(st[k] for st in _ciclo)]

    print('Modo síncrono:')
    print(f'células sempre mortas (G ¬c): {len(sempre_mortas)}, por exemplo {sempre_mortas[:5]}')
    print(f'células sempre vivas (G c): {len(sempre_vivas)}, por exemplo {sempre_vivas[:5]}')
    print(f'células mortas a partir do ciclo (F G ¬c): {len(fim_mortas)}, por exemplo {fim_mortas[:5]}')
    print(f'células vivas a partir do ciclo (F G c): {len(fim_vivas)}, por exemplo {fim_vivas[:5]}')
    return fim_mortas, fim_vivas, sempre_mortas, sempre_vivas


@app.cell
def _(
    And,
    CELULAS,
    Not,
    Or,
    Solver,
    declare,
    init,
    is_true,
    sat,
    trans_assinc,
):
    #procura um laço com K transições a partir do estado inicial onde alguma célula é constante
    def laco(trans, K):
        tr = [declare(f'L{t}') for t in range(K + 1)]
        sol = Solver()
        sol.add(init(tr[0]))
        for t in range(K):
            sol.add(trans(tr[t], tr[t + 1]))
        #o último estado é igual a um dos anteriores, por isso a execução repete-se para sempre
        sol.add(Or([And([tr[K][c] == tr[t][c] for c in CELULAS]) for t in range(K)]))
        #alguma célula tem sempre o mesmo valor ao longo do caminho
        sol.add(Or([Or(And([Not(e[c]) for e in tr]), And([e[c] for e in tr])) for c in CELULAS]))
        if sol.check() == sat:
            return sol.model(), tr
        return None, None

    K_LACO = 12
    laco_assinc = None
    print('Modo assíncrono:')
    for _K in range(1, K_LACO + 1):
        _m, _tr = laco(trans_assinc, _K)
        if _m is not None:
            laco_assinc = _K
            _val = [[is_true(_m.eval(e[c], model_completion=True)) for c in CELULAS] for e in _tr]
            _volta = next(t for t in range(_K) if _val[t] == _val[_K])
            _const = [c for k, c in enumerate(CELULAS) if len({v[k] for v in _val}) == 1]
            print(f'encontrado um laço com {_K} transições, que volta ao estado {_volta}')
            print(f'células com valor constante ao longo de toda a execução: {len(_const)}, por exemplo {_const[:5]}')
            break
    if laco_assinc is None:
        print(f'não foi encontrado nenhum laço até {K_LACO} transições (resultado inconclusivo)')
    return K_LACO, laco_assinc


@app.cell
def _(
    K_ERRO,
    K_LACO,
    erro_sinc,
    fim_mortas,
    fim_vivas,
    inicio_ciclo,
    laco_assinc,
    mo,
    res_erro_assinc,
    sempre_mortas,
    sempre_vivas,
):
    #conclusão gerada a partir dos resultados obtidos acima
    if inicio_ciclo is None:
        _bi_sinc = 'inconclusivo: não foi encontrado um ciclo dentro do limite de passos.'
    elif erro_sinc is None:
        _bi_sinc = 'a propriedade é **verdadeira**: a execução completa foi calculada e nenhum estado é o de erro.'
    else:
        _bi_sinc = f'a propriedade é **falsa**: o estado de erro é atingido no passo {erro_sinc}.'

    if res_erro_assinc == 'base':
        _bi_assinc = f'a propriedade é **falsa**: o Z3 encontrou uma execução com até {K_ERRO} estados que chega ao estado de erro.'
    elif res_erro_assinc == 'provado':
        _bi_assinc = 'a propriedade é **verdadeira**, provada por k-indução.'
    else:
        _bi_assinc = f'inconclusivo: não há erro nas execuções com até {K_ERRO} estados, mas o passo de indução falha.'

    _const_sinc = len(sempre_mortas) + len(sempre_vivas) + len(fim_mortas) + len(fim_vivas)
    if _const_sinc > 0:
        _bii_sinc = (f'a propriedade é **falsa**: {len(sempre_mortas)} células estão sempre mortas e '
                     f'{len(sempre_vivas)} sempre vivas; no ciclo final, {len(fim_mortas)} ficam mortas e '
                     f'{len(fim_vivas)} ficam vivas para sempre.')
    elif inicio_ciclo is None:
        _bii_sinc = 'inconclusivo: não foi encontrado um ciclo.'
    else:
        _bii_sinc = 'a propriedade é **verdadeira**: todas as células mudam de valor dentro do ciclo final.'

    if laco_assinc is not None:
        _bii_assinc = f'a propriedade é **falsa**: o Z3 encontrou uma execução infinita (laço com {laco_assinc} transições) em que uma célula nunca muda.'
    else:
        _bii_assinc = f'inconclusivo: não foi encontrado nenhum laço até {K_LACO} transições.'

    mo.md(f"""
    ## Conclusão

    Construímos uma FSM em Z3 para o Game of Life numa grelha ${{N \\times N}}$ com moldura de células iniciais (aleatórias e constantes) e finais (mortas), com duas relações de transição escolhidas pelo parâmetro `MODO`: síncrona (todas as células ao mesmo tempo) e assíncrona (uma só célula muda em cada passo).

    **(b.i) Nunca se alcança o estado de erro**

    - modo síncrono: {_bi_sinc}
    - modo assíncrono: {_bi_assinc}

    **(b.ii) Nenhuma célula está permanentemente morta ou viva**

    - modo síncrono: {_bii_sinc}
    - modo assíncrono: {_bii_assinc}

    Os resultados dependem dos valores sorteados para as células iniciais (parâmetro `SEMENTE`).
    """)
    return


if __name__ == "__main__":
    app.run()
