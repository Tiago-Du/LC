import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## TP3.2 - Raiz quadrada inteira

    * Miguel de Matos Poço Cabral Gonçalves (A110879)
    * Tiago Du (A112235)

    Neste exercício verifica-se a segurança e a terminação de um programa que calcula a
    raiz quadrada inteira de $n$, ou seja, o maior $r$ tal que $r^2 \le n$:

    ```
    1  INPUT n
    2  assume 0 <= n < B
    3  r, s, t = 0, 1, 1
    4  while s <= n:
    5      r, t = r + 1, t + 2
    6      s = s + t
    7  OUTPUT r
    8  assert r^2 <= n < (r+1)^2
    ```

    O programa não faz multiplicações: usa o facto de os quadrados perfeitos crescerem por números
    ímpares sucessivos ($1, 4, 9, 16, \dots$ sobem $+3, +5, +7, \dots$). Ao longo do ciclo mantém-se
    $s = (r+1)^2$ e $t = 2r+1$.

    As variáveis são inteiros sem sinal de $w$ bits ($w$ par), por isso só representam valores até
    $2^w - 1$. O **estado de erro** é o *overflow* na soma $s + t$.

    **Objetivos:**
    1. Modelar o programa como um **CFA** e calcular a **weakest pre-condition** de cada local.
    2. Escrever os sistemas de **CHCs** (orientado às pré e às pós-condições) e resolvê-los com o
       **Spacer** em `BitVec` e `Int`, documentando os limites encontrados.
    3. Determinar o **maior $B$** em função de $w$ para o qual o erro é inacessível, e provar que o
       programa é seguro para $B$ e inseguro para $B+1$.
    4. Provar que o programa **termina sempre**, com uma função de *ranking* codificada em CHCs.
    """)


@app.cell
def _():
    import marimo as mo
    import time
    from z3 import (
        And, BitVec, BitVecSort, BitVecVal, BoolSort, BoolVal,
        ForAll, Function, Implies, Int, IntSort, IntVal,
        Ints, Not, Or, Solver, SolverFor, ULE,
        ULT, ZeroExt, is_expr, sat, simplify, unsat,
    )

    return (
        And,
        BitVec,
        BitVecSort,
        BitVecVal,
        BoolSort,
        BoolVal,
        ForAll,
        Function,
        Implies,
        Int,
        IntSort,
        IntVal,
        Ints,
        Not,
        Or,
        Solver,
        SolverFor,
        ULE,
        ULT,
        ZeroExt,
        is_expr,
        mo,
        sat,
        simplify,
        time,
        unsat,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Domínios: `BitVec` e `Int`

    Para correr tudo nos dois domínios, as operações ficam numa classe:

    - `OpsBV(w)`: inteiros sem sinal de $w$ bits; comparações sem sinal (`ULE`, `ULT`);
      overflow de $s+t$ = "carry" ($(s+t) \bmod 2^w < s$); o assert calcula-se em $2w$ bits para ser exato.
    - `OpsInt(M)`: inteiros matemáticos; overflow = $s + t \ge M$. `M` pode ser um número ou
      uma expressão z3 (usado na prova paramétrica).
    - `B_max(w)` $= (2^{w/2}-1)^2$, o valor obtido na alínea 3.
    """)


@app.cell
def _(
    And,
    BitVec,
    BitVecSort,
    BitVecVal,
    BoolVal,
    Int,
    IntSort,
    IntVal,
    ULE,
    ULT,
    ZeroExt,
    is_expr,
):
    class OpsBV:
        """Inteiros sem sinal de w bits (aritmética modular, comparações sem sinal)."""

        def __init__(self, w):
            self.w, self.M = w, 2 ** w
            self.S = BitVecSort(w)
            self.nome = "BitVec"

        def var(self, x):  return BitVec(x, self.w)
        def c(self, k):    return k if is_expr(k) else BitVecVal(k, self.w)
        def le(self, a, b): return ULE(a, b)
        def lt(self, a, b): return ULT(a, b)
        def ovf(self, a, b): return ULT(a + b, a)          # carry da soma sem sinal
        def ext(self, x):  return ZeroExt(self.w, x)         # 2w bits: contas exatas
        def quad(self, X): return X * X                      # usar sobre ext(...)

        def pre(self, n, B):
            return BoolVal(True) if B >= self.M else ULT(n, self.c(B))

        def assert_ok(self, r, n):                           # r^2 <= n < (r+1)^2 exato
            R, N = self.ext(r), self.ext(n)
            return And(ULE(R * R, N), ULT(N, (R + 1) * (R + 1)))


    class OpsInt:
        """Inteiros matemáticos; overflow = s+t >= M.  M pode ser int ou expressão z3."""

        def __init__(self, M):
            self.M = M
            self.S = IntSort()
            self.nome = "Int"

        def var(self, x):  return Int(x)
        def c(self, k):    return k if is_expr(k) else IntVal(k)
        def le(self, a, b): return a <= b
        def lt(self, a, b): return a < b
        def ovf(self, a, b): return a + b >= self.M
        def ext(self, x):  return x
        def quad(self, X): return X * X
        def pre(self, n, B): return And(0 <= n, n < B)
        def assert_ok(self, r, n): return And(r * r <= n, n < (r + 1) * (r + 1))


    def B_max(w):
        return (2 ** (w // 2) - 1) ** 2

    return B_max, OpsBV, OpsInt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 1. CFA e *weakest pre-condition*

    O programa é representado como um grafo (CFA). Os nós são os pontos do programa:

    - **ℓ0**: início
    - **ℓ1**: teste do `while`
    - **ℓ2**: dentro do ciclo, antes de `s = s + t`
    - **ℓ3**: depois do ciclo (assert)
    - **stop**: fim normal
    - **error**: overflow em `s + t`

    | de → para | condição | o que muda |
    |---|---|---|
    | ℓ0 → ℓ1 | `0 <= n < B` | `r, s, t = 0, 1, 1` |
    | ℓ1 → ℓ2 | `s <= n` | `r, t = r+1, t+2` |
    | ℓ1 → ℓ3 | `s > n` | — |
    | ℓ2 → ℓ1 | sem overflow | `s = s + t` |
    | ℓ2 → error | overflow | — |
    | ℓ3 → stop | assert verdadeiro | — |
    | ℓ3 → error | assert falso | — |

    A **wp** de um local é a condição que tem de ser verdadeira nesse ponto para nunca se chegar a `error`.
    Calcula-se de trás para a frente, com wp(stop) = verdadeiro e wp(error) = falso:

    - **W3**: o assert é verdadeiro.
    - **W2**: não há overflow em `s + t` **e** W1 vale com `s + t` no lugar de `s`.
    - **W1**: se `s <= n`, vale W2 depois de atualizar `r` e `t`; se `s > n`, vale W3.
    - **W0**: para todo o `n` com `0 <= n < B`, vale W1 com `r, s, t = 0, 1, 1`.

    W1 depende de si própria (por causa do ciclo), por isso é resolvida com um **invariante**.

    **Célula seguinte:** a função `wp` escreve estas condições em z3 e `mostrar_wp` imprime-as.
    """)


@app.cell
def _(And, B_max, BoolSort, Function, Implies, Not, OpsBV):
    def wp(ops, B):
        """Devolve (W3, W2, F, W0): W2 e W0 dependem de W1; W1 = F(W1) (maior p.f.)."""
        c = ops.c
        W3 = lambda n, r, s, t: ops.assert_ok(r, n)
        W2 = lambda W1: (lambda n, r, s, t: And(Not(ops.ovf(s, t)), W1(n, r, s + t, t)))
        F = lambda W1: (lambda n, r, s, t: And(
            Implies(ops.le(s, n), W2(W1)(n, r + 1, s, t + 2)),
            Implies(ops.lt(n, s), W3(n, r, s, t))))
        W0 = lambda W1: (lambda n: Implies(ops.pre(n, B), W1(n, c(0), c(1), c(1))))
        return W3, W2, F, W0


    def mostrar_wp(w=8):
        ops = OpsBV(w)
        B = B_max(w)
        n, r, s, t = [ops.var(v) for v in "nrst"]
        W1 = Function("W1", ops.S, ops.S, ops.S, ops.S, BoolSort())
        W3, W2, F, W0 = wp(ops, B)
        print(f"  W3 = {W3(n, r, s, t)}")
        print(f"  W2 = {W2(W1)(n, r, s, t)}")
        print(f"  W1 = {F(W1)(n, r, s, t)}")
        print(f"  W0 = {W0(W1)(n)}")

    return mostrar_wp, wp


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Célula seguinte:** mostra as fórmulas wp de cada local para $w = 8$.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Leitura do output (w = 8):**
    - `ZeroExt(8, x)` estende `x` para 16 bits, para os quadrados serem exatos.
    - `Not(ULT(s + t, s))` é "não há overflow em `s + t`".
    - `W1` aparece dentro da sua própria fórmula: é o efeito do ciclo. Por isso $W_1$ é um ponto fixo
      e precisa de um invariante (alínea 3) ou do Spacer (alínea 2) para ser resolvido.
    - Em `W0`, o `0 <= n` desaparece porque, sem sinal, `n` nunca é negativo.
    """)


@app.cell
def _(mostrar_wp):
    mostrar_wp(8)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. Sistemas de CHCs

    Os CHCs (*Constrained Horn Clauses*) traduzem o CFA em regras lógicas do tipo
    "**se** isto acontece, **então** aquilo também". O Spacer (do z3) tenta encontrar predicados
    que cumpram todas as regras.

    **Sistema orientado às pós-condições** (para a frente, desde o início).
    `R1`, `R2`, `R3` = estados a que se consegue chegar em ℓ1, ℓ2, ℓ3:

    - No início, com `0 <= n < B`, chega-se a ℓ1 com `r, s, t = 0, 1, 1`.
    - De ℓ1, se `s <= n`, chega-se a ℓ2 com `r+1` e `t+2`.
    - De ℓ1, se `s > n`, chega-se a ℓ3.
    - De ℓ2, sem overflow, volta-se a ℓ1 com `s + t`.
    - **Proibido:** estar em ℓ2 com overflow.
    - **Proibido:** estar em ℓ3 com o assert falso.

    **Sistema orientado às pré-condições** (para trás, desde o erro).
    `E1`, `E2`, `E3` = estados de ℓ1, ℓ2, ℓ3 a partir dos quais se chega a `error` (o contrário da wp):

    - Em ℓ2, se há overflow, chega-se a error.
    - Em ℓ2, sem overflow, chega-se a error se de ℓ1 (com `s + t`) se chegar.
    - Em ℓ3, se o assert é falso, chega-se a error.
    - Em ℓ1, chega-se a error se o passo seguinte (ℓ2 ou ℓ3) lá chegar.
    - **Proibido:** o estado inicial ser um destes estados.

    **Resultado do Spacer:** `sat` = programa seguro (e dá os invariantes);
    `unsat` = programa inseguro; `unknown` = não conseguiu (timeout).

    **Célula seguinte:** `chc_pos` e `chc_pre` constroem as regras, `resolver` corre o Spacer,
    `mostrar_modelo` mostra os invariantes encontrados e `experiencias` faz a tabela de limites.
    """)


@app.cell
def _(
    And,
    B_max,
    BoolSort,
    BoolVal,
    ForAll,
    Function,
    Implies,
    Not,
    OpsBV,
    OpsInt,
    Or,
    SolverFor,
    sat,
    simplify,
    time,
    unsat,
):
    def chc_pos(ops, B, com_assert=True, ranking=False):
        """Sistema orientado às pós-condições (alcançabilidade para a frente)."""
        S, c = ops.S, ops.c
        R1 = Function("R1", S, S, S, S, BoolSort())
        R2 = Function("R2", S, S, S, S, BoolSort())
        R3 = Function("R3", S, S, S, S, BoolSort())
        n, r, s, t = X = [ops.var(v) for v in "nrst"]
        regras = [
            Implies(ops.pre(n, B), R1(n, c(0), c(1), c(1))),
            Implies(And(R1(n, r, s, t), ops.le(s, n)), R2(n, r + 1, s, t + 2)),
            Implies(And(R1(n, r, s, t), ops.lt(n, s)), R3(n, r, s, t)),
            Implies(And(R2(n, r, s, t), Not(ops.ovf(s, t))), R1(n, r, s + t, t)),
        ]
        if not ranking:   # na terminação, error é só um local terminal (não é violação)
            regras.append(Implies(And(R2(n, r, s, t), ops.ovf(s, t)), BoolVal(False)))
        if com_assert:
            regras.append(Implies(And(R3(n, r, s, t), Not(ops.assert_ok(r, n))), BoolVal(False)))
        if ranking:  # 4. rho = n - s decresce (ou o ciclo termina) em cada iteração
            s2 = s + t
            decresce = And(ops.le(s, n), Or(ops.lt(n, s2), ops.lt(n - s2, n - s)))
            regras.append(Implies(And(R2(n, r, s, t), Not(ops.ovf(s, t)), Not(decresce)),
                                  BoolVal(False)))
        return regras, {"R1": R1, "R2": R2, "R3": R3}, X


    def chc_pre(ops, B, com_assert=True):
        """Sistema orientado às pré-condições: E_l = not W_l (alcançabilidade de error)."""
        S, c = ops.S, ops.c
        E1 = Function("E1", S, S, S, S, BoolSort())
        E2 = Function("E2", S, S, S, S, BoolSort())
        E3 = Function("E3", S, S, S, S, BoolSort())
        n, r, s, t = X = [ops.var(v) for v in "nrst"]
        regras = [
            Implies(ops.ovf(s, t), E2(n, r, s, t)),
            Implies(And(Not(ops.ovf(s, t)), E1(n, r, s + t, t)), E2(n, r, s, t)),
            Implies(And(ops.le(s, n), E2(n, r + 1, s, t + 2)), E1(n, r, s, t)),
            Implies(And(ops.lt(n, s), E3(n, r, s, t)), E1(n, r, s, t)),
            Implies(And(ops.pre(n, B), E1(n, c(0), c(1), c(1))), BoolVal(False)),
        ]
        if com_assert:
            regras.append(Implies(Not(ops.assert_ok(r, n)), E3(n, r, s, t)))
        return regras, {"E1": E1, "E2": E2, "E3": E3}, X


    def resolver(regras, X, timeout_ms=60_000):
        sol = SolverFor("HORN")            # motor por omissão: Spacer
        sol.set("timeout", timeout_ms)
        for rg in regras:
            sol.add(ForAll(X, rg))
        t0 = time.perf_counter()
        res = sol.check()
        dt = time.perf_counter() - t0
        return res, dt, (sol.model() if res == sat else None)


    def mostrar_modelo(modelo, preds, X, negar=False):
        for nome, P in preds.items():
            f = modelo.eval(P(*X))
            if negar:   # sistema pré: W_l = not E_l
                nome, f = "W" + nome[1:], Not(f)
            print(f"    {nome}(n,r,s,t) = {simplify(f)}")


    def experiencias(ws_bv=(4, 6, 8, 10, 12, 14, 16),
                     ws_int=(4, 6, 8, 10, 12, 16, 20, 24, 32),
                     timeout_ms=30_000, com_assert=False):
        """Tabela de limites: para cada domínio/sistema, sobe w até falhar (timeout/unknown)."""
        print(f"  {'dom':6} {'w':>3} {'sist':4} {'B':>12}  {'res':8} {'tempo':>8}")
        for dom, mk, ws in (("BitVec", OpsBV, ws_bv), ("Int", lambda w: OpsInt(2 ** w), ws_int)):
            for sistema, gerar in (("pos", chc_pos), ("pre", chc_pre)):
                for w in ws:
                    ops, B = mk(w), B_max(w)
                    falhou = False
                    for BB, esperado in ((B, sat), (B + 1, unsat)):
                        regras, _, X = gerar(ops, BB, com_assert)
                        res, dt, _ = resolver(regras, X, timeout_ms)
                        nota = "" if res == esperado else "  <-- limite"
                        print(f"  {dom:6} {w:>3} {sistema:4} {BB:>12}  {str(res):8} {dt:7.2f}s{nota}")
                        falhou |= res != esperado
                    if falhou:
                        break

    return chc_pos, chc_pre, experiencias, mostrar_modelo, resolver


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Célula seguinte:** corre os dois sistemas em `BitVec` com $w=8$, para $B$ (deve dar `sat`)
    e $B+1$ (deve dar `unsat`), e mostra os invariantes/wp encontrados. Depois testa
    com o assert incluído, em `BitVec` e `Int`, para $w = 4, 6$.
    """)


@app.cell
def _(
    B_max,
    OpsBV,
    OpsInt,
    chc_pos,
    chc_pre,
    mostrar_modelo,
    resolver,
    sat,
    unsat,
):
    _W = 8
    for _nome, _gerar, _negar in (("pós-condições", chc_pos, False),
                                  ("pré-condições", chc_pre, True)):
        for _B in (B_max(_W), B_max(_W) + 1):
            _regras, _preds, _X = _gerar(OpsBV(_W), _B, com_assert=False)
            _res, _dt, _mod = resolver(_regras, _X)
            print(f"{_nome}, B = {_B}: {_res} ({_dt:.2f}s)  ->  "
                  f"{'seguro' if _res == sat else 'inseguro' if _res == unsat else '?'}")
            if _mod is not None:
                mostrar_modelo(_mod, _preds, _X, _negar)

    print("\nCom o assert incluído:")
    for _w in (4, 6):
        for _gerar in (chc_pos, chc_pre):
            for _ops in (OpsBV(_w), OpsInt(2 ** _w)):
                _regras, _, _X = _gerar(_ops, B_max(_w), com_assert=True)
                _res, _dt, _ = resolver(_regras, _X)
                print(f"  {_ops.nome:6} w={_w} {_gerar.__name__}: {_res} ({_dt:.2f}s)")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Limites do Spacer

    A tabela de limites demora, por isso só corre quando se carrega num botão.

    **Célula seguinte:** cria o botão.
    """)


@app.cell
def _(mo):
    botao_limites = mo.ui.run_button(label="Correr tabela de limites")
    botao_limites
    return (botao_limites,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Célula seguinte:** quando o botão é carregado, aumenta $w$ em cada domínio e sistema até o
    Spacer falhar (timeout de 30 s). Esperado: em `BitVec` o tempo cresce com $w$ (bit-blasting);
    em `Int` o invariante $s=(r+1)^2$ não é linear, o que dificulta o Spacer. Os resultados desta
    tabela são os limites a documentar.
    """)


@app.cell
def _(botao_limites, experiencias, mo):
    mo.stop(not botao_limites.value, mo.md("Carrega no botão para correr as experiências."))
    experiencias()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3. Maior B

    **Resultado:** o maior B para o qual nunca há overflow é

    $$B = (2^{w/2} - 1)^2$$

    Por exemplo: w = 4 → B = 9; w = 8 → B = 225.

    **Porquê?** Durante o ciclo mantém-se sempre:
    `t = 2r + 1` e `s = (r+1)²` (o próximo quadrado).

    - **Seguro para B:** se `n < B`, a maior soma que o programa calcula é `(r+2)²`, que ainda
      é menor que `2^w`. Logo nunca há overflow.
    - **Inseguro para B + 1:** passa a ser permitido `n = B`. O ciclo chega a `s = n`, entra mais
      uma vez e calcula `s + t = 2^w`, que já não cabe em w bits → overflow.

    **Exemplo (w = 4, valores até 15):** com `n = 9` o programa faz `s = 1, 4, 9` e depois
    tenta `9 + 7 = 16` → overflow. Por isso B = 9 é o limite.

    **Célula seguinte:** confirma a fórmula por força bruta, prova a segurança com o z3
    (para w concretos e para w qualquer), prova a insegurança para B + 1 e mostra o
    contra-exemplo w = 4, n = 9.
    """)


@app.cell
def _(And, BoolVal, Implies, Int, Ints, Not, Solver, sat, unsat, wp):
    def simular(n, w, traco=False):
        M = 2 ** w
        r, s, t = 0, 1, 1
        while s <= n:
            r, t = (r + 1) % M, (t + 2) % M
            if traco:
                print(f"    r={r} t={t} s={s}  ->  s+t={s + t}")
            if s + t >= M:
                return "error"
            s = s + t
        return "stop"


    def B_max_forca_bruta(w):
        """Maior B tal que todo o n < B é seguro = primeiro n inseguro."""
        for n in range(2 ** w):
            if simular(n, w) == "error":
                return n
        return 2 ** w


    def valido(f, hip=BoolVal(True), timeout_ms=20_000):
        sol = Solver()
        sol.set("timeout", timeout_ms)
        sol.add(hip, Not(f))
        res = sol.check()
        if res == unsat:
            return "válido"
        if res == sat:
            return f"FALSO  (contra-exemplo: {sol.model()})"
        return "desconhecido"


    def invariante(ops, B, m):
        c = ops.c
        return lambda n, r, s, t: And(
            ops.le(c(0), r), ops.le(r, c(m - 2)),
            t == 2 * r + 1,
            ops.ext(s) == ops.quad(ops.ext(r) + 1),
            ops.le(ops.quad(ops.ext(r)), ops.ext(n)),
            ops.pre(n, B))


    def prova_seguro(ops, B, m, hip=BoolVal(True)):
        """I é pós-ponto fixo de F (logo I => W1) e pre => I(n,0,1,1)  =>  W0 válido."""
        n, r, s, t = [ops.var(v) for v in "nrst"]
        c = ops.c
        I = invariante(ops, B, m)
        _, _, F, W0 = wp(ops, B)
        print(f"    W0(I)       : {valido(W0(I)(n), hip)}")
        print(f"    I => F(I)   : {valido(Implies(I(n, r, s, t), F(I)(n, r, s, t)), hip)}")
        sem_wrap = Implies(And(I(n, r, s, t), ops.le(s, n)),
                           And(Not(ops.ovf(r, c(1))), Not(ops.ovf(t, c(2)))))
        print(f"    r+1, t+2 sem overflow : {valido(sem_wrap, hip)}")


    def prova_inseguro_parametrica():
        """n = B = (m-1)^2: o ciclo chega a r = m-2 e aí s+t = m^2 = 2^w."""
        m = Int("m")
        r, s, t = Ints("r s t")
        M, n = m * m, (m - 1) * (m - 1)
        hip = m >= 2
        J = lambda r, s, t: And(0 <= r, r <= m - 2, t == 2 * r + 1, s == (r + 1) * (r + 1))
        print(f"    J(0,1,1)                          : {valido(J(0, 1, 1), hip)}")
        passo = Implies(And(J(r, s, t), r < m - 2),
                        And(s <= n, s + t + 2 < M, J(r + 1, s + t + 2, t + 2)))
        print(f"    J, r<m-2 => entra, sem ovf, J'     : {valido(passo, hip)}")
        final = Implies(And(J(r, s, t), r == m - 2), And(s <= n, s + t + 2 >= M))
        print(f"    J, r=m-2 => entra e s+t >= 2^w     : {valido(final, hip)}")

    return (
        B_max_forca_bruta,
        prova_inseguro_parametrica,
        prova_seguro,
        simular,
        valido,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Célula seguinte:** compara força bruta com a fórmula ($w = 2..12$), prova a segurança
    em `BitVec` ($w = 4, 8, 16$) e em `Int` paramétrico, prova a insegurança para $B+1$ e mostra
    o contra-exemplo $w=4,\ n=9$.
    """)


@app.cell
def _(
    B_max,
    B_max_forca_bruta,
    Int,
    OpsBV,
    OpsInt,
    prova_inseguro_parametrica,
    prova_seguro,
    simular,
):
    for _w in range(2, 13, 2):
        print(f"w={_w:<2}  força bruta: {B_max_forca_bruta(_w):>5}   fórmula: {B_max(_w):>5}")

    for _w in (4, 8, 16):
        print(f"Prova BitVec w={_w} (B = {B_max(_w)}):")
        prova_seguro(OpsBV(_w), B_max(_w), 2 ** (_w // 2))

    _m = Int("m")
    print("Prova paramétrica em Int (m = 2^(w/2) >= 2, M = m^2, B = (m-1)^2):")
    prova_seguro(OpsInt(_m * _m), (_m - 1) * (_m - 1), _m, hip=_m >= 2)

    print("Inseguro para B+1 (paramétrico, n = B):")
    prova_inseguro_parametrica()
    print("Contra-exemplo w = 4, n = 9 (permitido com B+1 = 10):")
    print("  ->", simular(9, 4, traco=True))


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 4. Terminação

    Queremos provar que o programa **nunca fica num ciclo infinito**.

    **Ideia:** usar uma **função de *ranking*** — um valor que é sempre ≥ 0 dentro do ciclo e que
    **diminui** em cada iteração. Como não pode diminuir para sempre sem ficar negativo, o ciclo
    tem de acabar.

    Aqui usamos:

    $$\rho = n - s$$

    - **É ≥ 0 dentro do ciclo:** o ciclo só corre enquanto `s <= n`.
    - **Diminui em cada iteração:** `s` aumenta sempre (soma-se `t`, que é ≥ 1), logo `n - s` fica
      menor. Ou então `s` passa `n` e o ciclo termina.
    - **E o overflow?** Se acontecer, o programa vai para `error`, que também é um fim.
      Portanto, em qualquer caso, o programa termina.

    **Em CHCs:** junta-se ao sistema das pós-condições uma regra que proíbe uma iteração em que
    $\rho$ **não** diminua:

    > se estou em ℓ2, não há overflow e $\rho$ não diminui → **falso**

    Se o Spacer responder `sat`, a regra nunca é violada, ou seja, o programa termina.
    Testa-se com $B = 2^w$ (todos os inputs possíveis).

    **Célula seguinte:** `terminacao` corre este sistema em `BitVec` e `Int` para vários w e
    verifica também a propriedade para w qualquer, diretamente com o z3.
    """)


@app.cell
def _(And, Implies, Ints, OpsBV, OpsInt, Or, chc_pos, resolver, sat, valido):
    def terminacao(ws_bv=(4, 6, 8, 10), ws_int=(4, 8, 16, 32), timeout_ms=60_000):
        """B = 2^w: todas as entradas; sat => rho = n - s decresce em todas as iterações."""
        for mk, ws in ((OpsBV, ws_bv), (lambda w: OpsInt(2 ** w), ws_int)):
            for w in ws:
                ops = mk(w)
                regras, _, X = chc_pos(ops, 2 ** w, com_assert=False, ranking=True)
                res, dt, _ = resolver(regras, X, timeout_ms)
                print(f"    {ops.nome:6} w={w:<3} {str(res):8} {dt:6.2f}s"
                      f"   {'termina' if res == sat else '?'}")
        # versão paramétrica direta (Int, qualquer w): t >= 1 é invariante
        n, s, t = Ints("n s t")
        s2 = s + t
        dec = Implies(And(s <= n, t >= 1), Or(n < s2, And(0 <= n - s2, n - s2 < n - s)))
        print(f"    paramétrica (s<=n, t>=1 => rho decresce): {valido(dec)}")


    # =============================================================================
    return (terminacao,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Célula seguinte:** corre a verificação da terminação.
    """)


@app.cell
def _(terminacao):
    terminacao()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    * Link LLM's: https://share.gemini.google/RGqZ8t0EQqhJ
    """)


if __name__ == "__main__":
    app.run()
