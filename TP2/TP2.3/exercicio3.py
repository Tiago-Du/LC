import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # TP2 - Exercício 3 - "Multiplicação De Inteiros"
    * Miguel de Matos Poço Cabral Gonçalves (A110879)
    * Tiago Du (A112235)
    """)
    return


@app.cell
def _():
    import marimo as mo
    from z3 import (BitVec, BitVecVal, Int, Solver, And, Or, Not, Implies,
                    If, ULT, UGE, LShR, Extract, ZeroExt, ForAll, sat, unsat)

    INIT, SKIP, LEFT, RIGHT, STOP, ERROR = range(6)
    n = 4
    return (
        And,
        BitVec,
        BitVecVal,
        ERROR,
        Extract,
        ForAll,
        INIT,
        If,
        Implies,
        Int,
        LEFT,
        LShR,
        Not,
        Or,
        RIGHT,
        SKIP,
        STOP,
        Solver,
        UGE,
        ULT,
        ZeroExt,
        mo,
        n,
        sat,
        unsat,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Alínea (a) -  Construção do SFOTS

    Para modelar o programa de multiplicação de inteiros (baseado no Control Flow Automaton - CFA), construímos um sistema de transição (SFOTS) em Z3Py.

    ### 1. Variáveis do Modelo
    * **pc**: Identifica o nodo atual do CFA (INIT, SKIP, LEFT, RIGHT, STOP, ERROR) através de um número entre 0 e 5.
    * **x, y, z**: Variáveis de dados do programa, definidas como vetores de bits (`BitVec`) de tamanho n.
    * **a, b**: Valores de entrada iniciais, que se mantêm fixos para servirem de referência nas provas.

    ### 2. Estado Inicial e de Erro
    * **Estado Inicial**: O programa começa no nodo `INIT` com $x = a$, $y = b$ e $z = 0$.
    * **Estado de Erro**: O nodo `ERROR`, que é ativado quando ocorre algum problema (um overflow, por exemplo).

    ### 3. Deteção de Overflow
    Como o Z3 calcula as operações de `BitVec` por omissão módulo $2^n$ (sem dar erros automáticos de hardware), o overflow teve de ser programado de forma explícita:
    * No nodo **left** ($x \leftarrow 2x$), há overflow se $x \geq 2^{n-1}$.
    * No nodo **right** ($z \leftarrow z + x$), há overflow se $z + x < z$.

    ### 4. Relação de Transição
    A função `trans(s, p)` define como o programa evolui do estado `s` para o estado seguinte `p`, seguindo estas regras:
    * **init para skip**: Inicia as variáveis com $a, b, 0$.
    * **skip para left**: Se $y \neq 0$ e $y$ for par.
    * **skip para right**: Se $y \neq 0$ e $y$ for ímpar.
    * **skip para stop**: Se $y = 0$ (o cálculo terminou).
    * **left / right para error**: Se acontecer overflow (os ramos de erro têm prioridade).
    * **left para skip** (sem overflow): Atualiza para $x, y, z \leftarrow 2x, \lfloor y/2 \rfloor, z$.
    * **right para skip** (sem overflow): Atualiza para $x, y, z \leftarrow x, y - 1, z + x$.
    * **stop e error**: Têm transições para si próprios, garantindo que o sistema nunca fica bloqueado quando chega ao fim.
    """)
    return


@app.cell
def _(
    And,
    BitVec,
    BitVecVal,
    ERROR,
    Extract,
    INIT,
    Int,
    LEFT,
    LShR,
    Not,
    Or,
    RIGHT,
    SKIP,
    STOP,
    UGE,
    ULT,
    n,
):
    # declaração das variáveis de estado
    def declare(i):
        return {
            'pc': Int(f'pc_{i}'),
            'x':  BitVec(f'x_{i}', n),
            'y':  BitVec(f'y_{i}', n),
            'z':  BitVec(f'z_{i}', n),
            'a':  BitVec(f'a_{i}', n),
            'b':  BitVec(f'b_{i}', n),
        }

    #estado inicial do programa em que as 4 condições têm de ser verdade ao mesmo tempo
    def init(s):
        return And(s['pc'] == INIT,
                   s['x'] == s['a'],
                   s['y'] == s['b'],
                   s['z'] == 0)

    #o estado de erro 
    def error(s):
        return s['pc'] == ERROR

    #verificar a paridade 
    def par(v):
        return Extract(0, 0, v) == 0

    #overflow ao duplicar 
    def ovf_left(s):
        return UGE(s['x'], BitVecVal(2**(n-1), n))

    #overflow ao somar
    def ovf_right(s):
        return ULT(s['z'] + s['x'], s['z'])

    #relação de transição 
    def trans(s, p):
        x, y, z, pc = s['x'], s['y'], s['z'], s['pc']

    #função auxiliar "vai" que descreve como fica o próximo estado depois de uma transição, isto é, para que nodo vai e com que valores
        def vai(destino, nx, ny, nz):
            return And(p['pc'] == destino,
                       p['x'] == nx, p['y'] == ny, p['z'] == nz,
                       p['a'] == s['a'], p['b'] == s['b'])

        return Or(
            #de INIT vai sempre para SKIP com x,y,z = a, b, 0
            And(pc == INIT, vai(SKIP, s['a'], s['b'], BitVecVal(0, n))),

            #de SKIP vai para LEFT se y for diferente de 0 e par, sem alterar x, y, z
            And(pc == SKIP, y != 0, par(y), vai(LEFT,  x, y, z)),
            #de SKIP vai para RIGHT se y for diferente de 0 e ímpar, sem alterar x, y, z
            And(pc == SKIP, y != 0, Not(par(y)), vai(RIGHT, x, y, z)),
            #de SKIP vai para STOP se y for 0, ou seja, o ciclo terminou
            And(pc == SKIP, y == 0, vai(STOP,  x, y, z)),

            #de LEFT vai para ERROR se houver overflow ao duplicar x
            And(pc == LEFT, ovf_left(s), vai(ERROR, x, y, z)),
            #de LEFT volta para SKIP se não houver overflow, com x,y,z = 2*x, y/2, z
            And(pc == LEFT, Not(ovf_left(s)), vai(SKIP, x << 1, LShR(y, 1), z)),

            #de RIGHT vai para ERROR se houver overflow ao somar z + x
            And(pc == RIGHT, ovf_right(s), vai(ERROR, x, y, z)),
            #de RIGHT volta para SKIP se não houver overflow, com x,y,z = x, y-1, z+x
            And(pc == RIGHT, Not(ovf_right(s)), vai(SKIP, x, y - 1, z + x)),

            #STOP fica sempre em STOP, o programa terminou com sucesso
            And(pc == STOP, vai(STOP,  x, y, z)),
            #ERROR fica sempre em ERROR, o programa terminou com overflow
            And(pc == ERROR, vai(ERROR, x, y, z)),
        )

    return declare, error, init, par, trans


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Teste do modelo

    Para confirmar que o SFOTS reproduz o programa, testamos com alguns valores concretos. Com **n = 4** só cabem valores até **15**: para **a = 3**, **b = 4** o resultado é **12** e como cabe, o programa termina em `stop`; para **a = 5**, **b = 4**o resultado é **20** e como não cabe, o programa termina em `error`.
    """)
    return


@app.cell
def _(Solver, declare, init, n, trans):
    #simula a execução do programa para valores concretos de a e b
    def teste(a, b):
        #nomes dos nodos, pela mesma ordem dos números INIT=0, SKIP=1, ..., ERROR=5
        nomes = ['init', 'skip', 'left', 'right', 'stop', 'error']
        #número de estados do traço, suficiente para qualquer execução chegar a STOP ou ERROR
        K = 4 * n + 6
        #lista de K estados seguidos, um para cada instante da execução
        tr = [declare(i) for i in range(K)]

        #cria o solver do Z3
        s = Solver()
        #o primeiro estado é o estado inicial, com os valores de a e b escolhidos
        s.add(init(tr[0]), tr[0]['a'] == a, tr[0]['b'] == b)
        #cada estado passa para o seguinte através de uma transição válida
        for i in range(K - 1):
            s.add(trans(tr[i], tr[i + 1]))

        #o Z3 procura uma execução que cumpra todas as condições
        s.check()
        #obtém os valores concretos encontrados pelo Z3
        m = s.model()
        #percorre os estados e imprime o nodo e os valores de x, y, z em cada passo
        for i, e in enumerate(tr):
            #converte o número do nodo no seu nome
            pc = nomes[m.eval(e['pc']).as_long()]
            print(i, pc, 'x =', m.eval(e['x']), 'y =', m.eval(e['y']), 'z =', m.eval(e['z']))
            #para de imprimir quando o programa termina, porque a partir daí o estado não muda
            if pc in ('stop', 'error'):
                break

    #com n = 4, 3*4 = 12 cabe em 4 bits, por isso deve terminar em STOP com z = 12
    teste(3, 4)
    print('---')
    #com n = 4, 5*4 = 20 não cabe em 4 bits, por isso deve terminar em ERROR
    teste(5, 4)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Alínea (b) - Invariante $x \cdot y + z = a \cdot b$

    **k-indução.** Para provar que uma propriedade $\varphi$ é invariante usa-se k-indução, que tem duas partes:

    - **Caso base:** $\varphi$ vale nos primeiros $k$ estados de qualquer execução que comece no estado inicial.
    - **Passo:** se $\varphi$ vale em $k$ estados consecutivos ligados por transições, então vale no estado seguinte.

    Cada parte é verificada pedindo ao Z3 um contra-exemplo, ou seja, juntando a negação da propriedade. Se o Z3 responder `unsat` nas duas partes, não há contra-exemplo e a propriedade está provada. Se responder `sat` no caso base, há uma execução real que viola a propriedade. Se responder `sat` só no passo, o contra-exemplo pode partir de um estado inatingível, e é preciso aumentar $k$.

    A função `kinducao` testa um valor de $k$ e a função `procura_k` tenta $k = 1, 2, \dots$ até provar a propriedade ou encontrar um contra-exemplo real.
    """)
    return


@app.cell
def _(Not, Or, Solver, sat):
    #imprime um contra-exemplo encontrado pelo Z3, um estado por linha
    def mostra_traco(m, tr):
        #nomes dos nodos, pela mesma ordem dos números INIT=0, SKIP=1, ..., ERROR=5
        nomes = ['init', 'skip', 'left', 'right', 'stop', 'error']
        #percorre os estados do traço
        for i, e in enumerate(tr):
            #obtém o número do nodo; model_completion=True dá um valor qualquer às variáveis que o Z3 não fixou
            pc = m.eval(e['pc'], model_completion=True).as_long()
            #converte o número no nome do nodo; se não for um nodo válido (0 a 5), mostra o número
            pc = nomes[pc] if 0 <= pc < 6 else pc
            #imprime o passo, o nodo e os valores de todas as variáveis
            print('   ', i, pc,
                  'x =', m.eval(e['x'], model_completion=True),
                  'y =', m.eval(e['y'], model_completion=True),
                  'z =', m.eval(e['z'], model_completion=True),
                  'a =', m.eval(e['a'], model_completion=True),
                  'b =', m.eval(e['b'], model_completion=True))

    #verifica por k-indução se a propriedade inv é um invariante do sistema, para um valor fixo de k
    def kinducao(declare, init, trans, inv, k):
        #caso base: procura uma execução de k estados, a começar no estado inicial, onde a propriedade falhe
        s = Solver()
        #cria k estados seguidos
        tr = [declare(i) for i in range(k)]
        #o primeiro estado é o estado inicial
        s.add(init(tr[0]))
        #cada estado passa para o seguinte através de uma transição válida
        for i in range(k - 1):
            s.add(trans(tr[i], tr[i + 1]))
        #pelo menos um dos k estados viola a propriedade
        s.add(Or([Not(inv(tr[i])) for i in range(k)]))
        #se o Z3 encontrar uma execução assim, é um contra-exemplo real e a propriedade é falsa
        if s.check() == sat:
            print(f'k = {k}: falha no caso base. Contra-exemplo:')
            mostra_traco(s.model(), tr)
            return 'base'

        #passo: procura k estados seguidos onde a propriedade vale, seguidos de um estado onde falha
        s = Solver()
        #cria k+1 estados seguidos (aqui não se exige que o primeiro seja o estado inicial)
        tr = [declare(i) for i in range(k + 1)]
        #nos primeiros k estados a propriedade vale e cada um passa para o seguinte por uma transição válida
        for i in range(k):
            s.add(inv(tr[i]))
            s.add(trans(tr[i], tr[i + 1]))
        #no último estado a propriedade falha
        s.add(Not(inv(tr[k])))
        #se o Z3 encontrar estes estados, o passo falha (o contra-exemplo pode partir de estados inatingíveis)
        if s.check() == sat:
            print(f'k = {k}: falha no passo! Contra-exemplo:')
            mostra_traco(s.model(), tr)
            return 'passo'

        #se não há contra-exemplo nem no caso base nem no passo, a propriedade está provada
        print(f'k = {k}: propriedade provada.')
        return 'provado'

    #tenta a k-indução com k = 1, 2, ..., kmax até provar a propriedade ou encontrar um contra-exemplo real
    def procura_k(declare, init, trans, inv, kmax):
        for k in range(1, kmax + 1):
            res = kinducao(declare, init, trans, inv, k)
            #para se a propriedade foi provada ou se o caso base encontrou um contra-exemplo real
            #se falhou só no passo, continua com um k maior
            if res in ('provado', 'base'):
                return res
        #se chegou a kmax sem conseguir provar nem refutar, o resultado é inconclusivo
        print(f'Não foi possível provar até k = {kmax}.')
        return 'inconclusivo'

    return kinducao, procura_k


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Resultado
    Com **k = 1** a prova falha no passo: o Z3 parte de um estado em `left` com **y** ímpar, que nunca acontece numa execução real (só se entra no nodo `left` com **y** par). Ao dividir **y** por 2 perde-se informação e o invariante deixa de valer no estado seguinte.

    Com **k = 2** o Z3 tem de considerar o estado anterior, que é obrigatoriamente `skip` com **y** par. Assim a divisão por 2 é exata e a propriedade fica **provada**.
    """)
    return


@app.cell
def _(declare, init, procura_k, trans):
    #propriedade da alínea b): x*y + z = a*b (a multiplicação de BitVec's é módulo 2^n)
    def inv_b(s):
        return s['x'] * s['y'] + s['z'] == s['a'] * s['b']

    #verifica por k-indução se inv_b é invariante, tentando k = 1, 2, ..., 5
    #espera-se que falhe no passo com k = 1 e fique provada com k = 2
    procura_k(declare, init, trans, inv_b, 5)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Alínea (c) - Com a restriçã $a, b < 2^{n/2}$, o produto $a \cdot b$ cabe em **n** bits.

    Tentar provar diretamente nunca estou em `error` não funciona, pois a propriedade é verdadeira, mas o passo de indução pode partir de estados impossíveis (com $x$ e $z$ muito grandes) que levam a um overflow.

    Por isso provamos uma propriedade mais forte, isto é, o **invariante reforçado**:

    - não estou em `error`;
    - $a$ e $b$ continuam abaixo do limite;
    - $x \cdot y + z = a \cdot b$, calculado em $2n$ bits para não haver perda de informação.

    Como $x \cdot y + z$ nunca passa de $a \cdot b$, as contas $2x$ e $z + x$ nunca dão overflow. A prova passa com $k = 2$ e, como o invariante inclui "não estou em `error`", fica provada a segurança do programa.
    """)
    return


@app.cell
def _(Not, declare, error, init, kinducao, n, trans):
    #verifica se o programa pode chegar ao estado de erro quando a e b podem ter qualquer valor o Z3 procura uma execução completa (4*n + 6 passos) que termine em ERROR
    kinducao(declare, init, trans, lambda s: Not(error(s)), 4 * n + 6)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Com a restrição** $a, b < 2^{n/2}$ no estado inicial, o produto $a \cdot b$ cabe em $n$ bits.

    **Tentativa direta.** Provar só que nunca estou em `error` não funciona. A propriedade é verdadeira, mas o passo de indução pode partir de estados impossíveis (por exemplo, com $x$ e $z$ muito grandes) que ainda não estão em `error` mas vão lá chegar no passo seguinte.

    **Invariante reforçado.** Por isso provamos uma propriedade mais forte:

    $$
    I \equiv pc \neq \text{ERROR} \;\wedge\; a, b < 2^{n/2} \;\wedge\; x \cdot y + z = a \cdot b
    $$

    A igualdade $x \cdot y + z = a \cdot b$ é calculada em $2n$ bits (com `ZeroExt`), para ser a conta verdadeira e não módulo $2^n$.

    Assim, $x \cdot y + z$ nunca passa de $a \cdot b$, que cabe em $n$ bits. Por isso:

    - em **left**, duplicar $x$ nunca dá overflow;
    - em **right**, somar $z + x$ nunca dá overflow.

    A prova passa com $k = 2$ e, como $I$ inclui "não estou em `error`", fica provado que o erro nunca é atingido.
    ```
    """)
    return


@app.cell
def _(
    And,
    BitVecVal,
    Not,
    ULT,
    ZeroExt,
    declare,
    error,
    init,
    n,
    procura_k,
    trans,
):
    #limite 2^(n/2) como BitVec de n bits (com n = 4 vale 4); // é a divisão inteira
    LIM = BitVecVal(2 ** (n // 2), n)

    #novo estado inicial: o estado inicial original com a < 2^(n/2) e b < 2^(n/2)
    def init_c(s):
        return And(init(s), ULT(s['a'], LIM), ULT(s['b'], LIM))

    #invariante reforçado: implica que não há erro e é indutivo
    def inv_c(s):
        #estende x, y, z, a, b para 2n bits com zeros à esquerda, sem mudar o seu valor
        X, Y, Z = ZeroExt(n, s['x']), ZeroExt(n, s['y']), ZeroExt(n, s['z'])
        A, B = ZeroExt(n, s['a']), ZeroExt(n, s['b'])
        #não está no estado de erro
        return And(Not(error(s)),
                   #a e b continuam abaixo do limite (o passo da indução não parte do estado inicial)
                   ULT(s['a'], LIM), ULT(s['b'], LIM),
                   #x*y + z = a*b em 2n bits, onde o produto nunca dá a volta, ou seja, igualdade entre inteiros
                   X * Y + Z == A * B)

    #a propriedade "não há erro" sozinha não é indutiva: espera-se que falhe no passo para k = 1, 2, 3
    print("Tentativa direta com pc != ERROR:")
    procura_k(declare, init_c, trans, lambda s: Not(error(s)), 3)
    print()
    #o invariante reforçado é indutivo: espera-se que fique provado com k = 2
    #como inclui Not(error(s)), provar inv_c prova que o estado de erro nunca é atingido
    print("Invariante reforçado I:")
    procura_k(declare, init_c, trans, inv_c, 4)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Alínea d) Terminação

    Queremos provar que o programa **termina sempre**, para quaisquer valores de $a$ e $b$. A propriedade é

    $$
    F\,(pc = \text{STOP} \vee pc = \text{ERROR})
    $$

    ou seja, qualquer execução acaba por chegar a `stop` (resultado calculado) ou a `error` (overflow).

    **Variante.** Para provar a terminação usamos um **variante**: um número natural que diminui em cada passo do programa. Como um natural não pode diminuir para sempre, o programa tem de parar. Usamos

    $$
    V = 2y + w(pc), \qquad w(\text{INIT}) = 2,\; w(\text{SKIP}) = 1,\; w(\text{LEFT}) = w(\text{RIGHT}) = 0
    $$

    A ideia é que $y$ diminui em cada volta do ciclo. O peso $w(pc)$ serve para os passos em que $y$ não muda (de `init` para `skip` e de `skip` para `left` ou `right`): nesses passos é o peso que diminui.

    **Invariante auxiliar.** Para o variante diminuir sempre, $y$ tem de ter os valores certos em cada nodo: em `left` é par e diferente de 0, e em `right` é ímpar. Provamos isso primeiro com k-indução.

    **O que verificamos:**

    1. o invariante auxiliar é sempre verdadeiro;
    2. o variante diminui em todos os passos até o programa terminar;
    3. o programa nunca fica bloqueado, ou seja, há sempre um passo seguinte.

    Se as três condições se verificam, o programa termina sempre.
    """)
    return


@app.cell
def _(
    And,
    BitVecVal,
    ERROR,
    ForAll,
    INIT,
    If,
    Implies,
    LEFT,
    Not,
    Or,
    RIGHT,
    SKIP,
    STOP,
    Solver,
    ULT,
    ZeroExt,
    declare,
    init,
    kinducao,
    n,
    par,
    trans,
    unsat,
):
    #o estado s é terminal se o programa estiver em STOP ou em ERROR
    def terminal(s):
        return Or(s['pc'] == STOP, s['pc'] == ERROR)

    #invariante auxiliar J: diz que valores y pode ter em cada nodo
    def inv_J(s):
        #em INIT, y ainda é igual a b
        return And(Implies(s['pc'] == INIT, s['y'] == s['b']),
                   #em LEFT, y é diferente de 0 e par
                   Implies(s['pc'] == LEFT, And(s['y'] != 0, par(s['y']))),
                   #em RIGHT, y é ímpar
                   Implies(s['pc'] == RIGHT, Not(par(s['y']))))

    #variante V = 2*y + w(pc), um número natural que diminui em cada transição até o programa terminar
    def variante(s):
        #usa n+2 bits para que 2*y + 2 nunca dê a volta
        m = n + 2
        #peso do nodo: 2 em INIT, 1 em SKIP, 0 em LEFT e RIGHT
        #é necessário porque nas transições que saem de INIT e SKIP o y não diminui
        w = If(s['pc'] == INIT, BitVecVal(2, m),
               If(s['pc'] == SKIP, BitVecVal(1, m), BitVecVal(0, m)))
        #estende y para n+2 bits, multiplica por 2 e soma o peso do nodo
        return ZeroExt(2, s['y']) * BitVecVal(2, m) + w

    #1. prova por k-indução que J é invariante
    print('1. Invariante auxiliar J:')
    res_J = kinducao(declare, init, trans, inv_J, 1)

    #2. verifica que o variante diminui em todas as transições que partem de estados não terminais
    #s0 é um estado qualquer e s1 o estado seguinte
    s0, s1 = declare('d0'), declare('d1')
    sol = Solver()
    #s0 satisfaz J, não é terminal e passa para s1 por uma transição válida
    sol.add(inv_J(s0), Not(terminal(s0)), trans(s0, s1))
    #procura um caso em que s1 não é terminal e o variante não diminui
    sol.add(Not(Or(terminal(s1), ULT(variante(s1), variante(s0)))))
    #se não existir nenhum caso assim (unsat), o variante diminui sempre
    decresce = sol.check() == unsat
    print('2. Decréscimo do variante:', 'válido' if decresce else 'falha')

    #3. verifica que nenhum estado não terminal fica bloqueado, isto é, todos têm um estado seguinte
    sol = Solver()
    #s0 é um estado não terminal (nodo entre INIT e RIGHT) que satisfaz J
    sol.add(s0['pc'] >= INIT, s0['pc'] <= RIGHT, inv_J(s0))
    #procura um s0 para o qual não existe nenhuma transição para nenhum s1
    sol.add(ForAll([s1['pc'], s1['x'], s1['y'], s1['z'], s1['a'], s1['b']],
                   Not(trans(s0, s1))))
    #se não existir nenhum estado assim (unsat), o programa nunca fica bloqueado
    progresso = sol.check() == unsat
    print('3. Ausência de bloqueio:', 'válido' if progresso else 'falha')

    #se as três condições se verificam, o programa avança sempre e o variante diminui sempre,
    #por isso acaba por chegar a STOP ou ERROR, ou seja, termina
    print()
    if res_J == 'provado' and decresce and progresso:
        print('Conclusão: o programa termina para quaisquer valores de a e b.')
    else:
        print('Conclusão: a prova de terminação falhou.')
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Conclusão

    Neste trabalho verificámos formalmente, com o Z3, o programa de multiplicação de inteiros representados por BitVec's de $n$ bits.

    - **a)** Construímos o SFOTS que descreve o autómato: as variáveis de estado (`pc`, $x$, $y$, $z$, $a$, $b$), o estado inicial, a relação de transição e o estado de erro. Como o Z3 não assinala overflow, a sua deteção foi programada explicitamente nos nodos `left` e `right`. Testámos o modelo com valores concretos e confirmámos que se comporta como o programa.

    - **b)** Provámos por k-indução que $x \cdot y + z = a \cdot b$ (módulo $2^n$) é um invariante. Com $k = 1$ a prova falha no passo, devido a estados impossíveis; com $k = 2$ fica provada.

    - **c)** Mostrámos que, sem restrições em $a$ e $b$, o estado de erro é atingível. Com $a, b < 2^{n/2}$, provámos que o erro nunca é atingido. A propriedade "não estou em `error`" não é indutiva, por isso foi necessário um invariante reforçado, provado com $k = 2$.

    - **d)** Provámos que o programa termina sempre, para quaisquer $a$ e $b$, usando um variante $V = 2y + w(pc)$ que diminui em cada passo, um invariante auxiliar sobre $y$ e a verificação de que o programa nunca fica bloqueado.

    Juntando as alíneas b), c) e d): com $a, b < 2^{n/2}$, o programa termina sempre em `stop` e, como nesse estado $y = 0$, o invariante dá $z = a \cdot b$. Ou seja, **o programa calcula corretamente o produto**.
    """)
    return


if __name__ == "__main__":
    app.run()
