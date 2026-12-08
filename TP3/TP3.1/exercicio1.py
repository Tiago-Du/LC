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
    ## TP3.1 - EXCLUSÃO MÚTUA NUM ANEL COM TESTEMUNHO
    * Miguel de Matos Poço Cabral Gonçalves (A110879)
    * Tiago Du (A112235)
    """)
    return


@app.cell
def _():
    import ast
    import io
    import os
    import time
    from contextlib import redirect_stdout

    import marimo as mo
    import z3

    return ast, io, mo, os, redirect_stdout, time, z3


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Exclusão mútua num anel com testemunho

    ## Problema

    $N$ processos estão dispostos em anel. O processo $i$ tem três variáveis
    booleanas: $w_i$ (à espera), $c_i$ (na secção crítica) e $t_i$ (tem o
    testemunho). No estado inicial todos os processos estão inativos e só o
    processo $0$ tem o testemunho. Em cada transição move-se um único processo
    $i$, de acordo com uma das regras:

    * **pedir**: um processo inativo passa a estar à espera;
    * **entrar**: um processo à espera e com testemunho entra na secção crítica;
    * **sair**: um processo na secção crítica passa a inativo e o testemunho
      passa para o processo $(i+1) \bmod N$;
    * **passar**: um processo inativo com testemunho entrega-o ao processo
      $(i+1) \bmod N$.

    O estado de erro é $\bigvee_{i<j} c_i \wedge c_j$, isto é, dois processos
    não podem estar em simultâneo na secção crítica.

    ## Abordagem

    **Modelação como SFOTS.** O sistema é um sistema de transições com
    variáveis de estado em lógica de primeira ordem $\langle X, I, T, E\rangle$:
    variáveis $X$, estados iniciais $I$, relação de transição $T$ e estados de
    erro $E$. A classe `SFOTS` tem a mesma interface da do notebook
    `cap4_1_mc_interpolantes.py`, para que os algoritmos do repositório LC a
    possam usar sem alterações. A classe `Anel` constrói $I$, $T$ e $E$ para
    qualquer $N \ge 2$.

    **Duas codificações.** Com `inteiro=False` as variáveis são booleanas
    (SFOTS proposicional, itens 1, 2 e interpolantes). O PDR de `pdr_lia.py`
    trabalha com aritmética inteira, por isso com `inteiro=True` cada variável
    é um inteiro restrito a $\{0, 1\}$ pela fórmula `dominio`. Com `perda=True`
    junta-se a regra `regenerar` (item 4).

    **Reutilização do repositório LC.** Os ficheiros `pdr_lia.py` e
    `cap4_1_mc_interpolantes.py` são notebooks marimo, pelo que não se importam como módulos normais.
    A função `carrega` extrai com `ast` as funções e classes de que
    dependemos e executa-as aqui, sem correr os notebooks. Os ficheiros têm de
    estar na mesma pasta, numa pasta acima, ou numa pasta indicada pela
    variável de ambiente `LC_DIR`.

    **Verificação independente.** Os invariantes obtidos pelos algoritmos são
    sempre confirmados só com `z3.Solver`, sem usar o código que os produziu.

    ## Correspondência com o enunciado

    | Item | Conteúdo | Nome neste notebook |
    |---|---|---|
    | 1 | SFOTS proposicional parametrizado por $N$ | `SFOTS`, `Anel`, `item1` |
    | 2 | $k$-indução falha para $k$ pequeno | `k_inducao`, `porque_inalcancavel`, `item2` |
    | 3 | PDR e interpolantes com invariante indutivo | `CFA`, `corre_pdr`, `corre_interpolantes`, `verifica_certificado`, `item3` |
    | 4 | Variante com perda do testemunho | `Anel(perda=True)`, `bmc`, `item4` |
    | 5 | Comparação PDR / interpolantes / Spacer | `corre_spacer`, `item5` |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Carregar o código do repositório LC

    `carrega(ficheiro, nomes)` lê o ficheiro, percorre a árvore sintática e
    guarda o código das funções e classes pedidas. Depois executa-as num
    espaço de nomes que já contém o `z3`. `pdr_lia()` devolve `mbp`,
    `literais`, `conj`, `Limite` e `PDR`. `interpolantes()` devolve as funções
    de `cap4_1_mc_interpolantes.py`, incluindo `model_check` e `itp_spacer`.
    O resultado fica em cache para só se extrair uma vez.
    """)
    return


@app.cell
def _(ast, os, z3):
    def _procura(ficheiro):
        aqui = os.path.dirname(os.path.abspath(__file__))
        pastas = [os.environ.get("LC_DIR", ""), os.getcwd()]
        for base in (aqui, os.getcwd()):
            p = base
            for _ in range(4):
                pastas.append(p)
                p = os.path.dirname(p)
        for d in pastas:
            f = os.path.join(d, ficheiro)
            if d and os.path.isfile(f):
                return f
        raise FileNotFoundError(f"{ficheiro} não encontrado (use a variável LC_DIR)")


    def carrega(ficheiro, nomes):
        """Extrai as funções/classes `nomes` de um notebook marimo e devolve o seu espaço de nomes."""
        caminho = _procura(ficheiro)
        with open(caminho, encoding="utf-8") as fh:
            fonte = fh.read()
        achados = {}
        for no in ast.walk(ast.parse(fonte)):
            if isinstance(no, (ast.FunctionDef, ast.ClassDef)) and no.name in nomes and no.name not in achados:
                achados[no.name] = ast.unparse(no)
        falta = [n for n in nomes if n not in achados]
        if falta:
            raise RuntimeError(f"{ficheiro}: não encontrei {falta}")
        ns = {"z3": z3}
        for n in nomes:
            exec(achados[n], ns)
        return ns


    _cache = {}


    def pdr_lia():
        if "pdr" not in _cache:
            _cache["pdr"] = carrega("pdr_lia.py", ["mbp", "literais", "conj", "Limite", "PDR"])
        return _cache["pdr"]


    def interpolantes():
        if "itp" not in _cache:
            _cache["itp"] = carrega("cap4_1_mc_interpolantes.py",
                                    ["free_vars", "tem_quantificadores", "simplifica", "itp_spacer",
                                     "unsat", "iguais", "model_check"])
        return _cache["itp"]

    return carrega, interpolantes, pdr_lia


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Item 1 — SFOTS do anel, parametrizado por $N$

    **`SFOTS`** guarda $X$ (o tipo de cada variável de estado), $I$, $T$ e $E$.
    Tem um conjunto de variáveis "base" e cria cópias com prefixo
    (`clone(p, i)`), que servem para desdobrar a relação de transição em
    vários passos. `em` substitui as variáveis base de uma fórmula por uma
    cópia e `para_base` faz o inverso.

    **`Anel`** nomeia as variáveis `w0, c0, t0, w1, ...`. Cada regra é descrita
    por uma guarda e por um dicionário de efeitos (`regra`). `passo` junta a
    guarda, os efeitos e a condição de que tudo o resto fica igual, o que
    garante que só um processo se move por transição.

    * $I$: nenhum processo está à espera nem na secção crítica, e só $t_0$ é
      verdadeira.
    * $T$: disjunção de `passo` sobre todos os processos e regras.
    * $E$: $\bigvee_{i<j} c_i \wedge c_j$.
    * `inv_manual`: invariante indutivo escrito à mão, **no máximo um
      testemunho** e $c_i \to t_i$ para todo o $i$. Serve de referência nos
      itens seguintes.

    Os métodos `concreto`, `mostra`, `identifica` e `mostra_traco` convertem
    modelos do Z3 em estados legíveis (`p0:w  p1:ct ...`) e descobrem que regra
    levou de um estado ao seguinte.
    """)
    return


@app.cell
def _(z3):
    class SFOTS:
        """Mesma interface do SFOTS de cap4_1_mc_interpolantes.py: <X, I, T, E>."""

        def __init__(self, X, I, T, E):
            self.X, self.I, self.T, self.E = X, I, T, E
            self._c = {}
            self.base = {v: z3.Const(v, s) for v, s in X.items()}

        def clone(self, p, i):
            if (p, i) not in self._c:
                self._c[(p, i)] = {v: z3.Const(f"{p}{i}.{v}", s) for v, s in self.X.items()}
            return self._c[(p, i)]

        def em(self, f, st):
            return z3.substitute(f, *[(self.base[v], st[v]) for v in self.X])

        def para_base(self, f, st):
            return z3.substitute(f, *[(st[v], self.base[v]) for v in self.X])


    class Anel:
        """N processos em anel; o processo i tem as variáveis w_i (espera), c_i (secção crítica), t_i (testemunho).

        inteiro=False : variáveis booleanas (SFOTS proposicional, item 1);
        inteiro=True  : variáveis inteiras em {0,1} (necessário para o PDR LIA);
        perda=True    : junta a regra `regenerar` (item 4).
        """

        def __init__(self, N, inteiro=False, perda=False):
            assert N >= 2, "N >= 2"
            self.N, self.inteiro, self.perda = N, inteiro, perda
            sort = z3.IntSort() if inteiro else z3.BoolSort()
            self.nomes = [f"{v}{i}" for i in range(N) for v in "wct"]
            self.sfots = SFOTS({n: sort for n in self.nomes}, self.I, self.T, self.E)
            self.regras = ["pedir", "entrar", "sair", "passar"] + (["regenerar"] if perda else [])

        # --- auxiliares
        def v(self, s, x, i):
            a = s[f"{x}{i}"]
            return (a == 1) if self.inteiro else a

        def val(self, b):
            return z3.IntVal(int(b)) if self.inteiro else z3.BoolVal(b)

        def dominio(self, s):
            return z3.And([z3.And(s[n] >= 0, s[n] <= 1) for n in self.nomes]) if self.inteiro else z3.BoolVal(True)

        def regra(self, nome, i):
            """(guarda(s), efeitos) da regra `nome` aplicada ao processo i. Efeitos: variável -> novo valor."""
            j = (i + 1) % self.N
            L = lambda s, x: self.v(s, x, i)
            inativo = lambda s: z3.And(z3.Not(L(s, "w")), z3.Not(L(s, "c")))
            if nome == "pedir":
                return inativo, {f"w{i}": True}
            if nome == "entrar":
                return (lambda s: z3.And(L(s, "w"), L(s, "t"))), {f"w{i}": False, f"c{i}": True}
            if nome == "sair":
                return (lambda s: L(s, "c")), {f"c{i}": False, f"t{i}": False, f"t{j}": True}
            if nome == "passar":
                return (lambda s: z3.And(inativo(s), L(s, "t"))), {f"t{i}": False, f"t{j}": True}
            if nome == "regenerar":
                return (lambda s: z3.And(L(s, "w"), z3.Not(L(s, "t")))), {f"t{i}": True}
            raise ValueError(nome)

        def passo(self, s, t, nome, i):
            """Transição em que só o processo i se move (a regra `nome`); o resto mantém-se."""
            guarda, ef = self.regra(nome, i)
            return z3.And([guarda(s)] + [t[n] == (self.val(ef[n]) if n in ef else s[n]) for n in self.nomes])

        # --- o SFOTS
        def I(self, s):
            c = [z3.And(z3.Not(self.v(s, "w", i)), z3.Not(self.v(s, "c", i)),
                        self.v(s, "t", i) if i == 0 else z3.Not(self.v(s, "t", i))) for i in range(self.N)]
            return z3.And(c + [self.dominio(s)])

        def T(self, s, t):
            r = z3.Or([self.passo(s, t, nm, i) for i in range(self.N) for nm in self.regras])
            return z3.And(r, self.dominio(t))

        def E(self, s):
            N = self.N
            return z3.Or([z3.And(self.v(s, "c", i), self.v(s, "c", j)) for i in range(N) for j in range(i + 1, N)])

        # --- invariante indutivo "à mão": no máximo um testemunho e c_i -> t_i
        def inv_manual(self, s):
            N = self.N
            amo = [z3.Not(z3.And(self.v(s, "t", i), self.v(s, "t", j))) for i in range(N) for j in range(i + 1, N)]
            cr = [z3.Implies(self.v(s, "c", i), self.v(s, "t", i)) for i in range(N)]
            return z3.And(amo + cr + [self.dominio(s)])

        # --- apresentação de estados (valores concretos)
        def bool_de(self, e):
            e = z3.simplify(e)
            return z3.is_true(e) if z3.is_bool(e) else e.as_long() == 1

        def concreto(self, modelo, st):
            return {n: self.bool_de(modelo.eval(st[n], model_completion=True)) for n in self.nomes}

        def mostra(self, st):
            return "  ".join(f"p{i}:" + ("".join(x for x in "wct" if st[f'{x}{i}']) or "-") for i in range(self.N))

        def identifica(self, a, b):
            """Que regra (e processo) leva o estado concreto a ao estado concreto b?"""
            va = {n: self.val(a[n]) for n in self.nomes}
            vb = {n: self.val(b[n]) for n in self.nomes}
            for nm in self.regras:
                for i in range(self.N):
                    if z3.is_true(z3.simplify(self.passo(va, vb, nm, i))):
                        return f"{nm}({i})"
            return "?"

        def mostra_traco(self, traco):
            linhas = []
            for k, st in enumerate(traco):
                reg = f"  <- {self.identifica(traco[k - 1], st)}" if k else "  (inicial)"
                linhas.append(f"    {k}: {self.mostra(st)}{reg}")
            return "\n".join(linhas)

    return Anel, SFOTS


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Ferramentas comuns

    * `unsat(*fs)`: verdadeiro se a conjunção das fórmulas é insatisfazível.
      Falha se o Z3 responder `unknown`, para nunca confundir "não sei" com
      "não há".
    * `bmc(anel, kmax)`: *bounded model checking*. Desdobra $I \wedge T^k$ e
      procura, para $k = 0, 1, \ldots, k_{max}$, um estado de erro. Devolve o
      traço de estados concretos ou `None`.
    * `verifica_invariante(sf, Inv)`: verificação independente, só com
      `z3.Solver`, de que `Inv` é invariante indutivo que prova a segurança:
      $I \to Inv$, $Inv \wedge T \to Inv'$ e $Inv \wedge E$ insatisfazível.
    * `tamanho(f)`: dimensão de uma fórmula, número de nós do DAG e número de
      conjuntos de topo. É a medida usada no item 5.
    * `ok(d)` e `cabecalho(t)`: formatação das mensagens.
    """)
    return


@app.cell
def _(z3):
    def unsat(*fs):
        s = z3.Solver()
        s.add(*fs)
        r = s.check()
        assert r != z3.unknown, "o solver respondeu unknown"
        return r == z3.unsat


    def bmc(anel, kmax):
        """Procura um traço de I até E com <= kmax transições. Devolve a lista de estados concretos, ou None."""
        sf = anel.sfots
        X = [sf.clone("B", i) for i in range(kmax + 1)]
        s = z3.Solver()
        s.add(sf.I(X[0]))
        for k in range(kmax + 1):
            if k:
                s.add(sf.T(X[k - 1], X[k]))
            s.push()
            s.add(sf.E(X[k]))
            if s.check() == z3.sat:
                m = s.model()
                return [anel.concreto(m, X[i]) for i in range(k + 1)]
            s.pop()
        return None


    def verifica_invariante(sf, Inv):
        """Verificação independente (apenas com z3.Solver): I -> Inv, Inv ∧ T -> Inv', Inv ∧ E insat.
        Inv está escrita nas variáveis base de sf."""
        a, b = sf.clone("V", 0), sf.clone("V", 1)
        return {
            "I → Inv": unsat(sf.I(a), z3.Not(sf.em(Inv, a))),
            "Inv ∧ T → Inv'": unsat(sf.em(Inv, a), sf.T(a, b), z3.Not(sf.em(Inv, b))),
            "Inv ∧ E insat": unsat(sf.em(Inv, a), sf.E(a)),
        }


    def tamanho(f):
        """(nº de nós do DAG, nº de conjuntos de topo)."""
        vistos = set()

        def rec(e):
            if e.get_id() in vistos:
                return
            vistos.add(e.get_id())
            for c in e.children():
                rec(c)

        f = z3.simplify(f)
        rec(f)
        return len(vistos), (len(f.children()) if z3.is_and(f) else 1)


    def ok(d):
        return " ".join(f"{k}: {'✔' if v else '✘'}" for k, v in d.items())


    def cabecalho(t):
        print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)

    return bmc, cabecalho, ok, tamanho, unsat, verifica_invariante


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Execução dos itens

    Os itens 1 a 4 usam o mesmo $N$, escolhido abaixo. O texto que cada item
    escreve é recolhido por `captura` e mostrado em blocos de código. O item 5
    tem os seus próprios controlos e mostra as linhas da tabela à medida que
    ficam prontas, porque é o mais demorado.
    """)
    return


@app.cell
def _(io, mo, redirect_stdout):
    def captura(f, *args, **kwargs):
        buf = io.StringIO()
        with redirect_stdout(buf):
            f(*args, **kwargs)
        return buf.getvalue()


    class _Vivo:
        """Escreve o texto no ecrã à medida que é produzido."""

        def __init__(self):
            self.texto = ""

        def write(self, s):
            self.texto += s
            mo.output.replace(mo.md(f"```text\n{self.texto}\n```"))
            return len(s)

        def flush(self):
            pass


    def captura_ao_vivo(f, *args, **kwargs):
        with redirect_stdout(_Vivo()):
            f(*args, **kwargs)


    N_ui = mo.ui.slider(2, 5, value=3, label="N (itens 1 a 4)", show_value=True)
    N_ui
    return N_ui, captura, captura_ao_vivo


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Item 1 — Verificação de sanidade

    `item1` constrói o anel proposicional e confirma três coisas:

    1. $I \wedge E$ é insatisfazível, isto é, o estado inicial não é de erro.
    2. O BMC até 12 passos **não** encontra erro, como esperado para o sistema
       seguro.
    3. O invariante manual (`no máximo um testemunho` e $c_i \to t_i$) é
       indutivo e exclui o erro, verificado de forma independente.
    """)
    return


@app.cell
def _(Anel, bmc, cabecalho, ok, unsat, verifica_invariante):
    def item1(N=3):
        cabecalho(f"ITEM 1 — SFOTS proposicional parametrizado por N (aqui N = {N})")
        a = Anel(N)
        sf = a.sfots
        print(f"  {len(a.nomes)} variáveis booleanas: {', '.join(a.nomes)}")
        print("  I: todos inativos, só t_0.   E: ⋁_{i<j} c_i ∧ c_j.")
        print("  T: ⋁_{i, regra ∈ {pedir, entrar, sair, passar}} (guarda_i ∧ efeitos ∧ resto inalterado)")
        x0 = sf.base
        print(f"  I ∧ E insatisfazível: {unsat(sf.I(x0), sf.E(x0))}")
        print(f"  BMC até 12 passos encontra erro: {bmc(a, 12) is not None}")
        inv = a.inv_manual(sf.base)
        print("  Invariante manual  (no máximo um testemunho ∧ ⋀ c_i → t_i):")
        print("   ", ok(verifica_invariante(sf, inv)))
        return a

    return (item1,)


@app.cell
def _(N_ui, captura, item1, mo):
    _saida = captura(item1, N_ui.value)
    mo.md(f"```text\n{_saida}\n```")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Item 2 — A $k$-indução falha para $k$ pequeno

    **Ideia.** A $k$-indução prova $P = \neg E$ se (base) nenhum dos primeiros
    $k$ estados de um traço inicial é de erro e (passo) $k$ estados
    consecutivos sem erro nunca são seguidos de um estado de erro. O passo
    parte de estados **arbitrários**, não necessariamente acessíveis.

    **Porque falha.** O erro exige dois testemunhos, mas estados com dois
    testemunhos nunca são acessíveis, porque o estado inicial tem um e todas as
    regras preservam o seu número. Só que, a partir de um desses estados
    inacessíveis, há traços de comprimento arbitrário sem erro, já que os
    testemunhos circulam no anel sem colidir e os $w$ e $c$ têm folga para
    variar. O invariante que exclui estes estados, a unicidade do testemunho,
    não é $k$-indutivo por si só.

    **O que o código faz.**

    * `k_inducao(sf, k, simples)` verifica o caso base e o passo. Com
      `simples=True` acrescenta a restrição de **traços simples**: os $k+1$
      estados do passo têm de ser dois a dois diferentes. Devolve o
      contra-exemplo ao passo quando existe.
    * `porque_inalcancavel` explica, a partir do invariante manual, porque é
      que o primeiro estado do contra-exemplo não é acessível: mais de um
      testemunho, ou um processo na secção crítica sem testemunho.
    * `item2` percorre $k = 1, 2, \ldots$, mostra os contra-exemplos para
      $k = 1$, $k = 2$ e o último $k$ testado, e indica o primeiro $k$ para o
      qual a propriedade é provada, se existir.
    """)
    return


@app.cell
def _(Anel, cabecalho, unsat, z3):
    def k_inducao(sf, k, simples=False):
        """k-indução para P = ¬E. Devolve (caso_base_ok, passo_ok, contra-exemplo do passo ou None)."""
        P = lambda s: z3.Not(sf.E(s))
        # caso base: nenhum dos estados X_0..X_{k-1} de um traço inicial é de erro
        B = [sf.clone("KB", i) for i in range(k)]
        base = unsat(sf.I(B[0]), *[sf.T(B[i], B[i + 1]) for i in range(k - 1)], z3.Or([sf.E(s) for s in B]))
        # passo: P(X_0..X_{k-1}) ∧ T^k -> P(X_k)
        X = [sf.clone("KS", i) for i in range(k + 1)]
        s = z3.Solver()
        s.add(*[P(X[i]) for i in range(k)], *[sf.T(X[i], X[i + 1]) for i in range(k)], sf.E(X[k]))
        if simples:
            for i in range(k + 1):
                for j in range(i + 1, k + 1):
                    s.add(z3.Or([X[i][v] != X[j][v] for v in sf.X]))
        if s.check() == z3.sat:
            return base, False, X, s.model()
        return base, True, None, None


    def porque_inalcancavel(a, estado):
        """Explica porque é que o estado não é acessível, usando o invariante manual (verificado no item 1)."""
        N = a.N
        t = [i for i in range(N) if estado[f"t{i}"]]
        c = [i for i in range(N) if estado[f"c{i}"]]
        razoes = []
        if len(t) > 1:
            razoes.append(f"há {len(t)} testemunhos (nos processos {t}); o inicial tem um e todas as regras preservam o número de testemunhos")
        for i in c:
            if not estado[f"t{i}"]:
                razoes.append(f"o processo {i} está na secção crítica sem testemunho (c_{i} ∧ ¬t_{i}); só se entra com testemunho e este só sai de i em `sair`")
        return razoes


    def unsat_inv(a, estado):
        """True se o estado concreto satisfaz o invariante manual."""
        sf = a.sfots
        conc = {n: a.val(estado[n]) for n in a.nomes}
        return z3.is_true(z3.simplify(sf.em(a.inv_manual(sf.base), conc)))


    def item2(N=3, kmax=None, simples=True):
        cabecalho(f"ITEM 2 — a k-indução falha para k pequeno (N = {N}, {'traços simples' if simples else 'sem restrição de traços simples'})")
        a = Anel(N)
        sf = a.sfots
        inv = a.inv_manual(sf.base)
        kmax = kmax or 2 * N + 2
        primeiro = None
        for k in range(1, kmax + 1):
            base, passo, X, m = k_inducao(sf, k, simples)
            print(f"  k = {k}: caso base {'✔' if base else '✘'}   passo indutivo {'✔' if passo else '✘'}")
            if passo and base:
                primeiro = k
                break
            if not passo and k in (1, 2, kmax):
                tr = [a.concreto(m, X[i]) for i in range(k + 1)]
                print(f"    contra-exemplo ao passo (k = {k}): {k} estados sem erro, seguidos de um estado de erro")
                print(a.mostra_traco(tr).replace("(inicial)", "(arbitrário)"))
                s0 = tr[0]
                print(f"    o 1.º estado viola o invariante indutivo: {not unsat_inv(a, s0)}")
                for r in porque_inalcancavel(a, s0):
                    print("    não é acessível: " + r)
        if primeiro:
            print(f"  => a k-indução só prova a propriedade a partir de k = {primeiro}.")
        else:
            print(f"  => até k = {kmax} o passo indutivo continua a falhar.")
        print("  Razão: o erro precisa de 2 testemunhos, e esses estados nunca são acessíveis; mas há traços de comprimento\n"
              "  arbitrário a partir deles (os testemunhos circulam no anel sem colidir, e os w, c têm folga para variar).\n"
              "  O invariante que exclui estes estados é a 'unicidade do testemunho', que não é k-indutiva por si só.\n"
              "  Sem a condição de traços simples, falha para qualquer k se N ≥ 3.")

    return (item2,)


@app.cell
def _(N_ui, captura, item2, mo):
    _saida = captura(item2, N_ui.value)
    mo.md(f"```text\n{_saida}\n```")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Item 3 — PDR e interpolantes com invariantes

    Verifica-se a segurança com dois algoritmos do capítulo 4, ambos a partir
    do mesmo anel.

    ## PDR (`pdr_lia.py`)

    O PDR do repositório LC recebe um **CFA** (autómato de fluxo de controlo)
    com um predicado por local e uma relação $\tau(X, X')$ por ramo. A classe
    `CFA` reproduz essa interface. `cfa_do_anel` traduz o SFOTS (versão
    **inteira**) em três ramos:

    * `system → loop` com $I$;
    * `loop → loop` com $T$;
    * `loop → error` com $E$ e as variáveis inalteradas.

    `corre_pdr` executa o PDR e devolve o resultado (`sat` se é seguro e
    `unsat` se há erro), os predicados por local (o invariante em `loop`) e o
    tempo.

    ## Interpolantes e invariantes (`cap4_1_mc_interpolantes.py`)

    `corre_interpolantes` chama `model_check` sobre a versão **booleana**, com
    interpolantes calculados via CHCs (`itp_spacer`) e a estratégia
    `"alternada"`. Se o sistema for seguro, devolve um certificado
    $(S, n, m)$, em que $S$ é um invariante de $T$, $R_n \to S$ e
    $U_m \wedge S$ é insatisfazível. Aqui $R_n$ são os estados alcançáveis em
    $n$ passos a partir de $I$ e $U_m$ os que chegam a $E$ em $m$ passos.

    `verifica_certificado` confirma de forma independente as três condições e
    ainda que não há traços de $I$ a $E$ com menos de $n + m$ transições.
    """)
    return


@app.cell
def _(pdr_lia, time, z3):
    class CFA:
        """Mesma interface do CFA de pdr_lia.py: um predicado por local, uma relação τ(X,X') por ramo."""

        def __init__(self, nomes, ramos, programa="", init="system", error="error"):
            self.nomes = nomes
            self.X = [z3.Int(n) for n in nomes]
            self.Xp = [z3.Int(n + "'") for n in nomes]
            self.init, self.error = init, error
            self.ramos, self.programa = ramos, programa
            self.locais = sorted({l for e in ramos for l in e}, key=lambda l: (l != init, l == error))

        def linha(self, f):
            return z3.substitute(f, *zip(self.X, self.Xp))

        def entradas(self, l):
            return [(a, t) for (a, b), t in self.ramos.items() if b == l]


    def cfa_do_anel(a):
        """O SFOTS (versão inteira) como CFA: system -> loop (I), loop -> loop (T), loop -> error (E)."""
        assert a.inteiro
        sf = a.sfots
        base = sf.base
        prime = {n: z3.Int(n + "'") for n in a.nomes}
        ident = z3.And([prime[n] == base[n] for n in a.nomes])
        return CFA(a.nomes,
                   {("system", "loop"): sf.I(prime),
                    ("loop", "loop"): sf.T(base, prime),
                    ("loop", "error"): z3.And(sf.E(base), ident)},
                   f"anel com testemunho, N = {a.N}")


    def corre_pdr(a, max_N=12, max_passos=3000):
        PDR = pdr_lia()["PDR"]
        p = PDR(cfa_do_anel(a), max_N=max_N, max_passos=max_passos)
        t0 = time.time()
        res, tst = p.resolve()
        return p, res, tst, time.time() - t0

    return CFA, corre_pdr


@app.cell
def _(interpolantes, time, unsat, z3):
    def corre_interpolantes(a, max_iter=30, max_maj=30):
        ns = interpolantes()
        t0 = time.time()
        try:
            v, cert, reg = ns["model_check"](a.sfots, ns["itp_spacer"], "alternada", max_iter, max_maj)
        except RuntimeError as e:
            v, cert, reg = f"erro: {e}", None, []
        return v, cert, reg, time.time() - t0


    def verifica_certificado(sf, S, n, m):
        """As hipóteses do resultado do notebook (S invariante, R_n -> S, U_m ∧ S insat) + traços curtos."""
        X = lambda i: sf.clone("CX", i)
        Y = lambda j: sf.clone("CY", j)
        R = z3.And([sf.I(X(0))] + [sf.T(X(i), X(i + 1)) for i in range(n)])
        U = z3.And([sf.E(Y(0))] + [sf.T(Y(j + 1), Y(j)) for j in range(m)])
        p, q = sf.clone("CP", 0), sf.clone("CP", 1)
        curtos = all(unsat(z3.And([sf.I(X(0))] + [sf.T(X(i), X(i + 1)) for i in range(k)]), sf.E(X(k)))
                     for k in range(n + m))
        return {
            "S invariante de T": unsat(sf.em(S, p), sf.T(p, q), z3.Not(sf.em(S, q))),
            f"R_{n} → S": unsat(R, z3.Not(sf.em(S, X(n)))),
            f"U_{m} ∧ S insat": unsat(U, sf.em(S, Y(m))),
            f"sem traços I→E com < {n + m} transições": curtos,
        }


    def mostra_invariante(f, max_linhas=12):
        f = z3.simplify(f)
        partes = f.children() if z3.is_and(f) else [f]
        for p in partes[:max_linhas]:
            print("      ", p)
        if len(partes) > max_linhas:
            print(f"       … (+{len(partes) - max_linhas} conjuntos)")

    return corre_interpolantes, mostra_invariante, verifica_certificado


@app.cell
def _(
    Anel,
    cabecalho,
    corre_interpolantes,
    corre_pdr,
    mostra_invariante,
    ok,
    tamanho,
    verifica_certificado,
    verifica_invariante,
):
    def item3(N=3):
        cabecalho(f"ITEM 3 — PDR e interpolantes/invariantes (N = {N})")
        # --- PDR sobre a versão inteira
        ai = Anel(N, inteiro=True)
        p, res, tst, t = corre_pdr(ai)
        print(f"  PDR (pdr_lia.py): {res}   N = {p.N} frames, {p.passos} obrigações, {t:.2f} s")
        if res == "sat":
            inv = tst["loop"]
            nos, conj = tamanho(inv)
            print(f"    invariante extraído ({conj} conjuntos, {nos} nós):")
            mostra_invariante(inv)
            print("    verificação independente:", ok(verifica_invariante(ai.sfots, inv)))
        # --- interpolantes sobre a versão booleana
        ab = Anel(N)
        v, cert, reg, t = corre_interpolantes(ab)
        n3 = sum(1 for r in reg if r[2] == "3")
        print(f"  Interpolantes via CHC: {v}   {n3} iterações do ciclo, {len(reg)} passos no registo, {t:.2f} s")
        if v == "safe":
            S, n, m = cert
            nos, conj = tamanho(S)
            print(f"    certificado (n, m) = ({n}, {m}); S com {conj} conjuntos, {nos} nós:")
            mostra_invariante(S)
            print("    verificação independente:", ok(verifica_certificado(ab.sfots, S, n, m)))
            d = verifica_invariante(ab.sfots, S)
            print("    S é, por si só, invariante indutivo da propriedade?", ok(d))
            if not all(d.values()):
                print("    (não: S só cobre os estados acessíveis em >= n passos; o invariante indutivo completo\n"
                      "     é S ∨ (estados acessíveis em < n passos), e as quatro condições acima provam a segurança.)")

    return (item3,)


@app.cell
def _(N_ui, captura, item3, mo):
    _saida = captura(item3, N_ui.value)
    mo.md(f"```text\n{_saida}\n```")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Leitura do resultado.** O invariante do PDR é extraído do predicado do
    local `loop` e verificado com `verifica_invariante`. No caso dos
    interpolantes, $S$ pode não ser indutivo por si só, porque só descreve
    estados alcançáveis em $n$ ou mais passos. O invariante indutivo completo
    é $S \vee R_{<n}$ (estados alcançáveis em menos de $n$ passos), e as quatro
    condições de `verifica_certificado` provam a segurança.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Item 4 — Perda do testemunho

    Na variante com **regeneração**, um processo à espera e sem testemunho pode
    criar um (regra `regenerar`, ativada com `Anel(..., perda=True)`). Agora
    pode haver dois testemunhos em simultâneo e, com isso, dois processos na
    secção crítica, pelo que o sistema deixa de ser seguro.

    `item4` faz o seguinte:

    1. O **PDR** sobre a versão inteira deve responder `unsat`, com o caminho
       de locais do contra-exemplo.
    2. Os **interpolantes** sobre a versão booleana devem responder `unsafe`,
       com $(n, m)$ tais que $Q_{n,m}$ é satisfazível: existe um traço de $I$
       a $E$ com $n + m$ transições.
    3. O **BMC** produz um traço de erro concreto, apresentado passo a passo
       com a regra e o processo que se moveu.
    4. Como confirmação, o BMC no sistema **original** (sem `regenerar`) não
       encontra erro até ao mesmo limite.
    """)
    return


@app.cell
def _(
    Anel,
    bmc,
    cabecalho,
    corre_interpolantes,
    corre_pdr,
):
    def item4(N=3):
        cabecalho(f"ITEM 4 — variante com regeneração do testemunho (N = {N})")
        ai, ab = Anel(N, inteiro=True, perda=True), Anel(N, perda=True)
        p, res, tst, t = corre_pdr(ai)
        print(f"  PDR: {res}   N = {p.N}, {p.passos} obrigações, {t:.2f} s")
        if res == "unsat":
            print("    caminho de contra-exemplo (locais do CFA):", " → ".join(tst))
        v, cert, reg, t = corre_interpolantes(ab)
        print(f"  Interpolantes: {v}   (n, m) = {cert}, {t:.2f} s")
        if v == "unsafe":
            n, m = cert
            print(f"    Q_{{{n},{m}}} satisfazível: traço de I a E com {n + m} transições")
        tr = bmc(ab, 3 * N + 6)
        if tr:
            print(f"  Traço de erro obtido por BMC ({len(tr) - 1} transições):")
            print(ab.mostra_traco(tr))
            s = tr[-1]
            print("    estado final: processos na secção crítica =", [i for i in range(N) if s[f'c{i}']],
                  " testemunhos =", [i for i in range(N) if s[f't{i}']])
        print("  Confirmação do BMC no sistema original (sem regenerar): ",
              "erro" if bmc(Anel(N), 3 * N + 6) else "sem erro até esse limite")

    return (item4,)


@app.cell
def _(N_ui, captura, item4, mo):
    _saida = captura(item4, N_ui.value)
    mo.md(f"```text\n{_saida}\n```")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Item 5 — Comparação para $N$ crescente

    Compara-se, para $N = 2, 3, \ldots$, o PDR, o algoritmo de interpolantes e
    invariantes e o **Spacer** do Z3, medindo tempo, número de iterações e
    dimensão do invariante.

    **Spacer.** `corre_spacer` escreve o mesmo SFOTS como CHCs lineares com um
    predicado $P(X)$:

    $$I \to P, \qquad P \wedge T \to P', \qquad P \wedge E \to \bot$$

    e deixa o `SolverFor("HORN")` resolver. Corre-se sobre as duas
    codificações, inteira e booleana.

    **Medidas da tabela.**

    | Coluna | PDR | Interpolantes | Spacer |
    |---|---|---|---|
    | `iter` | número de frames | iterações do ciclo | profundidade máxima |
    | `extra` | obrigações de prova | majorações | – |
    | `dim` | conjuntos de topo / nós do DAG do invariante | idem | idem |

    O invariante de referência (manual) tem $N(N-1)/2$ pares de testemunhos
    mais $N$ implicações $c_i \to t_i$. Para o Spacer, o tamanho só é contado
    se o modelo não tiver quantificadores.

    Este item pode demorar vários minutos para $N \ge 5$, por isso só corre
    ao carregar no botão e as linhas da tabela aparecem à medida que ficam
    prontas. Para interromper, use o botão de parar da célula.
    """)
    return


@app.cell
def _(
    Anel,
    cabecalho,
    corre_interpolantes,
    corre_pdr,
    tamanho,
    time,
    z3,
):
    def corre_spacer(a, timeout_ms=60_000):
        """O mesmo SFOTS como CHCs lineares com um predicado P(X): I -> P, P ∧ T -> P', P ∧ E -> ⊥."""
        sf = a.sfots
        X = list(sf.base.values())
        Xp = [z3.Const(n + "'", v.sort()) for n, v in sf.base.items()]
        P = z3.Function("P", *[v.sort() for v in X], z3.BoolSort())
        base, pr = sf.base, dict(zip(sf.base, Xp))
        s = z3.SolverFor("HORN")
        s.set("timeout", timeout_ms)
        s.add(z3.ForAll(X, z3.Implies(sf.I(base), P(*X))),
              z3.ForAll(X + Xp, z3.Implies(z3.And(P(*X), sf.T(base, pr)), P(*Xp))),
              z3.ForAll(X, z3.Implies(z3.And(P(*X), sf.E(base)), False)))
        t0 = time.time()
        r = s.check()
        t = time.time() - t0
        inv = None
        if r == z3.sat:
            inv = z3.simplify(s.model().eval(P(*X)))
            if "Exists" in str(inv) or "ForAll" in str(inv):
                inv = None   # modelo com quantificadores: não contamos o tamanho
        st = s.statistics()
        chaves = {k: st.get_key_value(k) for k in st.keys()}
        prof = next((v for k, v in chaves.items() if "max depth" in k.lower()), None)
        return str(r), inv, t, prof


    def item5(Ns=(2, 3, 4, 5)):
        cabecalho("ITEM 5 — comparação para N crescente")
        print("  tempo em segundos; iter = frames (PDR) | iterações do ciclo (interpolantes) | profundidade máx. (Spacer)")
        print("  dim = conjuntos de topo / nós do DAG do invariante\n")
        cab = f"  {'N':>2} | {'método':<22} | {'resultado':<9} | {'tempo':>7} | {'iter':>5} | {'extra':<14} | dim"
        print(cab)
        print("  " + "-" * (len(cab) - 2))

        def linha(N, nome, res, t, it, extra, inv):
            dim = "-"
            if inv is not None:
                nos, conj = tamanho(inv)
                dim = f"{conj} / {nos}"
            print(f"  {N:>2} | {nome:<22} | {res:<9} | {t:>7.2f} | {str(it):>5} | {extra:<14} | {dim}", flush=True)

        for N in Ns:
            ai, ab = Anel(N, inteiro=True), Anel(N)
            p, res, tst, t = corre_pdr(ai)
            linha(N, "PDR (pdr_lia.py)", res, t, p.N, f"{p.passos} obrig.", tst["loop"] if res == "sat" else None)
            v, cert, reg, t = corre_interpolantes(ab)
            n3 = sum(1 for r in reg if r[2] == "3")
            nmaj = sum(1 for r in reg if r[2].startswith("5("))
            linha(N, "interpolantes+invar.", v, t, n3, f"{nmaj} maj.", cert[0] if v == "safe" else None)
            for nome, a in (("Spacer (inteiros)", ai), ("Spacer (booleanos)", ab)):
                r, inv, t, prof = corre_spacer(a)
                linha(N, nome, r, t, prof if prof is not None else "?", "", inv)
        print("\n  Invariante de referência (manual): "
              f"{tamanho(Anel(max(Ns)).inv_manual(Anel(max(Ns)).sfots.base))[1]} conjuntos para N = {max(Ns)} "
              "(N(N-1)/2 pares de testemunhos + N implicações c_i → t_i).")

    return (item5,)


@app.cell
def _(mo):
    max_N_ui = mo.ui.slider(2, 6, value=4, label="N máximo (item 5)", show_value=True)
    corre5 = mo.ui.run_button(label="Correr a comparação")
    mo.hstack([max_N_ui, corre5], justify="start", gap=2)
    return corre5, max_N_ui


@app.cell
def _(captura_ao_vivo, corre5, item5, max_N_ui, mo):
    mo.stop(not corre5.value, mo.md("*Carregue no botão para correr o item 5.*"))
    captura_ao_vivo(item5, tuple(range(2, max_N_ui.value + 1)))
    return


if __name__ == "__main__":
    app.run()
