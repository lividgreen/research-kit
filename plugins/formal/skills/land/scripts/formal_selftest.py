# The selftest of formal.py, run by `formal.py --selftest` in that script's own names, which is why it imports nothing.

FIXTURE_A = """import Lib.B

namespace Lib.A

variable (n : ℕ)

/-- The doc, which the packet strips. -/
def KB (x : ℕ) : ℕ := x + 1  -- a comment

theorem kb_le (x : ℕ) (h : Cond x) : KB x ≤ 2 := by
  omega

theorem byarms : ∀ m : ℕ, m = m
  | 0 => rfl
  | m + 1 => rfl

end Lib.A
"""


FIXTURE_B = """namespace Lib.B

def Cond (x : ℕ) : Prop := x = 0

def s (x : ℕ) : ℕ := x

end Lib.B
"""


FIXTURE_C = """namespace Lib.C

def KB (y : ℕ) : ℕ := y

end Lib.C
"""


FIXTURE_MANIFEST = """# a test manifest
# own roots: Lib
# uses rows: 2
module Lib 0
module Lib.A 3
module Lib.B 2
module Lib.C 1
Lib.A Lib.A.KB
Lib.A Lib.A.kb_le
Lib.A Lib.A.byarms
Lib.B Lib.B.Cond
Lib.B Lib.B.s
Lib.C Lib.C.KB
hypothesis Lib.A Lib.A.kb_le Lib.B.Cond
instance Lib.A Lib.A.kb_le DecidableEq
uses Lib.A Lib.A.kb_le Lib.A.KB
uses Lib.A Lib.A.kb_le Lib.B.Cond
"""


# names Lean writes with `?`, `!`, «…» or a letter past ASCII, beside the plain ones an older reading cut them to
ODD_ROWS = "".join(f"Lib.Odd Lib.A.{n}\n" for n in ("lookup?", "get!", "«x.y»", "«x.y».aux_thm", "«a b»", "primrec₂_kc", "φ_map", "lookup", "plain_one"))


def _raises(f):
    try:
        f()
    except ManifestError:
        return True
    return False


def handback_scenarios(root, expect):
    """The handback over a committed base in a git repository: each landing that must not read clean."""
    import contextlib
    import io

    def sh(*args):  # the developer's own git settings (signing, hooks) kept out of the fixture
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                               "-c", "core.hooksPath=/dev/null", *args], cwd=root, capture_output=True, text=True)

    if not shutil.which("git") or sh("init", "-q").returncode != 0:
        return True  # no git: the scenarios need one
    do_init_quiet = contextlib.redirect_stdout(io.StringIO())
    with do_init_quiet:
        do_init(root, "ws")
    (root / "ws" / "Lib").mkdir(parents=True)
    (root / "ws" / "Lib" / "A.lean").write_text("namespace Lib.A\ntheorem foo : True := trivial\nend Lib.A\n", encoding="utf-8")
    (root / "scripts").mkdir()
    manifest = root / "scripts" / "decls.txt"
    base_manifest = "module Lib.A 2\nLib.A Lib.A.foo\nLib.A Lib.A.S\nfield Lib.A Lib.A.S.fld\nmodule Lib.Z 1\nLib.Z Lib.Z.foo\n"
    manifest.write_text(base_manifest, encoding="utf-8")
    (root / "papers").mkdir()
    (root / "papers" / "a.md").write_text("| Thm 1 | `foo` in `Lib/A.lean` |\n| Row 2 | `S.fld` |\n", encoding="utf-8")
    sh("add", "-A")
    sh("commit", "-qm", "base", "--no-verify")
    cfg = Config(root)  # [packages] left unbound, as `init` writes it

    def run(handoff=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = do_handback(cfg, "HEAD", handoff)
        return code, out.getvalue()

    def regenerate(text):
        manifest.write_text(text, encoding="utf-8")
        t = max(p.stat().st_mtime for p in (root / "ws").rglob("*.lean")) + 1
        os.utime(manifest, (t, t))

    ok = True

    def case(name, cond, detail=""):
        nonlocal ok
        expect("handback: " + name, cond, detail)
        ok = ok and cond

    regenerate(base_manifest)
    code, out = run()
    case("an unchanged landing is clean", code == 0, out[-300:])
    cfg.scan = ["papers/*.tex"]
    (root / "papers" / "b.tex").write_text("\\begin{lemma}\n\\lean{foo}\\leanok\n\\end{lemma}\n", encoding="utf-8")
    regenerate(base_manifest.replace("Lib.A Lib.A.foo\n", "").replace("Lib.Z Lib.Z.foo\n", ""))
    code, out = run()
    case("a bare name of a LaTeX document's \\lean that was removed fails, whatever its shape", code == 1 and "papers/b.tex:2" in out and "(REMOVED)" in out, out[-600:])
    (root / "papers" / "b.tex").unlink()
    cfg.scan = ["papers/*.md"]
    (root / "ws" / "Lib" / "A.lean").write_text("namespace Lib.A\ntheorem foo_weak (h : False) : True := trivial\nend Lib.A\n", encoding="utf-8")
    t = manifest.stat().st_mtime + 10
    os.utime(root / "ws" / "Lib" / "A.lean", (t, t))
    code, out = run()
    case("a manifest older than an edited source is refused, not read", code == 2 and "not regenerated" in out, out[-300:])
    regenerate(base_manifest)
    code, out = run()
    case("a source change maps to its module with no package bound", code == 0 and "TOUCHED MODULES (1): Lib.A" in out and "papers/a.md [row]" in out, out[-600:])
    regenerate(base_manifest.replace("Lib.A Lib.A.foo", "private Lib.A Lib.A.foo"))
    code, out = run()
    case("a cited name gone private fails though an unrelated public one shares its last component", code == 1 and "`foo`" in out, out[-300:])
    cfg.upstream.add("foo")
    code, out = run()
    case("a cited name gone private still fails when it is in [documents] upstream", code == 1 and "`foo`" in out and "MOVED UPSTREAM" not in out, out[-300:])
    cfg.upstream.discard("foo")
    regenerate(base_manifest.replace("field Lib.A Lib.A.S.fld\n", ""))
    code, out = run()
    case("a cited field removed fails",code == 1 and "S.fld (REMOVED)" in out, out[-300:])
    cfg.upstream.add("S.fld")
    code, out = run()
    case("a cited name removed and in [documents] upstream passes and is listed",
         code == 0 and "MOVED UPSTREAM (1)" in out and "papers/a.md:2: `S.fld`" in out and "FAIL" not in out, out[-500:])
    cfg.upstream.discard("S.fld")
    code, out = run()
    case("the same name off the allowlist fails again", code == 1 and "S.fld (REMOVED)" in out and "MOVED UPSTREAM" not in out, out[-300:])
    draft = root / "h.md"
    draft.write_text("Commissioned: `Lib.A.bar`.\n", encoding="utf-8")
    regenerate(base_manifest + "private Lib.A Lib.A.bar\n")
    code, out = run(str(draft))
    case("a commissioned name that landed private is not landed", "landed (0)" in out and "PRIVATE (1)" in out, out[-500:])
    (root / "ws" / "Lib" / "A.lean").write_text("namespace Lib.A\ntheorem foo : True := trivial\n#guard_msgs in\n#print axioms foo\n"
                                                "#guard_msgs in\n#print axioms foo\nend Lib.A\n", encoding="utf-8")
    (root / "ws" / "Lib" / "G.lean").write_text("#guard_msgs in\n#print axioms Lib.A.foo\n", encoding="utf-8")
    regenerate(base_manifest)
    code, out = run()
    case("the guard delta carries the live total after the change, an untracked file included",
         "GUARDS: +3 -0 since HEAD; live total 3." in out, out[-600:])
    sh("add", "-A")
    sh("commit", "-qm", "guards", "--no-verify")
    (root / "ws" / "Lib" / "G.lean").unlink()
    regenerate(base_manifest)
    code, out = run()
    case("a guard removed lowers the live total", "GUARDS: +0 -1 since HEAD; live total 2." in out, out[-600:])
    with_ax = "# axiom rows: 1\n" + base_manifest + "Lib.A Lib.A.ax\naxiom Lib.A Lib.A.ax\n"
    regenerate(with_ax)
    code, out = run()
    case("against a base manifest with no `axiom` section line, the new axiom is marked and the gap is said",
         code == 0 and "  Lib.A.ax  [Lib.A]  <- AXIOM" in out and "AXIOMS in the base not read" in out, out[-700:])
    case("a new axiom is marked among the new declarations and printed in a block of its own, the exit code unchanged",
         code == 0 and "NEW AXIOMS (1)" in out and "  Lib.A.ax  [Lib.A]  <- AXIOM" in out and out.count("<- AXIOM") == 1
         and "AXIOMS not read" not in out, out[-700:])
    regenerate(base_manifest + "Lib.A Lib.A.ax\n")
    code, out = run()
    case("a manifest with no `axiom` section line is said to carry none, with the step that regenerates it",
         code == 0 and "NEW AXIOMS" not in out and "AXIOMS not read: decls.txt has no `axiom` section line" in out
         and "DeclManifest.lean" in out and "regenerate" in out, out[-700:])
    regenerate(with_ax)
    sh("add", "-A")
    sh("commit", "-qm", "axiom", "--no-verify")
    code, out = run()
    case("an axiom the base manifest lists is not new", code == 0 and "NEW AXIOMS" not in out and "AXIOMS not read" not in out, out[-400:])
    regenerate(with_ax.replace("# axiom rows: 1", "# axiom rows: 2") + "private Lib.A Lib.A.ax2\naxiom Lib.A Lib.A.ax2\n")
    code, out = run()
    case("only the axiom the base does not list is new, a private one too",
         code == 0 and "NEW AXIOMS (1)" in out and "  Lib.A.ax2  [Lib.A]  <- AXIOM" in out and out.count("<- AXIOM") == 1, out[-700:])
    regenerate(with_ax + "axiom Lib.A Lib.A.foo\n")
    code, out = run()
    case("a declaration of the base turned into an axiom is a new axiom, against a base that has the section",
         code == 0 and "NEW AXIOMS (1)" in out and "  Lib.A.foo  [Lib.A]" in out and "AXIOMS in the base not read" not in out, out[-700:])
    # a word in backticks that only ends a name: a citation where `formal cite` reads it, or the line names its module's file
    short = base_manifest + "Lib.A Lib.A.foo_bar\n"
    with_field = short + "field Lib.A Lib.A.S.f\n"
    (root / "papers" / "a.md").write_text("The variable `f`.\nAgain `f`, beside `Lib/Z.lean`.\nThe bound `foo_bar`.\n", encoding="utf-8")
    regenerate(short)
    sh("add", "-A")
    sh("commit", "-qm", "short", "--no-verify")
    regenerate(short + "private Lib.A Lib.A.Dict.f\n")
    code, out = run()
    case("a new private name's last word is no citation: no failure, no block, no site",
         code == 0 and "NOT READ AS CITATIONS" not in out and "f@" not in out, out[-700:])
    regenerate(with_field)
    sh("add", "-A")
    sh("commit", "-qm", "field", "--no-verify")
    regenerate(with_field + "private Lib.A Lib.A.Dict.f\n")
    code, out = run()
    case("a new private name beside a public field of the same last word loses nothing: no failure, and the word is no site",
         code == 0 and "NOT READ AS CITATIONS" not in out and "FAIL" not in out and "f@" not in out
         and "  `f` at 2 place(s), the first papers/a.md:1\n" in out, out[-700:])
    regenerate(with_field.replace("Lib.A.S.f\n", "Lib.A.S.g\n"))
    code, out = run()
    case("a public field renamed is listed with its count and is no failure",
         code == 0 and "NOT READ AS CITATIONS (1)" in out and "  `f` at 2 place(s), the first papers/a.md:1 — Lib.A.S.f\n" in out and "FAIL" not in out,
         out[-700:])
    (root / "papers" / "a.md").write_text("The field `f` of `Lib/A.lean`.\n", encoding="utf-8")
    code, out = run()
    case("the same word on a line that names its module's file fails",
         code == 1 and "papers/a.md:1: `f (REMOVED)`" in out and "NOT READ AS CITATIONS" not in out, out[-500:])
    (root / "papers" / "a.md").write_text("The bound `foo_bar`.\n", encoding="utf-8")
    regenerate(with_field.replace("Lib.A Lib.A.foo_bar", "private Lib.A Lib.A.foo_bar"))
    code, out = run()
    case("a name `formal cite` reads, gone private, fails with no file named on its line",
         code == 1 and "papers/a.md:1: `foo_bar`" in out and "NOT READ AS CITATIONS" not in out, out[-500:])
    regenerate(with_field + "Lib.A Lib.A.Gone.thm\n")
    sh("add", "-A")
    sh("commit", "-qm", "gone", "--no-verify")
    (root / "papers" / "a.md").write_text("The bound `Gone.thm`.\n", encoding="utf-8")
    regenerate(with_field)
    code, out = run()
    case("a name scoped by a namespace the landing emptied is still read, over the base's names, and fails",
         code == 1 and "papers/a.md:1: `Gone.thm (REMOVED)`" in out and "NOT READ AS CITATIONS" not in out, out[-500:])
    cited = ("Lib.A.lookup?", "A.get!", "Lib.A.«x.y»", "Lib.A.«a b»", "primrec₂_kc", "φ_map")
    odd = base_manifest + ODD_ROWS.replace("Lib.Odd ", "Lib.A ")
    (root / "papers" / "a.md").write_text("".join(f"Cited `{t}`.\n" for t in cited) + "Notation `η_chance` and `n_t!`.\n", encoding="utf-8")
    regenerate(odd)
    sh("add", "-A")
    sh("commit", "-qm", "odd", "--no-verify")
    code, out = run()
    case("cited names with `?`, `!`, «…» and letters past ASCII, still declared, are no failure", code == 0 and "FAIL" not in out, out[-700:])
    regenerate(base_manifest + "Lib.A Lib.A.lookup\nLib.A Lib.A.plain_one\n")
    code, out = run()
    for n, t in enumerate(cited, 1):
        case(f"`{t}` removed fails", code == 1 and f"papers/a.md:{n}: `{t} (REMOVED)`" in out, out[-700:])
    case("a document's notation of the same shape, which ends no name, is not failed", "η_chance" not in out and "n_t!" not in out, out[-700:])
    (root / "papers" / "a.md").write_text("No citation.\n", encoding="utf-8")
    regenerate(base_manifest + "Lib.A Lib.A.lookup\nLib.A Lib.A.plain_one\n")
    sh("add", "-A")
    sh("commit", "-qm", "plain", "--no-verify")
    regenerate(base_manifest + "Lib.A Lib.A.lookup\nLib.A Lib.A.plain_one\nLib.A Lib.A.lookup?_eq\nLib.A Lib.A.«a b»\n")
    draft.write_text("Prove theorem lookup?_eq and def «odd one» and theorem Lib.A.plain_one.\nA lemma « whose quotes\nclose a line lower » is prose.\n", encoding="utf-8")
    code, out = run(str(draft))
    case("a draft with no Commissioned line: a name with `?`, one in «…» and one before a full stop are each sorted under its own name",
         "  landed (1): lookup?_eq\n" in out and "  at HEAD already (1): Lib.A.plain_one\n" in out
         and "whatever the report says: «odd one»\n" in out, out[-700:])
    draft.write_text("Commissioned: `Lib.A.«a b»` and `Lib.A.«no such»`.\n", encoding="utf-8")
    code, out = run(str(draft))
    case("a Commissioned line keeps a «…» name with a space whole",
         "(2 name(s)" in out and "  landed (1): Lib.A.«a b»\n" in out and "whatever the report says: Lib.A.«no such»\n" in out, out[-700:])
    # a variable's letter that ends a touched name is no document site; a word `formal cite` reads is one
    probe_manifest = base_manifest + "Lib.A Lib.A.d\nLib.A Lib.A.count_add\n"
    (root / "papers" / "a.md").write_text("The delay `d`.\n" + "Again `d`.\n" * 20, encoding="utf-8")
    regenerate(probe_manifest)
    sh("add", "-A")
    sh("commit", "-qm", "word", "--no-verify")
    (root / "ws" / "Lib" / "A.lean").write_text("namespace Lib.A\ndef d : Nat := 2\nend Lib.A\n", encoding="utf-8")
    regenerate(probe_manifest)
    code, out = run()
    case("a word `formal cite` does not read is no document site: one line in a block after the sites, with its count and first place",
         code == 0 and "DOCUMENT SITES citing a touched module (0)" in out
         and "\nWORDS THAT END A TOUCHED NAME (1) — in backticks, read as no citation by formal cite; worth a look where the document "
             "means the declaration:\n  `d` at 21 place(s), the first papers/a.md:1\n" in out
         and out.index("WORDS THAT END") > out.index("DOCUMENT SITES"), out[-900:])
    (root / "papers" / "a.md").write_text("The delay `d`, declared as `Lib.A.d`.\n", encoding="utf-8")
    code, out = run()
    case("a form of the same declaration that `formal cite` reads is a site, the bare word beside it is not",
         code == 0 and "papers/a.md [prose] 1: Lib.A.d@1\n" in out and "  `d` at 1 place(s), the first papers/a.md:1\n" in out, out[-900:])
    cfg.scan = ["papers/*.tex"]
    (root / "papers" / "b.tex").write_text("\\begin{lemma}\n\\lean{d}\\leanok\n\\end{lemma}\n", encoding="utf-8")
    code, out = run()
    case("a word that a `\\lean{}` names is a site, and with no other word no block is printed",
         code == 0 and "papers/b.tex [prose] 1: d@2\n" in out and "WORDS THAT END" not in out, out[-900:])
    (root / "papers" / "b.tex").unlink()
    cfg.scan = ["papers/*.md"]
    (root / "papers" / "a.md").write_text("The delay `d`.\n", encoding="utf-8")
    regenerate(probe_manifest.replace("Lib.A Lib.A.d\n", "private Lib.A Lib.A.d\n"))
    code, out = run()
    case("the word of a name gone private stays in its own block, not in the new one",
         code == 0 and "NOT READ AS CITATIONS (1)" in out and "WORDS THAT END" not in out, out[-900:])
    (root / "papers" / "a.md").write_text("The delay `d` of `Lib/A.lean`.\n", encoding="utf-8")
    code, out = run()
    case("a name gone private, cited with its module's file on the line, fails and is listed in no block of words",
         code == 1 and "papers/a.md:1: `d`" in out and "WORDS THAT END" not in out and "NOT READ AS CITATIONS" not in out, out[-900:])
    # a short word on a line that names its module's file is a site as it was, its boundary paragraph with it; elsewhere it is none
    regenerate(probe_manifest)
    (root / "papers" / "a.md").write_text("**Lemma 1.** `d` of `Lib/A.lean`.\n**Boundary.** Here alone.\n| `d` | `Lib/Z.lean` |\n", encoding="utf-8")
    code, out = run()
    case("a word on a line that names its module's file is a site with its boundary paragraph and is not in the block for that place; "
         "one on a line that names another file is in the block",
         code == 0 and "DOCUMENT SITES citing a touched module (2)" in out and "papers/a.md [prose] 1: d@1\n" in out
         and "papers/a.md [BOUNDARY] 1: boundary of Lemma 1.@2\n" in out and "  `d` at 1 place(s), the first papers/a.md:3\n" in out, out[-900:])
    (root / "papers" / "a.md").write_text("| `d` | `Lib/A.lean` |\n", encoding="utf-8")
    code, out = run()
    case("a table row that names the module's file is a row site, and no block of words is printed",
         code == 0 and "papers/a.md [row] 1: d@1\n" in out and "WORDS THAT END" not in out, out[-900:])
    # a name moved upstream is a site as it was, whatever its shape
    cfg.upstream.add("d")
    (root / "papers" / "a.md").write_text("The delay `d`.\n", encoding="utf-8")
    regenerate(probe_manifest.replace("Lib.A Lib.A.d\n", ""))
    code, out = run()
    case("a short word that moved upstream stays a site and is not in the block of words",
         code == 0 and "MOVED UPSTREAM (1)" in out and "papers/a.md [prose] 1: d@1\n" in out and "WORDS THAT END" not in out, out[-900:])
    cfg.upstream.discard("d")
    # a new `P_x`: the public ones are listed under the generic, the private ones counted
    (root / "papers" / "a.md").write_text("No citation.\n", encoding="utf-8")
    regenerate(probe_manifest + "Lib.A Lib.A.count_add_two\nprivate Lib.A Lib.A.count_add_zero\n")
    code, out = run()
    case("a new private `P_x` is counted in one line and not listed under the generic, a public one is listed",
         "INSTANTIATIONS of an existing generic (1)" in out and "  Lib.A.count_add\n    <- Lib.A.count_add_two\n"
         "  and 1 private name(s) of that shape, more likely helpers: Lib.A.count_add_zero\n" in out
         and "<- Lib.A.count_add_zero" not in out, out[-1200:])
    regenerate(probe_manifest + "".join(f"private Lib.A Lib.A.count_add_{k}\n" for k in "abcd"))
    code, out = run()
    case("only private ones: no generic is listed and the line counts them, three named",
         "INSTANTIATIONS of an existing generic (0 public)" in out and "<- " not in out
         and "  and 4 private name(s) of that shape, more likely helpers: Lib.A.count_add_a, Lib.A.count_add_b, Lib.A.count_add_c, …\n" in out,
         out[-1200:])
    regenerate(probe_manifest + "".join(f"private Lib.A Lib.A.count_add_{k}\n" for k in "abc"))
    code, out = run()
    case("three private ones are all named, with nothing after them",
         "helpers: Lib.A.count_add_a, Lib.A.count_add_b, Lib.A.count_add_c\n" in out, out[-1200:])
    # several words: one line each, in the order of the words and not of their places
    (root / "papers" / "a.md").write_text("`e`, then `d`, `Z`.\n", encoding="utf-8")
    regenerate(probe_manifest + "Lib.A Lib.A.e\nLib.A Lib.A.Z\n")
    code, out = run()
    case("several words are listed one line each, sorted",
         "WORDS THAT END A TOUCHED NAME (3)" in out and "  `Z` at 1 place(s), the first papers/a.md:1\n  `d` at 1 place(s), the first "
         "papers/a.md:1\n  `e` at 1 place(s), the first papers/a.md:1\n" in out, out[-900:])
    return ok


def quiet(f, *args):
    """(exit code, printed text) of a command's function."""
    import contextlib
    import io
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = f(*args)
    return code, out.getvalue()


def cite_scenarios(root, expect):
    """`formal cite`, `formal anchors` and the baseline ratchet over the selftest's fixture (Lib.A, Lib.B, Lib.C)."""
    toml = root / "formal.toml"
    saved = toml.read_text(encoding="utf-8")
    (root / "papers").mkdir(exist_ok=True)
    doc = root / "papers" / "a.md"
    written = []

    def put(text):  # each document the citation cases write, its tokens held against `cite_reader` below
        written.append(text)
        doc.write_text(text, encoding="utf-8")

    clean = ("# A\n\n## 2. Results\n\n**Theorem 2.1** The bound, `kb_le` in `Lib/A.lean`, under `Lib.B.Cond`; the module `Lib.C`.\n\n"
             "## 3. More\n\n## Appendix A\n\nUpstream `Nat.succ_le` and `List.length_cons`, the binder `hCond`.\n")
    put(clean)
    code, out = quiet(do_cite, Config(root))
    expect("cite: a document whose citations resolve is clean", code == 0, out[-400:])
    for plant, why in (("`Lib.A.nope_x`", "a qualified name under the namespace that names no declaration"),
                       ("`no_such_decl`", "a declaration-shaped name resolving nowhere"),
                       ("`KB.no_field_here`", "a name scoped under a declaration with no such suffix"),
                       ("`Lib/Q.lean`", "a cited file that is not a module"),
                       ("`helper_lemma`", "a name that is private only")):
        put(clean + f"\nPlanted: {plant}.\n")
        (root / "scripts" / "decls.txt").write_text(FIXTURE_MANIFEST + "private Lib.B Lib.B.helper_lemma\n", encoding="utf-8")
        code, out = quiet(do_cite, Config(root))
        expect(f"cite: {why} drifts", code == 1 and "a.md:13" in out, out[-300:])
    put(clean + "\nPlanted: `no_such_decl`.\n")
    code, out = quiet(do_cite, Config(root), True)
    try:
        doc_json = json.loads(out)
    except ValueError:
        doc_json = {}
    expect("cite --json is one document listing a resolved token with its declaration and a planted drift, the text mode's exit code",
           code == 1 and doc_json.get("ok") is False
           and any(r["token"] == "kb_le" and r["doc"] == "papers/a.md" and r["declarations"] == ["Lib.A.kb_le"] for r in doc_json.get("resolved", []))
           and [d["where"] for d in doc_json.get("drift", [])] == ["papers/a.md:13"], out[-500:])
    # a token scoped by a namespace below the library root, the module-qualified form, a module path from below the root
    manifest = root / "scripts" / "decls.txt"
    saved_manifest = manifest.read_text(encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST + "module Lib.Code 1\nmodule Lib.Deep.Inner 0\nLib.B Lib.Host.lemma\nLib.Code Lib.Host.thing\n"
                        "private Lib.Code Lib.Host.hidden\n", encoding="utf-8")

    def cite_doc(text):
        put(clean + text)
        code, out = quiet(do_cite, Config(root), True)
        try:
            return code, json.loads(out)
        except ValueError:
            return code, {}

    def reads(res, tok):
        return next(((r["kind"], r["declarations"]) for r in res.get("resolved", []) if r["token"] == tok), None)

    code, res = cite_doc("\nScoped: `Host.lemma`, `Host.thing`, `Code.thing` and `Deep.Inner`.\n")
    expect("cite: a name scoped by a namespace below the library root resolves to every name it is a suffix of",
           code == 0 and reads(res, "Host.lemma") == ("namespaced", ["Lib.Host.lemma"]) and reads(res, "Host.thing") == ("namespaced", ["Lib.Host.thing"]), str(res)[-500:])
    expect("cite: Module.name, a declaration of the module whatever namespace it sits in, resolves with its declarations",
           reads(res, "Code.thing") == ("module-qualified", ["Lib.Host.thing"]), str(res)[-500:])
    expect("cite: a module path written from below the root is a module-ref by suffix, scoped or not by a namespace",
           reads(res, "Deep.Inner") == ("module-ref", ["Lib.Deep.Inner"]), str(res)[-500:])
    for plant, why in (("`Host.NoSuchThingAtAll`", "a name scoped by a namespace below the root that names no declaration"),
                       ("`Code.nothing_here`", "a Module.name where the module has no such name"),
                       ("`Host.hidden`", "a scoped name that is private only")):
        code, res = cite_doc(f"\nPlanted: {plant}.\n")
        expect(f"cite: {why} drifts", code == 1 and [d["where"] for d in res.get("drift", [])] == ["papers/a.md:13"], str(res)[-300:])
    code, res = cite_doc("\nUpstream `Nat.noSuchNatLemma_xyz`, `Mathlib.Order.Basic.lt` and `Std.HashMap.insert`.\n")
    expect("cite: a dotted name whose first component is no namespace segment, module or declaration stays unread, an upstream name",
           code == 0 and reads(res, "Nat.noSuchNatLemma_xyz") is None and not res.get("drift"), str(res)[-300:])
    toml = root / "formal.toml"
    saved_toml = toml.read_text(encoding="utf-8")
    toml.write_text(saved_toml.replace("upstream = []", 'upstream = ["Host.fromMathlib"]'), encoding="utf-8")
    code, res = cite_doc("\nAllowlisted `Host.fromMathlib`.\n")
    expect("cite: the allowlists are read first for a scoped name", code == 0 and res.get("allowed") == {"upstream": ["Host.fromMathlib"]}, str(res)[-300:])
    toml.write_text(saved_toml.replace("ambiguous_namespaces = []", 'ambiguous_namespaces = ["Host"]'), encoding="utf-8")
    code, res = cite_doc("\nShared `Host.NoSuchThingAtAll`.\n")
    expect("cite: a namespace the library shares with upstream ([documents] ambiguous) is not read", code == 0 and not res.get("drift"), str(res)[-300:])
    expect("cite --json: that token is listed as unread, with its document, line, token and the namespace that caused it",
           res.get("unread") == [{"doc": "papers/a.md", "line": 13, "token": "Host.NoSuchThingAtAll", "namespace": "Host"}], str(res)[-300:])

    def unread_of(res):
        return [(u["token"], u["namespace"]) for u in res.get("unread", [])]

    code, res = cite_doc("\nShared `Host.lemma`, upstream `Nat.noSuchNatLemma_xyz` and `Mathlib.Order.Basic.lt`.\n")
    expect("cite --json: a token of an ambiguous namespace is unread though the library holds it; a first component that is simply unknown is not listed",
           code == 0 and unread_of(res) == [("Host.lemma", "Host")] and reads(res, "Host.lemma") is None, str(res)[-300:])
    toml.write_text(saved_toml.replace("ambiguous_namespaces = []", 'ambiguous_namespaces = ["Code"]'), encoding="utf-8")
    code, res = cite_doc("\nA module's last component `Code.nothing_here` and a module path `Deep.Inner`.\n")
    expect("cite --json: a module's last component in ambiguous_namespaces is unread, and a module path read by suffix still resolves",
           code == 0 and unread_of(res) == [("Code.nothing_here", "Code")] and reads(res, "Deep.Inner") == ("module-ref", ["Lib.Deep.Inner"]), str(res)[-300:])
    toml.write_text(saved_toml.replace("ambiguous_namespaces = []", 'ambiguous_namespaces = ["Lib"]'), encoding="utf-8")
    code, res = cite_doc("\nThe first namespace `Lib.Host.lemma`.\n")
    expect("cite --json: the library's first namespace in ambiguous_namespaces leaves its tokens unread", code == 0 and unread_of(res) == [("Lib.B.Cond", "Lib"), ("Lib.Host.lemma", "Lib")], str(res)[-300:])
    toml.write_text(saved_toml, encoding="utf-8")
    code, res = cite_doc("\nPlain `Host.lemma` and `Nat.noSuchNatLemma_xyz`.\n")
    expect("cite --json: with no ambiguous namespace the key is an empty list", code == 0 and res.get("unread") == [], str(res)[-300:])
    toml.write_text(saved_toml, encoding="utf-8")
    manifest.write_text(saved_manifest, encoding="utf-8")
    put(clean + "\nThe [docs](https://x/docs/Lib/Q.html), `s_work` and `s_tar`.\n")
    toml.write_text(saved.replace("notation = []", 'notation = ["s_work", "s_tar"]').replace("retired = []", 'retired = ["kb_le"]')
                    .replace('docs_url = ""', "docs_url = '/docs/([\\w/]+)\\.html'"), encoding="utf-8")
    code, out = quiet(do_cite, Config(root))
    expect("cite: a dead API-docs link and a retired name still in the manifests drift; bound notation is allowlisted",
           code == 1 and "Lib.Q, which is not a module" in out and "bound as retired" in out and "notation (2)" in out, out[-500:])
    put(clean + "\nThe planned `Lib.A.future_thm`, upstream `Lib.ext_lemma` and the file `ws/Lib/A.lean`.\n")
    toml.write_text(saved.replace("open_targets = []", 'open_targets = ["Lib.A.future_thm"]').replace("upstream = []", 'upstream = ["Lib.ext_lemma"]'), encoding="utf-8")
    code, out = quiet(do_cite, Config(root))
    expect("cite: an allowlisted qualified name and a .lean path from the project root resolve", code == 0, out[-400:])
    put(clean + "\nThe file `old/Lib/A.lean`.\n")
    code, out = quiet(do_cite, Config(root))
    expect("cite: a .lean path under a directory that is not the module's package is not that module", code == 1 and "old/Lib/A.lean" in out, out[-300:])
    toml.write_text(saved.replace('scan = ["papers/*.md"]', 'scan = ["nothing/*.md"]'), encoding="utf-8")
    code, out = quiet(do_cite, Config(root))
    expect("cite: no document in the scan fails as inventory rot", code == 1 and "rotted" in out, out[-200:])
    (root / "scripts" / "decls.txt").write_text(FIXTURE_MANIFEST, encoding="utf-8")
    # names as Lean writes them
    toml.write_text(saved, encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST + "module Lib.Odd 10\n" + ODD_ROWS + "Lib.Odd Lib.A.naïve\n", encoding="utf-8")
    odd_text = ("\nFull `Lib.A.lookup?` and `A.get!`, quoted `Lib.A.«x.y»`, `Lib.A.«a b»` and `«x.y».aux_thm`, by module `Odd.«x.y»`, "
                "bare `primrec₂_kc` and `φ_map`, notation `η_chance` and `n_t!`, a word `lookup?`, a declared `naïve`.\n")
    code, res = cite_doc(odd_text)
    for tok, name in (("Lib.A.lookup?", "lookup?"), ("A.get!", "get!"), ("Lib.A.«x.y»", "«x.y»"), ("Lib.A.«a b»", "«a b»"),
                      ("«x.y».aux_thm", "«x.y».aux_thm"), ("Odd.«x.y»", "«x.y»"), ("primrec₂_kc", "primrec₂_kc"), ("φ_map", "φ_map")):
        expect(f"cite: `{tok}` resolves", (reads(res, tok) or (None, None))[1] == ["Lib.A." + name], str(res)[-500:])
    expect("cite: a document's notation that ends no name, and a bare word with `?` or past ASCII and no underscore or hump, are neither resolved nor drift",
           code == 0 and not res.get("drift") and not any(reads(res, t) for t in ("η_chance", "n_t!", "lookup?", "naïve")), str(res)[-500:])
    manifest.write_text(FIXTURE_MANIFEST + "module Lib.Odd 1\nLib.Odd Lib.A.plain_one\n", encoding="utf-8")
    code, res = cite_doc(odd_text)
    gone = [d["msg"].split("`")[1] for d in res.get("drift", [])]
    expect("cite: a dotted odd name that no declaration answers drifts, a bare one past ASCII does not",
           code == 1 and gone == ["Lib.A.lookup?", "A.get!", "Lib.A.«x.y»", "Lib.A.«a b»", "Odd.«x.y»"], str(res)[-500:])
    manifest.write_text(FIXTURE_MANIFEST + "module Lib.Odd 2\nLib.Odd Lib.B.Host\nLib.Odd Host.own_thing\n", encoding="utf-8")
    toml.write_text(saved.replace("ambiguous_namespaces = []", 'ambiguous_namespaces = ["Host"]'), encoding="utf-8")
    code, res = cite_doc("\nDeclared `Host.own_thing`.\n")
    expect("cite: a name whose first part is in ambiguous_namespaces and is a declaration's last part resolves where it is declared",
           code == 0 and reads(res, "Host.own_thing") == ("decl-scoped", ["Host.own_thing"]), str(res)[-300:])
    code, res = cite_doc("\nUndeclared `Host.no_thing`.\n")
    expect("cite: such a name that is declared nowhere drifts", code == 1 and "Host.no_thing" in str(res.get("drift")), str(res)[-300:])
    toml.write_text(saved, encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST, encoding="utf-8")
    code, res = cite_doc("\nThe mark `«`,`Lib.A.byarms` and `a«b`.\n")
    expect("cite: a « that nothing closes takes no token after it", code == 0 and reads(res, "Lib.A.byarms") is not None, str(res)[-300:])
    # the handback's reading of a citation is `formal cite`'s: each token of the documents above, one to a line, under each binding
    tokens = sorted({t for text in written for t in TOKEN_BT.findall(text) if not t.endswith(".lean")})
    tokens = sorted({*tokens, "deep_mod", "myNs"})  # a module's and a namespace's own word, which an allowlist does not take from `formal cite`
    (root / "scripts" / "decls.txt").write_text(FIXTURE_MANIFEST + "module Lib.Code 1\nmodule Lib.Deep.Inner 0\nLib.B Lib.Host.lemma\n"
                                                "module Lib.Deep.deep_mod 0\nLib.B myNs.other\n"
                                                "Lib.Code Lib.Host.thing\nprivate Lib.Code Lib.Host.hidden\nprivate Lib.B Lib.B.helper_lemma\n"
                                                "module Lib.Odd 9\n" + ODD_ROWS,
                                                encoding="utf-8")
    doc.write_text("".join(f"`{t}`\n" for t in tokens), encoding="utf-8")
    bindings = [saved] + [saved.replace(f"{key} = []", f"{key} = {value}") for key, value in (
        ("upstream", '["Host.fromMathlib", "Lib.ext_lemma", "Lib.B.Cond", "kb_le"]'), ("notation", '["s_work", "s_tar", "deep_mod", "myNs"]'),
        ("open_targets", '["Lib.A.future_thm"]'), ("retired", '["no_such_decl"]'), ("ambiguous_namespaces", '["Host"]'),
        ("ambiguous_namespaces", '["Code"]'), ("ambiguous_namespaces", '["Lib"]'))]
    differs = []
    for binding in bindings:
        toml.write_text(binding, encoding="utf-8")
        cfg = Config(root)
        rs = list(rows(cfg))
        names = {r.name for r in rs if r.kind in ("decl", "private", "field")}
        reader = cite_reader(cfg, names, {r.module for r in rs if r.kind == "module"}, names)
        res = json.loads(quiet(do_cite, cfg, True)[1])
        cited = {r["line"] for r in res["resolved"] if r["kind"] not in ("file", "docs-link")}
        cited |= {int(d["where"].rsplit(":", 1)[1]) for d in res["drift"] if d["where"].startswith("papers/a.md:")}
        differs += [(t, sorted(cfg.ambiguous)) for n, t in enumerate(tokens, 1) if reader(t) != (n in cited)]
    expect("cite: `cite_reader` says yes to a token exactly where `formal cite` resolved it or drifted on it",
           len(tokens) > 20 and not differs, str(differs))
    toml.write_text(saved, encoding="utf-8")
    (root / "scripts" / "decls.txt").write_text(FIXTURE_MANIFEST, encoding="utf-8")
    doc.write_text(clean, encoding="utf-8")
    # the anchors
    lean = root / "ws" / "Lib" / "D.lean"
    good = "/-! See [Doc] §2, [Doc] Theorem\n  2.1, [Doc] §2 Theorem 2.1 and [Doc] Appendix A; [Doc] in general. -/\n"
    lean.write_text(good, encoding="utf-8")
    toml.write_text(saved.replace('# Key = "papers/x.md"', 'Doc = "papers/a.md"'), encoding="utf-8")
    code, out = quiet(do_anchors, Config(root))
    expect("anchors: a section, a wrapped statement, a riding statement and an appendix resolve; a bare key is the frontier",
           code == 0 and "resolved 2 section, 2 statement, 1 appendix" in out and "1 bare" in out, out[-400:])
    for plant, why in (("[Doc] §4.1", "a section with no heading"), ("[Doc] Lemma 2.1", "a statement of another kind"),
                       ("[Doc] §3 Theorem 2.1", "a statement riding a section it is not in"),
                       ("[Doc] Appendix B", "an appendix with no heading"), ("[Doc] §2–§4", "a chain whose endpoint has no heading")):
        lean.write_text(good + f"-- {plant}\n", encoding="utf-8")
        code, out = quiet(do_anchors, Config(root))
        expect(f"anchors: {why} drifts", code == 1 and "D.lean:3" in out, out[-300:])
    doc.write_text("# 1. Intro\n\n## §5 More\n\n## 6\n\ntext\n", encoding="utf-8")
    lean.write_text("-- [Doc] §1, [Doc] §5 and [Doc] §6\n", encoding="utf-8")
    code, out = quiet(do_anchors, Config(root))
    expect("anchors: a level-1 numbered heading, a § heading and a bare number resolve", code == 0, out[-300:])
    lean.unlink()
    code, out = quiet(do_anchors, Config(root))
    toml.write_text(saved.replace('# Key = "papers/x.md"', 'Doc = "papers/a.md"').replace('scan = ["ws/**/*.lean"]', 'scan = ["none/*.lean"]'), encoding="utf-8")
    code, out = quiet(do_anchors, Config(root))
    expect("anchors: no file in the scan fails as inventory rot", code == 1 and "rotted" in out, out[-200:])
    toml.write_text(saved, encoding="utf-8")
    code, out = quiet(do_anchors, Config(root))
    expect("anchors: no key bound could not check", code == 2, out[-200:])
    # the ratchet against a pinned baseline
    bl = root / "baseline.txt"
    code, out = quiet(do_hypotheses, Config(root), "HEAD", str(bl), True)
    expect("hypotheses: --update pins a first baseline", code == 0 and bl.is_file() and "Lib.A Lib.A.kb_le Lib.B.Cond" in bl.read_text())
    bl.write_text("Lib.A Lib.A.kb_le Lib.B.Other\n", encoding="utf-8")
    code, out = quiet(do_hypotheses, Config(root), "HEAD", str(bl), False)
    expect("hypotheses: a shipped theorem gaining a condition fails, the one it lost is a discharge",
           code == 1 and "GREW     Lib.A.kb_le gained the named condition `Lib.B.Cond`" in out and "better" in out, out[-400:])
    code, out = quiet(do_hypotheses, Config(root), "HEAD", str(bl), True)
    expect("hypotheses: --update locks the discharge in and never the growth", code == 1 and "Lib.A Lib.A.kb_le -\n" in bl.read_text()
           and "kb_le Lib.B.Cond" not in bl.read_text() and "Lib.B.Other" not in bl.read_text(), bl.read_text())
    code, out = quiet(do_hypotheses, Config(root), "HEAD", str(bl), False)
    expect("hypotheses: a declaration the baseline pins with no condition, gaining one, is a growth, never new",
           code == 1 and "GREW     Lib.A.kb_le gained" in out, out[-300:])
    (root / "scripts" / "decls.txt").write_text(FIXTURE_MANIFEST.replace("hypothesis Lib.A Lib.A.kb_le Lib.B.Cond\n", ""), encoding="utf-8")
    code, out = quiet(do_hypotheses, Config(root), "HEAD", str(bl), False)
    expect("hypotheses: a manifest with no hypothesis row is INERT, never a pass", code == 0 and "INERT" in out and "not a pass" in out)
    (root / "scripts" / "decls.txt").write_text(FIXTURE_MANIFEST, encoding="utf-8")
    bl.unlink()


def files_scenarios(root, expect):
    """`formal cite` over dotted tokens that name a file of the project, in a git repository and in a tree that is none."""
    (root / "formal.toml").write_text('[documents]\nscan = ["papers/*.md"]\n', encoding="utf-8")
    (root / "scripts").mkdir()
    manifest = root / "scripts" / "decls.txt"
    rows_text = "module Lib.Host 1\nLib.Host Lib.Host.thing\nmodule Lib.A 1\nLib.A Lib.A.lookup\n"
    manifest.write_text(rows_text, encoding="utf-8")
    for d in ("papers", "notes", "build", "node_modules"):
        (root / d).mkdir()
    doc = root / "papers" / "a.md"
    (root / ".gitignore").write_text("build/\nnode_modules/\n", encoding="utf-8")

    def run():
        code, out = quiet(do_cite, Config(root), True)
        res = json.loads(out)
        return code, res.get("files"), [(d["msg"].split("`") + [""])[1] for d in res.get("drift", [])]

    def git_(*args):
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True).returncode == 0

    (root / "notes" / "Host.md").write_text("x\n", encoding="utf-8")
    (root / "build" / "Host.log").write_text("x\n", encoding="utf-8")
    (root / "node_modules" / "Host.js").write_text("x\n", encoding="utf-8")
    doc.write_text("The files `Host.md`, `lookup.py`, `Host.log` and `Host.txt`.\n", encoding="utf-8")
    if shutil.which("git") and git_("init", "-q") and git_("add", "notes", ".gitignore"):
        (root / "notes" / "lookup.py").write_text("x\n", encoding="utf-8")  # untracked
        code, files, drift = run()
        expect("cite: a tracked and an untracked file of the project are files, no citation and no drift", files == ["Host.md", "lookup.py"], str(files))
        expect("cite: an ignored file and no file drift", code == 1 and drift == ["Host.log", "Host.txt"], str(drift))
        code, out = quiet(do_cite, Config(root))
        expect("cite: the text lists the files of the project", "\nfiles of the project, not read as names (2): Host.md, lookup.py\n" in out, out[-500:])
        # a workspace that is a repository of its own, asked from a hook, where GIT_DIR names the outer one
        (root / "formal").mkdir()
        (root / "formal" / "Host.toml").write_text("x\n", encoding="utf-8")
        nested = subprocess.run(["git", "init", "-q"], cwd=root / "formal", capture_output=True).returncode == 0
        (root / ".git" / "info").mkdir(exist_ok=True)
        (root / ".git" / "info" / "exclude").write_text("Host.toml\n", encoding="utf-8")  # the outer repository's list cannot name it
        doc.write_text("`Host.toml`.\n", encoding="utf-8")
        held_env = os.environ.get("GIT_DIR")
        os.environ["GIT_DIR"] = str(root / ".git")
        try:
            code, files, drift = run()
        finally:
            os.environ.pop("GIT_DIR") if held_env is None else os.environ.update(GIT_DIR=held_env)
        expect("cite: a file of a workspace that is its own repository is a file of the project", nested and files == ["Host.toml"], f"{files} {drift}")
        shutil.rmtree(root / "formal")
        doc.write_text("The files `Host.md`, `lookup.py`, `Host.log` and `Host.txt`.\n", encoding="utf-8")
        shutil.rmtree(root / ".git")
    (root / "notes" / "lookup.py").write_text("x\n", encoding="utf-8")
    code, files, drift = run()
    expect("cite: with no git the tree's files are read, a build's directory left out",
           files == ["Host.md", "lookup.py"] and drift == ["Host.log", "Host.txt"], f"{files} {drift}")
    manifest.write_text(rows_text + "Lib.Host Lib.Host.md\n", encoding="utf-8")
    code, files, drift = run()
    expect("cite: a declaration and a file of one name: the declaration wins", "Host.md" not in files and "Host.md" not in drift, f"{files} {drift}")
    listed, real = [], project_files
    globals()["project_files"] = lambda cfg: listed.append(1) or real(cfg)
    try:
        doc.write_text("The bound `Host.thing`.\n", encoding="utf-8")
        run()
        unasked = len(listed)
        doc.write_text("`Host.md_` and `Host.log`, `Host.txt`.\n", encoding="utf-8")
        run()
    finally:
        globals()["project_files"] = real
    expect("cite: the project's files are listed only where a dotted token is about to drift, and once", unasked == 0 and len(listed) == 1, f"{unasked} {len(listed)}")
    doc.write_text("Nothing cited.\n", encoding="utf-8")
    code, out = quiet(do_cite, Config(root))
    expect("cite: with no file taken for a name the text lists none", code == 0 and "files of the project" not in out, out[-300:])
    doc.unlink()
    code, files, drift = run()
    expect("cite --json: with no document the answer has `files`, empty", code == 1 and files == [], str(files))
    manifest.unlink()
    code, files, drift = run()
    expect("cite --json: with no manifest the answer has `files`, empty", code == 2 and files == [], str(files))


def structure_scenarios(root, expect):
    """`formal check` reading the tree against the manifests, the umbrellas and the package order."""
    toml = root / "formal.toml"
    written = toml.read_text(encoding="utf-8")
    saved = written.replace("umbrellas = false", "umbrellas = true")
    toml.write_text(saved, encoding="utf-8")
    manifest = root / "scripts" / "decls.txt"
    umbrella = root / "ws" / "Lib.lean"
    full = umbrella.read_text(encoding="utf-8")
    toml.write_text(written, encoding="utf-8")
    (root / "ws" / "Lib" / "Z.lean").write_text("theorem z : True := trivial\n", encoding="utf-8")
    umbrella.write_text("import Lib.A\n", encoding="utf-8")  # A imports nothing of B: B is reached by no import, or through A below
    (root / "ws" / "Lib" / "A.lean").write_text("import Lib.B\nimport Lib.C\n" + (a_text := (root / "ws" / "Lib" / "A.lean").read_text(encoding="utf-8")), encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: as init writes it, a module nobody imports fails as missing from the manifest, with the way it comes to be",
           code == 1 and "missing: Lib.Z" in out and "one that stays missing is imported by no root of [packages]" in out and "does not import" not in out, out[-400:])
    (root / "ws" / "Lib" / "Z.lean").unlink()
    code, out = quiet(do_check, Config(root))
    expect("check: as init writes it, a main file that imports some modules through others passes", code == 0, out[-400:])
    (root / "ws" / "Lib" / "A.lean").write_text(a_text, encoding="utf-8")
    umbrella.write_text(full, encoding="utf-8")
    toml.write_text(saved, encoding="utf-8")
    (root / "ws" / "Lib" / "Z.lean").write_text("theorem z : True := trivial\n", encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: a module the manifest does not list, and its umbrella's omission, are problems",
           code == 1 and "missing: Lib.Z" in out and "does not import Lib.Z" in out, out[-400:])
    (root / "ws" / "Lib" / "Z.lean").unlink()
    umbrella.write_text(full + "import Lib.Gone\n", encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST + "axiom Lib.A Lib.A.KB\n", encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: an `axiom` row is read as a kind, counted in the coverage line", "axiom 1" in out and "matches no known row kind" not in out, out[-400:])
    manifest.write_text(FIXTURE_MANIFEST + "axiom Lib.A\n", encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: an `axiom` row without its declaration's name is a problem", code == 1 and "matches no known row kind" in out and "axiom Lib.A" in out, out[-400:])
    manifest.write_text(FIXTURE_MANIFEST + "module Lib.Old 0\n", encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: an umbrella importing a module not in the tree, and a manifest module not in it, are problems",
           code == 1 and "imports Lib.Gone, which is not in the tree" in out and "extra: Lib.Old" in out, out[-400:])
    toml.write_text(saved.replace("umbrellas = true", "umbrellas = false"), encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: umbrellas = false leaves the umbrella unread", "Lib.Gone" not in out, out[-300:])
    toml.write_text(saved.replace("umbrellas = true", 'umbrellas = "false"'), encoding="utf-8")
    try:
        Config(root)
        expect("check: an umbrellas binding that is not a boolean is refused", False)
    except Refused:
        expect("check: an umbrellas binding that is not a boolean is refused", True)
    toml.write_text(saved, encoding="utf-8")
    umbrella.write_text(full, encoding="utf-8")
    (root / "ws" / "Lib" / "Tests.lean").write_text("theorem tst : True := trivial\n", encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST + "module Lib.Tests 1\n", encoding="utf-8")
    (root / "ws" / "lakefile.toml").write_text('name = "lib"\n\n[[lean_lib]]\nname = "Lib"\n\n[[lean_lib]]\nname = "Tests"\nroots = ["Lib.Tests"]\n', encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: a module the lakefile declares as a library root of its own stands outside the umbrella", "Lib.Tests" not in out, out[-300:])
    (root / "ws" / "lakefile.toml").unlink()
    code, out = quiet(do_check, Config(root))
    expect("check: without that declaration it is the umbrella's to import", "does not import Lib.Tests" in out, out[-300:])
    (root / "ws" / "Lib" / "Tests.lean").unlink()
    umbrella.write_text(full, encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST, encoding="utf-8")
    (root / "ws" / "up").mkdir()
    (root / "ws" / "up" / "Up.lean").write_text("import Lib.A\n", encoding="utf-8")
    (root / "ws" / "Lib" / "E.lean").write_text("import Up\n", encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST + "module Up 0\nmodule Lib.E 0\n", encoding="utf-8")
    umbrella.write_text(full + "import Lib.E\n", encoding="utf-8")
    toml.write_text(saved.replace('Lib = "."', 'Lib = "."\nUp = "up"').replace("package_order = []", 'package_order = ["up", "."]'), encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: an import from a lower package of a higher one is against the package order, the other way is not",
           code == 1 and "Up.lean imports Lib.A, against the package order up -> ." in out and "E.lean imports" not in out, out[-400:])
    for p in (root / "ws" / "Lib" / "E.lean", root / "ws" / "up" / "Up.lean"):
        p.unlink()
    (root / "ws" / "up").rmdir()
    umbrella.write_text(full, encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST, encoding="utf-8")
    toml.write_text(saved, encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST.replace("# own roots: Lib\n", ""), encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: a manifest that does not say the roots it read as own is an older generator's, to copy and regenerate",
           code == 1 and "decls.txt does not say which roots" in out and "copy the land skill's scripts/DeclManifest.lean" in out, out[-400:])
    manifest.write_text(FIXTURE_MANIFEST.replace("# own roots: Lib", "# own roots: Lib,Mathlib"), encoding="utf-8")
    code, out = quiet(do_check, Config(root))
    expect("check: a root [packages] does not bind, read as own, is a problem",
           code == 1 and "definitions under Mathlib as named conditions, a root [packages] does not bind" in out, out[-400:])
    (root / "ws" / "up").mkdir()
    (root / "ws" / "up" / "Up.lean").write_text("def u : Prop := True\n", encoding="utf-8")
    (root / "ws" / "Lib" / "E.lean").write_text("import Lib.F\n", encoding="utf-8")
    (root / "ws" / "Lib" / "F.lean").write_text("import Up\n", encoding="utf-8")
    umbrella.write_text(full + "import Lib.E\nimport Lib.F\n", encoding="utf-8")
    toml.write_text(saved.replace('Lib = "."', 'Lib = "."\nUp = "up"').replace("package_order = []", 'package_order = ["up", "."]'), encoding="utf-8")
    for own, left in (("Lib", True), ("Lib,Up", False)):
        manifest.write_text(FIXTURE_MANIFEST.replace("# own roots: Lib", f"# own roots: {own}") + "module Lib.E 0\nmodule Lib.F 0\n", encoding="utf-8")
        code, out = quiet(do_check, Config(root))
        expect(f"check: a bound root the package imports through another module {'left out of' if left else 'among'} the roots read as own "
               f"{'is' if left else 'is not'} a problem", ("decls.txt leaves Up out of the roots" in out) == left, out[-400:])
    for p in (root / "ws" / "Lib" / "E.lean", root / "ws" / "Lib" / "F.lean", root / "ws" / "up" / "Up.lean"):
        p.unlink()
    (root / "ws" / "up").rmdir()
    umbrella.write_text(full, encoding="utf-8")
    manifest.write_text(FIXTURE_MANIFEST, encoding="utf-8")
    toml.write_text(written, encoding="utf-8")


def package_scenarios(root, expect):
    """Two packages with a manifest each in a git repository: the handback's staleness per package, the register,
    the ratchet against a base revision and the witnesses report."""
    def sh(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                               "-c", "core.hooksPath=/dev/null", *args], cwd=root, capture_output=True, text=True)

    if not shutil.which("git") or sh("init", "-q").returncode != 0:
        return
    ws = root / "ws"
    for d in (ws / "Hi", ws / "lo" / "Lo", root / "scripts"):
        d.mkdir(parents=True)
    (ws / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
    (ws / "Hi.lean").write_text("import Hi.A\n#guard_msgs in\n#check 1\n", encoding="utf-8")
    (ws / "Hi" / "A.lean").write_text("namespace Hi\ntheorem t (h : Lo.C 1) : True := trivial\nend Hi\n", encoding="utf-8")
    (ws / "lo" / "Lo.lean").write_text("import Lo.B\n", encoding="utf-8")
    (ws / "lo" / "Lo" / "B.lean").write_text("namespace Lo\ndef C (n : Nat) : Prop := n = 1\nend Lo\n", encoding="utf-8")
    hi = "module Hi 0\nmodule Hi.A 1\nHi.A Hi.t\nhypothesis Hi.A Hi.t Lo.C\n"
    lo = "module Lo 0\nmodule Lo.B 1\nLo.B Lo.C\n"
    (root / "scripts" / "hi.txt").write_text(hi, encoding="utf-8")
    (root / "scripts" / "lo.txt").write_text(lo, encoding="utf-8")
    (root / "formal.toml").write_text(INIT_TOML.format(**{**INIT_DEFAULTS, "files": '["scripts/hi.txt", "scripts/lo.txt"]', "generate": '"gen"',
                                                          "packages": 'Hi = "."\nLo = "lo"', "order": '["lo", "."]'},
                                                       ws="ws", instructions="ws/AGENTS.md"), encoding="utf-8")
    sh("add", "-A")
    sh("commit", "-qm", "base", "--no-verify")
    cfg = Config(root)
    old = os.path.getmtime(root / "scripts" / "hi.txt") - 100
    os.utime(root / "scripts" / "hi.txt", (old, old))
    (ws / "lo" / "Lo" / "B.lean").write_text("namespace Lo\ndef C (n : Nat) : Prop := n = 2\nend Lo\n", encoding="utf-8")
    t = os.path.getmtime(ws / "lo" / "Lo" / "B.lean") + 5
    os.utime(root / "scripts" / "lo.txt", (t, t))
    code, out = quiet(do_handback, cfg, "HEAD", None)
    expect("handback: one package's edit, its own manifest regenerated, is read though another manifest is older", code == 0, out[-300:])
    t += 10
    with open(ws / "Hi.lean", "a", encoding="utf-8") as f:
        f.write("#guard_msgs in\n#check 2\n")
    os.utime(ws / "Hi.lean", (t, t))
    code, out = quiet(do_handback, cfg, "HEAD", None)
    expect("handback: an edited umbrella of imports and guards needs no regenerated manifest", code == 0, out[-300:])
    (ws / "Hi" / "A.lean").write_text("namespace Hi\ntheorem t (h : Lo.C 1) : 1 = 1 := rfl\nend Hi\n", encoding="utf-8")
    os.utime(ws / "Hi" / "A.lean", (t, t))
    code, out = quiet(do_handback, cfg, "HEAD", None)
    expect("handback: a module edited after its own package's manifest is refused", code == 2 and "hi.txt is older than ws/Hi/A.lean" in out, out[-300:])
    (ws / "Hi" / "A.lean").write_text("namespace Hi\nend Hi\n", encoding="utf-8")
    os.utime(ws / "Hi" / "A.lean", (t, t))
    code, out = quiet(do_handback, cfg, "HEAD", None)
    expect("handback: a module whose last declaration was deleted needs its manifest regenerated", code == 2, out[-300:])
    (ws / "Hi.lean").write_text("import Hi.A\ninstance : Inhabited Nat := ⟨0⟩\n", encoding="utf-8")
    sh("checkout", "-q", "--", "ws/Hi/A.lean")
    os.utime(ws / "Hi.lean", (t, t))
    code, out = quiet(do_handback, cfg, "HEAD", None)
    expect("handback: an umbrella gaining an anonymous instance needs its manifest regenerated", code == 2, out[-300:])
    sh("checkout", "-q", "--", ".")
    (root / ".gitignore").write_text("Scratch.lean\n", encoding="utf-8")
    (ws / "Hi" / "Scratch.lean").write_text("theorem s : True := trivial\n", encoding="utf-8")
    code, out = quiet(do_check, cfg)
    expect("check: a file git ignores under a root is not a module of the tree", "Scratch" not in out, out[-300:])
    (ws / "Hi" / "Scratch.lean").unlink()
    (root / ".gitignore").unlink()
    # the ratchet against the base, and the witnesses
    (root / "scripts" / "hi.txt").write_text(hi + "hypothesis Hi.A Hi.t Lo.D\nHi.A Hi.u\nhypothesis Hi.A Hi.u Lo.C\nhypothesis Hi.A Hi.u Lo.D\n", encoding="utf-8")
    code, out = quiet(do_hypotheses, cfg, "HEAD", None, False)
    expect("hypotheses: against the base, a shipped theorem gaining a condition fails and a new one is reported",
           code == 1 and "GREW     Hi.t gained the named condition `Lo.D`" in out and "new      Hi.u" in out, out[-400:])
    code, out = quiet(do_witnesses, cfg, None)
    expect("witnesses: a theorem with two named conditions and no witness is listed under its module", code == 0 and "[Hi.A]" in out
           and "Hi.u  (2: C, D)" in out and "Hi.t  (2" in out, out[-400:])
    code, out = quiet(do_witnesses, cfg, "HEAD")
    expect("witnesses: --base lists only the theorems new since it", "Hi.u" in out and "Hi.t " not in out, out[-400:])
    code, out = quiet(do_hypotheses, cfg, "HEAD", None, True)
    expect("hypotheses: --update without --baseline could not run", code == 2)
    sh("checkout", "-q", "--", ".")
    # the register
    code, out = quiet(do_register, cfg)
    expect("register: no class bound could not check", code == 2, out[-200:])
    toml = (root / "formal.toml").read_text(encoding="utf-8")
    classes = ('sanctioned = [\'ROW-[0-9]+\']\n[[register.class]]\nname = "vocabulary"\npatterns = [\'\\bsession\\b\']\n'
               '[[register.class]]\nname = "tags"\ncase = "sensitive"\npatterns = [\'\\bT[0-9]+\\b\', \'^-- TODO\']\n'
               '[[register.class]]\nname = "lower names nothing above"\ncase = "sensitive"\nstrip = false\nscope = ["ws/lo/**"]\npatterns = [\'ROW-[0-9]+\']\n')
    (root / "formal.toml").write_text(toml.replace("sanctioned = []\n", classes), encoding="utf-8")
    cfg = Config(root)
    code, out = quiet(do_register, cfg)
    expect("register: a shipped tree with none of the classes is clean", code == 0 and "4 shipped file(s)" in out, out[-300:])
    for f, line, why in (("ws/Hi/A.lean", "-- see the Session notes", "a class matched in another case"),
                         ("ws/Hi/A.lean", "-- ROW-3 and the session", "an internal word beside a sanctioned token"),
                         ("ws/Hi.lean", "-- T12", "a case-sensitive tag"),
                         ("ws/lo/Lo.lean", "-- ROW-3", "a token sanctioned above, in the subtree whose class forbids it"),
                         ("ws/Hi.lean", "-- see\n-- TODO internal", "a line-anchored pattern on a line other than the first")):
        p = root / f
        keep = p.read_text(encoding="utf-8")
        p.write_text(keep + line + "\n", encoding="utf-8")
        code, out = quiet(do_register, cfg)
        expect(f"register: {why} fails", code == 1 and f"{f}:" in out, out[-300:])
        p.write_text(keep, encoding="utf-8")
    (root / "ws" / "Hi.lean").write_text("import Hi.A\n-- t12, as a binder\n-- ROW-3, outside the subtree\n", encoding="utf-8")
    code, out = quiet(do_register, cfg)
    expect("register: a case-sensitive class leaves a lowercase binder alone, and a scoped class reads its subtree only", code == 0, out[-300:])
    gen = ws / "DeclManifest.lean"
    gen.write_bytes((Path(__file__).parent / "DeclManifest.lean").read_bytes())
    sh("add", "--", "ws/DeclManifest.lean")
    paths = Config(root)
    paths.sanctioned, paths.register_classes = [], [{"name": "private paths", "patterns": [r"\.\./scripts/", r"\bscripts/decls"]}]
    code, out = quiet(do_register, paths)
    expect("register: the generator copied byte for byte trips no class of private paths", code == 0, out[-300:])
    gen.write_text(gen.read_text(encoding="utf-8").replace("--out <manifest>.txt", "--out ../scripts/decls.txt"), encoding="utf-8")
    code, out = quiet(do_register, paths)
    expect("register: a usage line naming a path into the tree would", code == 1 and "DeclManifest.lean:" in out, out[-300:])
    gen.unlink()
    sh("rm", "-q", "--cached", "--", "ws/DeclManifest.lean")
    # the file class, bound alone: a file a lower package names is a module of it, or of the packages bound
    with_classes = (root / "formal.toml").read_text(encoding="utf-8")

    def files_class(body):
        (root / "formal.toml").write_text(toml.replace("sanctioned = []\n", "sanctioned = []\n[[register.files]]\n" + body), encoding="utf-8")
        return Config(root)

    lower = 'name = "lower names its own"\nscope = ["ws/lo/**/*.lean"]\npackages = ["lo"]\nallow = [\'^Mathlib/\', \'^Ext\\.lean$\']\n'
    cfg = files_class(lower)
    lo_b = ws / "lo" / "Lo" / "B.lean"
    keep = lo_b.read_text(encoding="utf-8")
    lo_b.write_text(keep + "-- as in `Lo/B.lean`, B.lean, ../Lo.lean and ws/lo/Lo.lean\n", encoding="utf-8")
    code, out = quiet(do_register, cfg)
    expect("register: a file class bound alone runs, and a lower package naming its own modules is clean",
           code == 0 and "lower names its own 2" in out and "modules per package: lo 2, . 2" in out, out[-300:])
    for line, name, why in (("-- after `A.lean`", "A.lean", "a lower package naming an upper package's module by its file name"),
                            ("-- see Hi/A.lean", "Hi/A.lean", "a lower package naming an upper package's module by its path"),
                            ("-- see Floored.lean", "Floored.lean", "a lower package naming a file of no package"),
                            ("-- see old/Lo/B.lean", "old/Lo/B.lean", "a qualified name no module's path ends in")):
        lo_b.write_text(keep + line + "\n", encoding="utf-8")
        code, out = quiet(do_register, cfg)
        expect(f"register: {why} fails", code == 1 and f"ws/lo/Lo/B.lean:4: [lower names its own] `{name}` in:" in out, out[-300:])
    lo_b.write_text(keep + "-- after Mathlib's Ext.lean, Mathlib/Order/Ext.lean\n", encoding="utf-8")
    code, out = quiet(do_register, cfg)
    expect("register: a file name the class allows, bare or path-qualified, is clean", code == 0, out[-300:])
    lo_b.write_text(keep + "-- after Ext.lean, as in Other/Ext.lean\n", encoding="utf-8")
    code, out = quiet(do_register, cfg)
    expect("register: a bare-name allow entry lets no path-qualified mention of the same name through",
           code == 1 and "ws/lo/Lo/B.lean:4: [lower names its own] `Other/Ext.lean` in:" in out and "`Ext.lean` in:" not in out, out[-300:])
    code, out = quiet(do_register, files_class(lower.replace('scope = ["ws/lo/**/*.lean"]', 'scope = ["ws/gone/**"]')))
    expect("register: a file class reaching no shipped file fails as rot", code == 1 and "`lower names its own` reaches no shipped file" in out, out[-300:])
    lo_b.write_text(keep + "-- after `A.lean`\n", encoding="utf-8")
    hi_a = ws / "Hi" / "A.lean"
    hi_keep = hi_a.read_text(encoding="utf-8")
    hi_a.write_text(hi_keep + "-- after `Lo/B.lean` and `A.lean`\n", encoding="utf-8")
    code, out = quiet(do_register, files_class('name = "by the order"\nscope = ["ws/**/*.lean"]\n'))
    expect("register: a file class binding no packages reads each file's own package and those before it",
           code == 1 and "ws/lo/Lo/B.lean:4: [by the order] `A.lean`" in out and "Hi/A.lean:4" not in out, out[-300:])
    hi_a.write_text(hi_keep, encoding="utf-8")
    # a library required by path from outside the repository: its modules listed in its own repository, or on disk
    with tempfile.TemporaryDirectory() as ext_tmp:
        ext = Path(ext_tmp) / "base"
        (ext / "Base").mkdir(parents=True)
        (ext / "Base" / "Core.lean").write_text("def core := 0\n", encoding="utf-8")
        (ext / ".lake" / "build").mkdir(parents=True)
        (ext / ".lake" / "build" / "Built.lean").write_text("", encoding="utf-8")
        up = Path(os.path.relpath(ext, ws)).as_posix()
        outside = ('name = "lower names the library"\nscope = ["ws/lo/**/*.lean"]\n'
                   f'packages = ["lo", "{up}"]\n')

        def ext_class():
            (root / "formal.toml").write_text(toml.replace('Lo = "lo"', f'Lo = "lo"\nBase = "{up}"').replace(
                "sanctioned = []\n", "sanctioned = []\n[[register.files]]\n" + outside), encoding="utf-8")
            return Config(root)

        for line, ok, why in (("-- after Base/Core.lean and Core.lean", True, "a module of a package outside the repository, on disk, is clean"),
                              ("-- after ../../base/Base/Core.lean", True, "a module of a package outside the repository named by its `../` path is clean"),
                              ("-- after Built.lean", False, "a build's file of a package outside the repository is no module")):
            lo_b.write_text(keep + line + "\n", encoding="utf-8")
            code, out = quiet(do_register, ext_class())
            expect(f"register: {why}", (code == 0) == ok and "COULD NOT CHECK" not in out, out[-300:])
        if subprocess.run(["git", "-C", str(ext), "init", "-q"], capture_output=True).returncode == 0:
            subprocess.run(["git", "-C", str(ext), "add", "--", "Base/Core.lean"], capture_output=True)
            (ext / "Base" / "Scratch.lean").write_text("", encoding="utf-8")
            lo_b.write_text(keep + "-- after Base/Core.lean, not Scratch.lean\n", encoding="utf-8")
            code, out = quiet(do_register, ext_class())
            expect("register: a package outside the repository in a repository of its own is listed by what that one tracks",
                   code == 1 and "`Scratch.lean` in:" in out and "`Base/Core.lean` in:" not in out, out[-300:])
    lo_b.write_text(keep, encoding="utf-8")
    for body, why in ((lower.replace('packages = ["lo"]', 'packages = ["lo", "Lo"]'), "a packages entry that is no package directory"),
                      (lower.replace('packages = ["lo"]', 'package = ["lo"]'), "a key the file class does not read"),
                      (lower.replace('packages = ["lo"]', "packages = []"), "an empty packages list")):
        try:
            files_class(body)
            expect(f"register: {why} is refused at load", False)
        except Refused:
            expect(f"register: {why} is refused at load", True)
    (root / "formal.toml").write_text(with_classes, encoding="utf-8")
    (root / "formal.toml").write_text((root / "formal.toml").read_text(encoding="utf-8").replace('ship = ["ws"]', 'ship = ["nowhere"]'), encoding="utf-8")
    code, out = quiet(do_register, Config(root))
    expect("register: an empty scope fails as inventory rot", code == 1 and "scope is empty" in out, out[-300:])


def init_scenarios(root, expect):
    """`formal init` in a project whose other bindings already say what formal.toml repeats: the instructions
    file the workspace has, the records, the log and the citation key."""
    (root / "lean" / "inner").mkdir(parents=True)
    (root / "lean" / "lakefile.toml").write_text('name = "proj"\n\n[[lean_lib]]\nname = "Proj"\n\n[[require]]\nname = "inner"\npath = "inner"\n', encoding="utf-8")
    (root / "lean" / "CLAUDE.md").write_text("# rules\n", encoding="utf-8")
    # the formal plugin on its own: no flow.toml, no library.toml, and `init` still writes a formal.toml that reads, its record bindings empty
    quiet(do_init, root, "lean")
    cfg = Config(root)
    (root / "formal.toml").unlink()
    expect("init: with no research setup the record bindings are empty, no flow.toml is read or required, and the check runs",
           cfg.records == () and cfg.id_prefixes == () and cfg.meta_names == () and cfg.key_patterns == ()
           and not (root / "flow.toml").exists(), f"{cfg.records} {cfg.id_prefixes}")
    draft = "<prompt session=fresh>\nT\nSource: ref:smith-2020 and T-0007.\nRefute first: n = 1.\nCommissioned: `foo`.\n</prompt>\n"
    expect("init: with no research setup a handoff naming a record by its id raises no register warning, there being no records to name",
           not any("ref:smith-2020" in p or "T-0007" in p for p in check_handoff(draft, cfg)[0]))
    (root / "flow.toml").write_text('[paths]\nrecords = "notes"\narchive = "notes/archive"\nlog = "journal/LOG.md"\n'
                                    'log_archive = "journal/old"\n\n[prefixes]\nidea = "I"\nquestion = "Q"\ntask = "T"\nfinding = "F"\n\n'
                                    '[evidence]\nmanifest = "build/proj.decls"\n', encoding="utf-8")
    (root / "library.toml").write_text('[cite]\nprefix = "ref:"\n', encoding="utf-8")
    quiet(do_init, root, "lean")
    cfg = Config(root)
    expect("init: the instructions file is the one the workspace has, and what ships leaves it out",
           cfg.instructions == root / "lean" / "CLAUDE.md" and cfg.ship_exclude == ["lean/CLAUDE.md"], f"{cfg.instructions} {cfg.ship_exclude}")
    expect("init: the manifest is the kit's name, and its command writes it; a flow.toml binding of one is not read",
           cfg.manifests == [root / "scripts" / "decls.txt"] and cfg.generate.endswith("--out ../scripts/decls.txt"), f"{cfg.manifests} {cfg.generate}")
    expect("init: the records, the ids, the log and the citation key are the flow's and the library's",
           cfg.records == ("notes", "journal/old") and cfg.id_prefixes == ("I", "Q", "T", "F") and cfg.meta_names == ("LOG.md",)
           and cfg.key_patterns == ("ref:[a-z0-9][a-z0-9-]*",), f"{cfg.records} {cfg.id_prefixes} {cfg.meta_names} {cfg.key_patterns}")
    snap = lambda: {q: q.read_bytes() for q in sorted(root.rglob("*")) if q.is_file()}
    before = snap()
    r = subprocess.run([sys.executable, __file__, "init", "--print-instructions", "--root", str(root)], capture_output=True, text=True)
    expect("init --print-instructions prints the paragraphs for formal.toml as it stands and writes nothing",
           r.returncode == 0 and "The prover workspace is `lean/`; its standing rules are `lean/CLAUDE.md`" in r.stdout and snap() == before, r.stdout + r.stderr)
    expect("the paragraphs name no plugin-cache path and no wrapper: the script's path is the skill's to give, and the project keeps none",
           "plugins/cache" not in r.stdout and "<version>" not in r.stdout and "the skill gives the script's path" in r.stdout
           and "keeps no wrapper or make target over it" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as t2:
        r = subprocess.run([sys.executable, __file__, "init", "--print-instructions", "--root", t2, "--workspace", "prover"], capture_output=True, text=True)
        expect("init --print-instructions with no formal.toml prints the workspace given and writes nothing",
               r.returncode == 0 and "The prover workspace is `prover/`; its standing rules are `prover/AGENTS.md`" in r.stdout and not any(Path(t2).iterdir()),
               r.stdout + r.stderr)
    draft = ("<prompt session=fresh>\nT\nSource: ref:smith-2020 and T-0007.\nRefute first: n = 1.\n"
             "Commissioned: `foo`.\n</prompt>\n")
    problems, _ = check_handoff(draft, cfg)
    expect("init: a handoff naming the library's key or the flow's id needs the register warning",
           any("ref:smith-2020" in p and "T-0007" in p for p in problems), "; ".join(problems)[:200])
    (root / "lean" / "inner" / "lakefile.toml").write_text('name = "inner"\n\n[[lean_lib]]\nname = "Inner"\n', encoding="utf-8")
    (root / "flow.toml").write_text((root / "flow.toml").read_text(encoding="utf-8").replace(
        'manifest = "build/proj.decls"', 'manifest = ["build/inner.decls", "build/proj.decls"]'), encoding="utf-8")
    quiet(do_init, root, "lean", True)
    cfg = Config(root)
    expect("init: with several packages each takes a manifest under its package's name",
           cfg.manifests == [root / "scripts" / "proj-decls.txt", root / "scripts" / "inner-decls.txt"]
           and "--roots Inner --out ../scripts/inner-decls.txt" in cfg.generate and "--own" not in cfg.generate, f"{cfg.manifests} {cfg.generate}")


def lake_scenarios(tmp, expect):
    """What `probe` and `init` read of lakefiles: which libraries get a manifest, under which directory, in which package."""
    def make(name, files):
        root = tmp / name
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        return root

    lib = lambda name, more="": f'[[lean_lib]]\nname = "{name}"\n{more}'
    packages = lambda root: {r: d.relative_to(root).as_posix() for r, d in Config(root).packages.items()}

    for form, files in (("lakefile.toml", {"lakefile.toml": 'name = "p"\n' + lib("P"),
                                           "docbuild/lakefile.toml": 'name = "docs"\n[[require]]\nname = "p"\npath = "../"\n'}),
                        ("lakefile.lean", {"lakefile.lean": "package p\nlean_lib P\n",
                                           "docbuild/lakefile.lean": 'package docs\nrequire p from ".."\n'})):
        root = make(f"docs-{form}", {**files, "P.lean": ""})
        rep = probe(root)
        text = render_probe(rep)
        expect(f"probe: a package requiring the one it lies in ({form}) is a package of that workspace, and takes no manifest",
               [w["dir"] for w in rep["workspaces"]] == ["."] and [p["dir"] for p in rep["workspaces"][0]["packages"]] == [".", "docbuild"]
               and "package docs at docbuild/: no library, so no manifest" in text, text)
        _, out = quiet(do_init, root, ".")
        cfg = Config(root)
        expect(f"init: a package with no library ({form}) has no manifest and no place in the package order",
               [m.name for m in cfg.manifests] == ["decls.txt"] and cfg.package_order == [] and "<Root>" not in cfg.generate
               and "from the lakefiles of 1 package(s)" in out, f"{cfg.manifests} {cfg.package_order} {out}")

    root = make("left", {"lakefile.toml": 'name = "p"\ndefaultTargets = ["p/P:shared", "@p/Loose"]\n' + lib("P") + lib("Tests") + lib("Loose"),
                         "P.lean": "", "Tests.lean": "", "Loose/A.lean": ""})
    rep = probe(root)
    text = render_probe(rep)
    expect("probe: a library that is no default target and one with no root module are left out, each said with why",
           rep["workspaces"][0]["roots"] == ["P"] and "library Tests left out: no default target of the lakefile" in text
           and "library Loose left out: no root module Loose.lean; a file Loose.lean importing its modules would give it one" in text, text)
    gen = [x for x in rep["proposals"] if x["item"] == "manifest of ."][0]["commands"]
    expect("probe: the build it prints names the libraries taken", gen[1] == "lake build P" and "--roots P " in gen[2], str(gen))
    (root / "formal.toml").write_text('[manifest]\ngenerate = "lake env lean --run DeclManifest.lean --roots P,Tests --out ../d.txt"\n', encoding="utf-8")
    gen = [x for x in probe(root)["proposals"] if x["item"] == "manifest of ."][0]["commands"]
    expect("probe: a left-out library a bound command names is built too", gen[1] == "lake build P Tests", str(gen))

    root = make("nodefault", {"lakefile.toml": 'name = "p"\n' + lib("P") + lib("Tests"), "P.lean": "", "Tests.lean": ""})
    rep = probe(root)
    gen = [x for x in rep["proposals"] if x["item"] == "manifest of ."][0]["commands"]
    expect("probe: with no default target at all every library is taken, and the build is told by name",
           rep["workspaces"][0]["roots"] == ["P", "Tests"] and gen[1] == "lake build P Tests" and "left out" not in render_probe(rep), str(gen))

    root = make("srcdir", {"lakefile.toml": 'name = "p"\nsrcDir = "src/"\n' + lib("P") + lib("Q", 'srcDir = "q"\n'), "src/P.lean": "", "src/q/Q.lean": "",
                           "up/lakefile.lean": 'package up where\n  srcDir := "."\nlean_lib U where\n  srcDir := "lean"\n', "up/lean/U.lean": ""})
    (root / "lakefile.toml").write_text((root / "lakefile.toml").read_text(encoding="utf-8") + '[[require]]\nname = "up"\npath = "up"\n', encoding="utf-8")
    quiet(do_init, root, ".")
    cfg = Config(root)
    expect("init: [packages] binds each root under the package's srcDir and the library's", packages(root) == {"P": "src", "Q": "src/q", "U": "up/lean"},
           str(packages(root)))
    (root / "src" / "P.lean").write_text("import U\n", encoding="utf-8")
    (root / "up" / "lean" / "U.lean").write_text("import P\n", encoding="utf-8")
    for m in cfg.manifests:
        m.write_text("", encoding="utf-8")
    _, out = quiet(do_check, cfg)
    expect("check: a root below its package is ranked by that package in the package order",
           "up/lean/U.lean imports P, against the package order up -> ." in out and "src/P.lean imports" not in out, out[-600:])
    root = make("srcdir-lean", {"lakefile.lean": 'package p where\n  srcDir := "src"\nlean_lib P\n', "src/P.lean": ""})
    quiet(do_init, root, ".")
    expect("init: a lakefile.lean's package srcDir is read", packages(root) == {"P": "src"}, str(packages(root)))

    root = make("text", {"lakefile.lean": '/- outer /- nested -/\nlean_lib Gone\n-/\n-- lean_lib Also\npackage «my-pkg»\n@[default_target]\n'
                                          'lean_lib «my-lib»\n@[default_target]\nlean_lib Many where\n  roots := #[`Many, `«two-b», `Many.Sub]\n',
                         "my-lib.lean": "", "Many.lean": "", "two-b.lean": ""})
    name, libs = lake_libs(root)
    expect("lakefile.lean: nested comments dropped, «quoted» names and roots read whole",
           name == "my-pkg" and [(x["name"], x["roots"]) for x in libs] == [("my-lib", ["my-lib"]), ("Many", ["Many", "two-b", "Many.Sub"])], str(libs))
    expect("lakefile.lean: a root with dots binds under its first part", list(lake_roots(root)[1]) == ["my-lib", "Many", "two-b"], str(lake_roots(root)[1]))

    root = make("bare", {"lakefile.toml": 'name = "p"\n[[require]]\nname = "inner"\npath = "inner"\n',
                         "inner/lakefile.toml": 'name = "inner"\n' + lib("P") + '[[require]]\nname = "twin"\npath = "twin"\n', "inner/P.lean": "",
                         "inner/twin/lakefile.toml": 'name = "twin"\n' + lib("P"), "inner/twin/P.lean": ""})
    text = render_probe(probe(root))
    expect("probe: the workspace's own package with no library is said to take no manifest",
           "the workspace's own package: no library, so no manifest" in text, text)
    _, out = quiet(do_init, root, ".")
    expect("init: a root two packages declare is bound once, and the other is said", packages(root) == {"P": "inner"}
           and "a second package declares it, at inner/twin/" in out, out)

    root = make("unrequired", {"lakefile.lean": '/-\nrequire example from "example"\n-/\npackage p\nlean_lib P\n', "P.lean": "",
                               "example/lakefile.toml": 'name = "example"\n' + lib("E"), "example/E.lean": ""})
    text = render_probe(probe(root))
    computed = make("computed", {"lakefile.lean": 'package p\nrequire example from (here ++ "/example")\nlean_lib P\n', "P.lean": "",
                                 "example/lakefile.toml": 'name = "example"\n' + lib("E"), "example/E.lean": ""})
    before = render_probe(probe(computed))
    (computed / "lake-manifest.json").write_text('{"version": "1.2.0", "packages": [{"type": "path", "name": "example", "dir": "./example"}, {"type": "git", "name": "x"}]}')
    expect("probe: a package whose path the lakefile computes is taken where lake-manifest.json records it, and is left out where nothing read does",
           "library E left out" in before and "library E left out" not in render_probe(probe(computed)), render_probe(probe(computed)))
    (computed / "lake-manifest.json").write_text('["not a manifest"]')
    expect("probe: a lake-manifest.json that is none of Lake's is passed over", "library E left out" in render_probe(probe(computed)))
    quiet(do_init, root, ".")
    cfg = Config(root)
    gen = [x for x in probe(root)["proposals"] if x["item"] == "manifest of ."][0]["commands"]
    expect("probe: a package under the workspace that it does not require is left out, since Lake cannot build it from there",
           "library E left out: no path the workspace is read to require leads to its package" in text and "package example at example/: no library taken, so no manifest" in text
           and packages(root) == {"P": "."} and gen[1] == "lake build P", f"{text} {gen}")

    # a requires b through m, and b requires c through n: m and n have no library; `..` / `x` is a path written in parts
    root = make("through", {"lakefile.lean": 'package p\nrequire a from "a"\nlean_lib P\n', "P.lean": "",
                            "a/lakefile.lean": 'package a\nrequire m\n  from ".." / "m"\nlean_lib A\n', "a/A.lean": "",
                            "m/lakefile.toml": 'name = "m"\n[[require]]\nname = "b"\npath = "../b"\n',
                            "b/lakefile.toml": 'name = "b"\n' + lib("B") + '[[require]]\nname = "n"\npath = "../n"\n', "b/B.lean": "",
                            "n/lakefile.toml": 'name = "n"\n[[require]]\nname = "c"\npath = "../c"\n',
                            "c/lakefile.toml": 'name = "c"\n' + lib("C"), "c/C.lean": ""})
    quiet(do_init, root, ".")
    cfg = Config(root)
    expect("init: the package order follows a requirement through a package with no library, which has no place in it",
           [d.relative_to(root).as_posix() for d in cfg.package_order] == ["c", "b", "a", "."], str(cfg.package_order))

    # umbrellas = true, the root under srcDir: a module the package declares as a library root of its own stands outside the umbrella
    root = make("umbrella-src", {"lakefile.toml": 'name = "p"\nsrcDir = "src"\n' + lib("P") + lib("Own", 'roots = ["P.Own"]\n'),
                                 "src/P.lean": "", "src/P/Own.lean": "", "src/P/Left.lean": ""})
    quiet(do_init, root, ".")
    (root / "formal.toml").write_text((root / "formal.toml").read_text(encoding="utf-8").replace("umbrellas = false", "umbrellas = true"), encoding="utf-8")
    (root / "scripts" / "decls.txt").write_text("# own roots: P\nmodule P 0\nmodule P.Left 0\nmodule P.Own 0\n", encoding="utf-8")
    _, out = quiet(do_check, Config(root))
    expect("check: with umbrellas = true, a root under srcDir reads its package's lakefile for the roots that stand outside",
           "P.lean does not import P.Left" in out and "does not import P.Own" not in out, out[-600:])

    # a root two libraries share is bound where the library of that very name has it, whichever is declared first
    root = make("shared", {"lakefile.toml": 'name = "p"\n' + lib("Tests", 'roots = ["P.Tests"]\nsrcDir = "t"\n') + lib("P"), "P.lean": "", "t/P.lean": ""})
    expect("probe: a library rooted at `P` binds it before one rooted at `P.Tests`", lake_roots(root)[1] == {"P": "."}, str(lake_roots(root)[1]))

    # a directory of one package that package_order names, with no lakefile of its own, keeps its own rank
    root = make("ordered-dirs", {"ws/lakefile.toml": 'name = "p"\n', "ws/low/Low.lean": "import Top\n", "ws/Top.lean": "",
                                 "scripts/decls.txt": "# own roots: Low Top\nmodule Low 0\nmodule Top 0\n",
                                 "formal.toml": '[workspace]\ndir = "ws"\npackage_order = ["low", "."]\n[manifest]\nfiles = ["scripts/decls.txt"]\n'
                                                '[packages]\nLow = "low"\nTop = "."\n'})
    _, out = quiet(do_check, Config(root))
    expect("check: a directory package_order names ranks its root, with no lakefile of its own", "low/Low.lean imports Top, against the package order" in out, out[-600:])

    root = make("whole", {"lakefile.toml": 'name = "p"\n' + lib("P"), "P.lean": "", "AGENTS.md": "# every session's\n", "papers/a.md": ""})
    _, out = quiet(do_init, root, "./")
    text = (root / "formal.toml").read_text(encoding="utf-8")
    cfg = Config(root)
    four = ('instructions = "PROVER.md"', 'scan = ["**/*.lean"]', 'ship = ["."]', 'exclude = ["PROVER.md", "formal.toml"]')
    expect("init at the root: PROVER.md for the prover's rules, paths with no ./, formal.toml left out of what ships",
           all(f"\n{ln}" in text for ln in four) and 'dir = "."' in text and '"./' not in text, text)
    expect("init at the root says what it chose, and makes the manifests' directory",
           "instructions is PROVER.md, a file of its own" in out and "exclude names formal.toml too" in out
           and "The prover workspace is the project root" in out and (root / "scripts").is_dir(), out)
    draft = "<prompt session=fresh>\nT\nRead papers/a.md.\nRefute first: n = 1.\nCommissioned: `foo`.\n</prompt>\n"
    expect("handoffcheck in a root workspace takes a path from the root as it is",
           not any("root-relative path" in x for x in check_handoff(draft, cfg)[0]), str(check_handoff(draft, cfg)[0]))
    git_ = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
    if shutil.which("git") and git_("init", "-q").returncode == 0:
        (root / "formal.toml").write_text(text.replace("sanctioned = []\n", 'sanctioned = []\n[[register.class]]\nname = "v"\npatterns = [\'\\bsecretword\\b\']\n'), encoding="utf-8")
        git_("add", "-A")
        code, out = quiet(do_register, Config(root))
        expect("register at the root passes over formal.toml, whose patterns match their own text", code == 0, out[-300:])


def resolve_scenarios(root, expect):
    """`formal rows` and `formal resolve` over the fixture project: the targets of both shapes, a name in the wrong
    module, a private declaration, the protocol's answers, and the exit codes."""
    run = lambda *args, stdin=None, cwd=None: subprocess.run([sys.executable, __file__, "--root", str(cwd or root), *args], input=stdin,
                                                             capture_output=True, text=True)
    manifest = root / "scripts" / "decls.txt"
    cfg = Config(root)
    ix = name_index(rows(cfg))
    rt = lambda t, **kw: resolve_target(cfg, ix, t, **kw)
    expect("resolve: a declaration of its module, bare or qualified, and a module, resolve",
           rt("Lib/A.lean#kb_le") is None and rt("Lib/A.lean#Lib.A.KB") is None and rt("Lib/A.lean") is None and rt("Lib/B.lean#Cond") is None)
    expect("resolve: a name the manifest lacks, and a name of another module, are told apart",
           "is not in the manifest" in rt("Lib/A.lean#nope") and "is not declared in Lib.A, the module of Lib/A.lean" in rt("Lib/A.lean#Cond"), str(rt("Lib/A.lean#Cond")))
    expect("resolve: a path that is no file of the package, and a file that is no manifest module, are refused",
           "Lib/Zed.lean is not a file under ws/" in rt("Lib/Zed.lean#x") and "Lib/Zed.lean is not a file under ws/" in rt("Lib/Zed.lean"))
    expect("resolve: a path written from the project's root is answered with the workspace-relative one, its declaration kept",
           rt("ws/Lib/A.lean#kb_le") == "ws/Lib/A.lean is not a file under ws/: a path is relative to the workspace ws/, did you mean Lib/A.lean#kb_le?"
           and rt("ws/Lib/A.lean") == "ws/Lib/A.lean is not a file under ws/: a path is relative to the workspace ws/, did you mean Lib/A.lean?",
           str((rt("ws/Lib/A.lean#kb_le"), rt("ws/Lib/A.lean"))))
    expect("resolve: a path from the root whose remainder is no file keeps the plain message",
           rt("ws/Lib/Zed.lean#x") == "ws/Lib/Zed.lean is not a file under ws/")
    (root / "ws" / "Lib" / "D.lean").write_text("namespace Lib.D\nend Lib.D\n")
    expect("resolve: a module with no `module` row is not a manifest module", rt("Lib/D.lean") == "module Lib.D is not in the manifest")
    expect("resolve: a hypothesis, an instance and a uses row name no declaration",
           "is not in the manifest" in rt("Lib/A.lean#DecidableEq"))
    expect("resolve: a name alone resolves for the hand, a name with no path in the module scope; the flow's shape takes a path",
           rt("kb_le") is None and "is not in the manifest" in rt("nope") and rt("kb_le", bare=False).startswith("formal takes a declaration (Path.lean#name)")
           and rt("papers/x.md#FV-1", bare=False).startswith("formal takes") and rt("papers/x.md#FV-1").startswith("formal takes"))
    manifest.write_text(FIXTURE_MANIFEST + "private Lib.B Lib.B.helper_lemma\nprivate Lib.C Lib.C.KB\nfield Lib.B Lib.B.Cond.x\n", encoding="utf-8")
    ix = name_index(rows(cfg))
    expect("resolve: a private declaration resolves, and fails under public; a name public somewhere else has a public reading",
           rt("Lib/B.lean#helper_lemma") is None and rt("helper_lemma") is None
           and rt("Lib/B.lean#helper_lemma", public=True) == "`helper_lemma` resolves only to a private declaration"
           and rt("helper_lemma", public=True) is not None and rt("KB", public=True) is None and rt("Lib/B.lean#x", public=True) is None,
           str((rt("Lib/B.lean#helper_lemma", public=True), rt("KB", public=True))))
    out = run("resolve", "Lib/A.lean#kb_le", "Lib/B.lean")
    expect("resolve: every target resolving is exit 0 and the count", out.returncode == 0 and out.stdout.strip() == "formal resolve: 2 target(s) resolve", out.stdout + out.stderr)
    out = run("resolve", "Lib/A.lean#kb_le", "Lib/A.lean#nope")
    expect("resolve: a target that does not is a line with its why, the count, exit 1",
           out.returncode == 1 and out.stdout.splitlines() == ["Lib/A.lean#nope: `nope` is not in the manifest", "formal resolve: 1 of 2 target(s) do not resolve"], out.stdout + out.stderr)
    out = run("resolve", "-", stdin="helper_lemma\n\nKB\n")
    expect("resolve -: the targets from the standard input, one a line", out.returncode == 0 and "2 target(s) resolve" in out.stdout, out.stdout + out.stderr)
    out = run("resolve", "--public", "-", stdin="helper_lemma\nKB\n")
    expect("resolve --public: a private declaration is exit 1", out.returncode == 1 and "helper_lemma: `helper_lemma` resolves only to a private declaration" in out.stdout, out.stdout)
    kept = manifest.read_text(encoding="utf-8")
    manifest.write_text(kept + "module Lib.Code 1\nLib.Code Lib.Host.thing\n", encoding="utf-8")
    out = run("resolve", "Code.thing", "Lib/A.lean#A.kb_le")
    expect("resolve: Module.name, the module's last component and a declaration of it whatever namespace, resolves, bare or by a path",
           out.returncode == 0 and out.stdout.strip() == "formal resolve: 2 target(s) resolve", out.stdout + out.stderr)
    out = run("resolve", "Code.nothing", "Lib/A.lean#Code.thing")
    expect("resolve: Module.name where the module has no such name, or in the wrong module's scope, fails",
           out.returncode == 1 and out.stdout.splitlines() == ["Code.nothing: `Code.nothing` is not in the manifest",
                                                               "Lib/A.lean#Code.thing: `Code.thing` is not declared in Lib.A, the module of Lib/A.lean",
                                                               "formal resolve: 2 of 2 target(s) do not resolve"], out.stdout + out.stderr)
    out = run("resolve", "--json", "KB", "Code.thing", "helper_lemma", "Lib/B.lean", "nope", "Lib/A.lean#kb_le")
    try:
        doc_json = json.loads(out.stdout)
    except ValueError:
        doc_json = {"targets": []}
    by = {t["target"]: t for t in doc_json["targets"]}
    expect("resolve --json: an object for each target in order, with its readings in no module's scope, public and private, and ok; exit 1 where one fails",
           out.returncode == 1 and doc_json.get("ok") is False and list(by) == ["KB", "Code.thing", "helper_lemma", "Lib/B.lean", "nope", "Lib/A.lean#kb_le"]
           and by["KB"] == {"target": "KB", "readings": ["Lib.A.KB", "Lib.C.KB"], "ok": True}
           and by["Code.thing"]["readings"] == ["Lib.Host.thing"] and by["helper_lemma"]["readings"] == ["Lib.B.helper_lemma"] and by["helper_lemma"]["ok"]
           and by["Lib/B.lean"] == {"target": "Lib/B.lean", "readings": [], "ok": True}
           and by["nope"] == {"target": "nope", "readings": [], "ok": False, "why": "`nope` is not in the manifest"}
           and by["Lib/A.lean#kb_le"]["readings"] == ["Lib.A.kb_le"], out.stdout + out.stderr)
    out = run("resolve", "--json", "--public", "helper_lemma", "KB")
    expect("resolve --json --public: a private-only name is not ok, its readings still given, exit 1",
           out.returncode == 1 and [(t["ok"], t["readings"]) for t in json.loads(out.stdout)["targets"]] == [(False, ["Lib.B.helper_lemma"]), (True, ["Lib.A.KB", "Lib.C.KB"])], out.stdout)
    out = run("resolve", "--json", "kb_le")
    expect("resolve --json: every target resolving is exit 0", out.returncode == 0 and json.loads(out.stdout)["ok"] is True, out.stdout)
    out = run("resolve", "--protocol", "--json", stdin="{}")
    expect("resolve --protocol --json: refused, exit 2", out.returncode == 2 and "COULD NOT CHECK" in out.stderr, out.stdout + out.stderr)
    manifest.write_text(kept, encoding="utf-8")
    out = run("resolve")
    expect("resolve: no target is exit 2, could not run", out.returncode == 2 and "COULD NOT CHECK" in out.stdout, out.stdout)
    with tempfile.TemporaryDirectory() as t2:
        out = run("resolve", "kb_le", cwd=t2)
        expect("resolve: no formal.toml is exit 2, could not run", out.returncode == 2 and "no formal.toml" in out.stdout, out.stdout)
        out = run("resolve", "--protocol", stdin='{"protocol": 1, "form": "formal", "items": []}', cwd=t2)
        expect("resolve --protocol: no formal.toml is exit 2, nothing on the standard output, the reason on the standard error",
               out.returncode == 2 and out.stdout == "" and "no formal.toml" in out.stderr, out.stdout + out.stderr)
    manifest.rename(root / "scripts" / "decls.gone")
    out = run("resolve", "kb_le")
    expect("resolve: a manifest that is missing is exit 2 with the generate command", out.returncode == 2 and "missing" in out.stdout and "regenerate" in out.stdout, out.stdout)
    request = json.dumps({"protocol": RESOLVER_PROTOCOL, "form": "formal", "items": ["Lib/A.lean#kb_le", "Lib/A.lean"]})
    out = run("resolve", "--protocol", stdin=request)
    ans = json.loads(out.stdout)
    expect("resolve --protocol: a missing manifest leaves every item unchecked, with the generate command, exit 0",
           out.returncode == 0 and ans["protocol"] == RESOLVER_PROTOCOL and set(ans["items"]) == {"Lib/A.lean#kb_le", "Lib/A.lean"}
           and all("regenerate" in v["unchecked"] for v in ans["items"].values()), out.stdout)
    (root / "scripts" / "decls.gone").rename(manifest)
    manifest.write_text(FIXTURE_MANIFEST + "private Lib.B Lib.B.helper_lemma\n", encoding="utf-8")
    items = ["Lib/A.lean#kb_le", "Lib/A.lean#nope", "Lib/A.lean", "Lib/Zed.lean", "kb_le", "Lib/B.lean#helper_lemma"]
    out = run("resolve", "--protocol", stdin=json.dumps({"protocol": RESOLVER_PROTOCOL, "form": "formal", "items": items}))
    ans = json.loads(out.stdout)
    expect("resolve --protocol: one key of items for each target asked, ok or not with its why, exit 0 whatever the items say, a private name resolving",
           out.returncode == 0 and ans["protocol"] == RESOLVER_PROTOCOL and list(ans["items"]) == items
           and ans["items"]["Lib/A.lean#kb_le"] == {"ok": True} and ans["items"]["Lib/A.lean"] == {"ok": True}
           and ans["items"]["Lib/B.lean#helper_lemma"] == {"ok": True}
           and ans["items"]["Lib/A.lean#nope"] == {"ok": False, "why": "`nope` is not in the manifest"}
           and "not a file" in ans["items"]["Lib/Zed.lean"]["why"] and ans["items"]["kb_le"]["why"].startswith("formal takes"), out.stdout)
    out = run("resolve", "--protocol", stdin=json.dumps({"protocol": RESOLVER_PROTOCOL + 1, "form": "formal", "items": ["Lib/A.lean"]}))
    expect("resolve --protocol: a request in another protocol is answered in this one's number with no item, exit 0",
           out.returncode == 0 and json.loads(out.stdout) == {"protocol": RESOLVER_PROTOCOL, "items": {}}, out.stdout)
    out = run("resolve", "--protocol", stdin=json.dumps({"protocol": RESOLVER_PROTOCOL, "form": "benchmark", "items": ["x"]}))
    expect("resolve --protocol: a form but formal is left unchecked", out.returncode == 0 and "unchecked" in json.loads(out.stdout)["items"]["x"], out.stdout)
    out = run("resolve", "--protocol", stdin="not json")
    expect("resolve --protocol: a request that is no JSON is exit 2, the reason on the standard error", out.returncode == 2 and out.stdout == "" and "COULD NOT CHECK" in out.stderr, out.stderr)
    manifest.write_text(FIXTURE_MANIFEST + "bogus row here now\n", encoding="utf-8")
    out = run("resolve", "--protocol", stdin=request)
    expect("resolve --protocol: a row matching no kind is exit 2, nothing absorbed", out.returncode == 2 and out.stdout == "" and "matches no known row kind" in out.stderr, out.stdout + out.stderr)
    out = run("rows", "--json")
    expect("rows --json: a row matching no kind is exit 1 with its file and line, and no JSON",
           out.returncode == 1 and out.stdout.strip().startswith(f"formal rows: scripts/decls.txt:{FIXTURE_MANIFEST.count(chr(10)) + 1} matches no known row kind") and "{" not in out.stdout.split("matches", 1)[0], out.stdout)
    manifest.write_text(FIXTURE_MANIFEST + "private Lib.B Lib.B.helper_lemma\naxiom Lib.A Lib.A.KB\n", encoding="utf-8")
    out = run("rows", "--json")
    doc = json.loads(out.stdout)
    by_kind = {}
    for r in doc["rows"]:
        by_kind.setdefault(r["kind"], r)
    expect("rows --json: the schema number and every row in the manifest's order, with kind, file, line and module",
           out.returncode == 0 and doc["schema"] == ROWS_SCHEMA and len(doc["rows"]) == 16
           and doc["rows"][0] == {"kind": "module", "file": "scripts/decls.txt", "line": 4, "module": "Lib", "count": 0}
           and [r["line"] for r in doc["rows"]] == sorted(r["line"] for r in doc["rows"]), out.stdout[:300])
    expect("rows --json: each kind's own fields under the grammar's names",
           by_kind["decl"]["name"] == "Lib.A.KB" and by_kind["private"]["name"] == "Lib.B.helper_lemma"
           and (by_kind["hypothesis"]["theorem"], by_kind["hypothesis"]["condition"]) == ("Lib.A.kb_le", "Lib.B.Cond")
           and (by_kind["instance"]["theorem"], by_kind["instance"]["class"]) == ("Lib.A.kb_le", "DecidableEq")
           and (by_kind["uses"]["decl"], by_kind["uses"]["const"]) == ("Lib.A.kb_le", "Lib.A.KB") and by_kind["module"]["count"] == 0
           and by_kind["axiom"]["name"] == "Lib.A.KB" and by_kind["axiom"]["module"] == "Lib.A" and "count" not in by_kind["axiom"], str(by_kind))
    out = run("rows")
    expect("rows: each manifest's count per kind", out.returncode == 0 and "scripts/decls.txt: axiom 1, decl 6, hypothesis 1, instance 1, module 4, private 1, uses 2" in out.stdout, out.stdout)
    manifest.write_text(FIXTURE_MANIFEST, encoding="utf-8")


def pages_scenarios(root, expect):
    """`formal pages`, `modules`, `decl` and `check --json` over the fixture project: each answer held, each refusal proved on a
    planted case, and the plain text the same as the JSON says."""
    run = lambda *args, cwd=None: subprocess.run([sys.executable, __file__, "--root", str(cwd or root), *args], capture_output=True, text=True)
    manifest = root / "scripts" / "decls.txt"
    kept = manifest.read_text(encoding="utf-8")
    manifest.write_text(kept.replace("module Lib.B 2", "module Lib.B 3") + "private Lib.B Lib.B.helper_lemma\nfield Lib.B Lib.B.Cond.x\n"
                        "field Lib.C Lib.C.Z\nfield Lib.A Lib.A.Z\naxiom Lib.A Lib.A.KB\ninstance Lib.A Lib.A.kb_le Fintype\nuses Lib.B Lib.B.s Lib.A.KB\nuses Lib.B Lib.B.helper_lemma Lib.B.s\n",
                        encoding="utf-8")
    out = run("--json", "pages")
    man = json.loads(out.stdout)["pages"] if out.returncode == 0 else {}
    expect("pages: the manifest of the component `formal`, in the workspace `Formal`, mounted and homed at /formal, no card",
           out.returncode == 0 and json.loads(out.stdout)["ok"] is True and man.get("component") == "formal" and man["protocol"] == 1
           and man["title"] == "Formal" and man["workspace"] == "Formal" and man["mount"] == "/formal" and man["home"] == "/formal"
           and "card" not in man and [n["label"] for n in man["nav"]] == ["Modules", "Check"], out.stdout[:300])
    expect("pages: the four routes, each a read the dashboard passes `--json` before",
           [(r["path"], r["view"], r["run"]) for r in man["routes"]]
           == [("/formal", "list", ["modules"]), ("/formal/check", "check", ["check"]), ("/formal/m/{module}", "list", ["modules", "{module}"]),
               ("/formal/d/{name}", "record", ["decl", "{name}"])] and man["routes"][0]["params"] == ["grep"])
    link = re.compile(man["links"][0]["pattern"])
    expect("pages: one link pattern, `formal:PATH#NAME` to /formal/d/NAME, a trailing full stop left out of the name",
           len(man["links"]) == 1 and man["links"][0]["path"] == "/formal/d/{2}"
           and link.search("see formal:Lib/A.lean#Lib.A.kb_le.").groups() == ("Lib/A.lean", "Lib.A.kb_le")
           and link.search("formal:Lib/A.lean#«a.b».c, and").group(2) == "«a.b».c", str(man["links"]))
    expect("pages: no formal.toml is no manifest to refuse, the manifest is the same from anywhere",
           run("--json", "pages", cwd=root / "ws").stdout == out.stdout)
    out = run("--json", "modules")
    mods = json.loads(out.stdout)
    expect("modules --json: a record a module with its package, counted declarations, and public, private and axiom rows, in the manifest's order",
           out.returncode == 0 and mods["ok"] is True and mods["total"] == 4
           and mods["records"] == [{"module": "Lib", "package": "Lib", "declarations": 0, "public": 0, "private": 0, "axioms": 0},
                                   {"module": "Lib.A", "package": "Lib", "declarations": 3, "public": 3, "private": 0, "axioms": 1},
                                   {"module": "Lib.B", "package": "Lib", "declarations": 3, "public": 2, "private": 1, "axioms": 0},
                                   {"module": "Lib.C", "package": "Lib", "declarations": 1, "public": 1, "private": 0, "axioms": 0}], out.stdout)
    out = run("--json", "modules", "--grep", "c")
    expect("modules --grep: a word of the module's name narrows, in any case; two words both; none leaves no record",
           [m["module"] for m in json.loads(out.stdout)["records"]] == ["Lib.C"]
           and [m["module"] for m in json.loads(run("--json", "modules", "--grep", "LIB a").stdout)["records"]] == ["Lib.A"]
           and json.loads(run("--json", "modules", "--grep", "zzz").stdout)["records"] == [], out.stdout)
    out = run("modules")
    expect("modules: the plain text names each module with its counts, then the count of modules",
           out.returncode == 0 and "Lib.B  package Lib: 3 declaration(s), 2 public, 1 private, 0 axiom(s)" in out.stdout
           and out.stdout.splitlines()[-1] == "formal modules: 4 module(s)", out.stdout)
    out = run("--json", "modules", "Lib.B")
    recs = json.loads(out.stdout)["records"]
    expect("modules MODULE --json: a record a declaration of the module with its kind and axiom flag, the field and the private one among them",
           out.returncode == 0 and [(d["name"], d["kind"], d["axiom"]) for d in recs]
           == [("Lib.B.Cond", "public", False), ("Lib.B.s", "public", False), ("Lib.B.helper_lemma", "private", False), ("Lib.B.Cond.x", "field", False)]
           and json.loads(run("--json", "modules", "Lib.A").stdout)["records"][0]["axiom"] is True, out.stdout)
    out = run("modules", "Lib.B")
    expect("modules MODULE: the plain text lists each declaration with its kind and `(axiom)` where it is one",
           out.returncode == 0 and "private  Lib.B.helper_lemma" in out.stdout and "(axiom)" in run("modules", "Lib.A").stdout
           and out.stdout.splitlines()[-1] == "formal modules: 4 declaration(s) in Lib.B", out.stdout)
    out = run("--json", "modules", "Lib.Nope")
    expect("modules MODULE: a module the manifests lack is `ok` false, exit 1, the words the dashboard shows as a 404",
           out.returncode == 1 and json.loads(out.stdout)["ok"] is False and "not found" in json.loads(out.stdout)["problems"][0]["msg"], out.stdout)
    out = run("--json", "decl", "Lib.A.kb_le")
    d = json.loads(out.stdout)
    rec = d["records"][0]
    expect("decl --json: the declaration's name, module, file, kind, axiom, named conditions and instance classes",
           out.returncode == 0 and d["ok"] is True and rec == {"name": "Lib.A.kb_le", "module": "Lib.A", "file": "ws/Lib/A.lean", "kind": "public",
                                                              "axiom": False, "conditions": ["Lib.B.Cond"], "instances": ["DecidableEq", "Fintype"]}, out.stdout)
    expect("decl --json: `uses` and `used_by` are refs items with an id the link pattern reads, a title and the type `declaration`",
           [(i["id"], i["title"], i["type"]) for i in d["uses"]]
           == [("formal:Lib/A.lean#Lib.A.KB", "Lib.A.KB", "declaration"), ("formal:Lib/B.lean#Lib.B.Cond", "Lib.B.Cond", "declaration")]
           and all(run("resolve", i["id"][len("formal:"):]).returncode == 0 for i in d["uses"])
           and d["used_by"] == [] and all(link.fullmatch(i["id"]) for i in d["uses"]), out.stdout)
    d2 = json.loads(run("--json", "decl", "Lib.B.s").stdout)
    expect("decl --json: a declaration used by another has it under `used_by`, and what it uses under `uses`",
           [i["title"] for i in d2["used_by"]] == ["Lib.B.helper_lemma"] and [i["title"] for i in d2["uses"]] == ["Lib.A.KB"], str(d2))
    d3 = json.loads(run("--json", "decl", "helper_lemma").stdout)
    expect("decl --json: a name that one declaration carries by its last component is that declaration, its kind private",
           d3["ok"] and d3["records"][0]["name"] == "Lib.B.helper_lemma" and d3["records"][0]["kind"] == "private", str(d3))
    out = run("--json", "decl", "KB")
    d4 = json.loads(out.stdout)
    expect("decl --json: a name several declarations carry answers each as `formal resolve --json` reads it, and no one record",
           out.returncode == 0 and d4["ok"] and d4["ambiguous"]
           and d4["target"] == "KB" and d4["readings"] == ["Lib.A.KB", "Lib.C.KB"] and [i["title"] for i in d4["candidates"]] == ["Lib.A.KB", "Lib.C.KB"]
           and d4["records"] == [{"name": "KB"}] and d4["uses"] == [] and d4["used_by"] == []
           and json.loads(run("resolve", "--json", "KB").stdout)["targets"][0]["readings"] == d4["readings"], out.stdout)
    d5 = json.loads(run("--json", "decl", "Z").stdout)
    expect("decl --json: the readings are sorted as `formal resolve --json` sorts them, the candidates in the manifest's order",
           d5["readings"] == ["Lib.A.Z", "Lib.C.Z"] and [i["title"] for i in d5["candidates"]] == ["Lib.C.Z", "Lib.A.Z"]
           and json.loads(run("resolve", "--json", "Z").stdout)["targets"][0]["readings"] == d5["readings"], str(d5))
    out = run("--json", "decl", "Lib.A.nope")
    expect("decl --json: a name no declaration carries is `ok` false and exit 1, its words the 404's",
           out.returncode == 1 and json.loads(out.stdout)["ok"] is False and "not found" in json.loads(out.stdout)["problems"][0]["msg"], out.stdout)
    out = run("decl", "Lib.A.kb_le")
    expect("decl: the plain text says the same as the record",
           out.returncode == 0 and "  file ws/Lib/A.lean\n  kind public\n  axiom no\n  named conditions: Lib.B.Cond\n  instance classes: DecidableEq, Fintype" in out.stdout
           and "  uses: Lib.A.KB, Lib.B.Cond\n  used by: none" in out.stdout and run("decl", "Lib.A.nope").returncode == 1
           and run("decl", "KB").stdout.startswith("KB is carried by 2 declarations:"), out.stdout)
    stray = root / "ws" / "Lib" / "D.lean"  # a module an earlier scenario left in the tree and no manifest lists
    stray_text = stray.read_text(encoding="utf-8") if stray.is_file() else None
    stray.unlink(missing_ok=True)
    out = run("--json", "check")
    chk = json.loads(out.stdout)
    expect("check --json: ok, `problems` (a `msg` each), `warnings` and `coverage`, the exit code a clean check's 0, and the plain line unchanged",
           out.returncode == 0 and chk["ok"] is True and chk["problems"] == [] and chk["warnings"] == []
           and chk["coverage"]["manifests"] == ["scripts/decls.txt"] and chk["coverage"]["rows"]["decl"] == 6 and chk["coverage"]["packages"] == ["Lib"]
           and run("check", "--json").stdout == out.stdout and run("check").stdout.startswith("formal check: 0 problem(s); manifests scripts/decls.txt (")
           and "the tree is read for its modules and imports, never built" in run("check").stdout, out.stdout)
    (root / "ws" / "Lib" / "Z.lean").write_text("namespace Lib.Z\nend Lib.Z\n")
    out = run("--json", "check")
    chk = json.loads(out.stdout)
    expect("check --json: a planted problem (a module of the tree the manifests lack) is in `problems`, `ok` false, exit 1 as the plain check's",
           out.returncode == 1 and chk["ok"] is False and any("Lib.Z" in p["msg"] for p in chk["problems"]) and run("check").returncode == 1, out.stdout)
    (root / "ws" / "Lib" / "Z.lean").unlink()
    if stray_text is not None:
        stray.write_text(stray_text, encoding="utf-8")
    manifest.write_text(kept + "bogus row here now\n", encoding="utf-8")
    out = run("--json", "modules")
    expect("modules and decl: a row matching no kind is `ok` false and exit 1 with its place, nothing absorbed",
           out.returncode == 1 and json.loads(out.stdout)["ok"] is False and "matches no known row kind" in json.loads(out.stdout)["problems"][0]["msg"]
           and run("decl", "KB").returncode == 1, out.stdout)
    manifest.rename(root / "scripts" / "decls.gone")
    out = run("--json", "modules")
    expect("modules and decl: a manifest that is missing is `ok` false and exit 2, the generate command in the reason",
           out.returncode == 2 and json.loads(out.stdout)["ok"] is False and "regenerate" in json.loads(out.stdout)["problems"][0]["msg"]
           and run("--json", "decl", "KB").returncode == 2 and run("modules").returncode == 2, out.stdout)
    (root / "scripts" / "decls.gone").rename(manifest)
    with tempfile.TemporaryDirectory() as t2:
        out = run("--json", "modules", cwd=t2)
        expect("modules: no formal.toml is `ok` false and exit 2 under --json, as the other commands' could-not-run",
               out.returncode == 2 and json.loads(out.stdout)["ok"] is False and "no formal.toml" in json.loads(out.stdout)["problems"][0]["msg"], out.stdout)
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}
    for args in (("--json", "pages"), ("--json", "modules"), ("--json", "modules", "Lib.A"), ("--json", "decl", "Lib.A.kb_le"), ("--json", "check")):
        run(*args)
    expect("the pages' commands write nothing: no file of the project changed or appeared",
           before == {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts})
    manifest.write_text(kept, encoding="utf-8")


def selftest_run():
    """The cases below, the latest release never asked of the network, here or in a probe they run, and Claude
    Code's install record read under CLAUDE_CONFIG_DIR, an empty directory unless a case writes one: the
    machine's own is never read here."""
    saved = {k: os.environ.get(k) for k in ("CLAUDE_CONFIG_DIR", "RESEARCH_KIT_OFFLINE")}
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CLAUDE_CONFIG_DIR"] = str(Path(tmp) / "claude")
        os.environ["RESEARCH_KIT_OFFLINE"] = "1"
        try:
            return selftest_cases()
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


FIXTURE_V = """namespace Lib.V
variable (n : Nat)

theorem first : n = n := rfl

variable (m : Nat)

theorem middle : m = m := rfl

section
variable (k : Nat)

def deep (j : Nat) : Nat := j

theorem last : deep k + m = k + m := rfl
end
"""

FIXTURE_V_MANIFEST = """# uses rows: 1
module Lib.V 4
Lib.V Lib.V.deep
Lib.V Lib.V.first
Lib.V Lib.V.last
Lib.V Lib.V.middle
uses Lib.V Lib.V.last Lib.V.deep
"""


def scope_scenarios(expect):
    """A read-back packet prints every scope line a block stands under: the first block of a file those above it, a later
    one the ones after the last shown, each line once."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        quiet(do_init, root, "ws")
        (root / "formal.toml").write_text((root / "formal.toml").read_text().replace('# Lib = "."', 'Lib = "."'))
        (root / "ws" / "Lib").mkdir(parents=True)
        (root / "ws" / "Lib" / "V.lean").write_text(FIXTURE_V)
        (root / "scripts").mkdir(exist_ok=True)
        (root / "scripts" / "decls.txt").write_text(FIXTURE_V_MANIFEST)

        def packet(*targets):
            reader = Reader(Config(root))
            return render(*reader.build(list(targets), 2), 2)

        later = "Scope lines preceding it in `ws/Lib/V.lean`, after line {}, where the ones shown above stop:\n\n```lean\n"
        text = packet("Lib.V.first", "Lib.V.last")
        expect("readback: a later declaration of a file is preceded by the scope lines between the ones shown and its own",
               later.format(2) + "-- line 6\nvariable (m : Nat)\n-- line 10\nsection\n-- line 11\nvariable (k : Nat)\n```" in text
               and text.count("variable (n : Nat)") == 1, text)
        text = packet("Lib.V.last", "Lib.V.first")
        expect("readback: the other order shows them all with the first block, none twice",
               all(text.count(f"variable ({v} : Nat)") == 1 for v in "nmk") and "after line" not in text and "in file order" in text, text)
        text = packet("Lib.V.first", "Lib.V.middle", "Lib.V.last", "Lib.V.first")
        expect("readback: three of a file each add only their own, and a name given twice is one block",
               later.format(2) + "-- line 6\nvariable (m : Nat)\n```" in text and later.format(6) + "-- line 10\nsection" in text
               and text.count("### `Lib.V.first`") == 1, text)
        text = packet("Lib.V.first", "Lib.V.middle", "Lib.V.last")
        expect("readback: a definition pulled in by depth is shown under the scope lines already printed",
               "### `Lib.V.deep`" in text and text.count("variable (k : Nat)") == 1 and text.count("Scope lines") == 3, text)
        text = packet("Lib.V.last")
        expect("readback: one declaration is shown as before, and the header says each line of a file stands once",
               text.count("Scope lines preceding it in `ws/Lib/V.lean`, in file order") == 1 and "each line of\na file once" in text, text)


FIXTURE_P = """namespace Lib.P

structure Base where
  size : Nat

structure Learner extends Base where
  missCount : Nat
  step : Nat → Nat

def Learner.Reaches (L : Learner) (n : Nat) : Prop := L.step n = L.size

def Good (L : Learner) : Prop := L.missCount ≤ L.size

def card (n : Nat) : Nat := n

def classify : Nat → Nat
  | 0 => card 0
  | _ + 1 => 1

private def hidden (L : Learner) : Nat := L.missCount

instance : Inhabited Learner := ⟨{ size := 0, missCount := 0, step := id }⟩

theorem bound (L : Learner) (h : Good L) (n : Nat) : L.missCount ≤ L.size + n.succ := by
  have := h
  unfold Good at this
  omega

theorem reaches (L : Learner) (h : L.Reaches 3) : L.step 3 = L.toBase.size := h

theorem sees_hidden (L : Learner) : hidden L = L.missCount := rfl

structure Conf where
  k : Nat := card 3
  name : Nat := (classify 1)

def viaMatch (x : Option Nat) : Nat :=
  match x with
  | some y => classify y
  | none => card 7

def Learner.next (L : Learner) : Learner := { L with missCount := L.missCount + 1 }

def dflt : Learner := default

theorem dot (L : Learner) : L.next.missCount = L.missCount + 1 := rfl

end Lib.P
"""


# the manifest `DeclManifest.lean` wrote for this file, in a real Lean 4.35 package (names changed from `Scratch` to `Lib`)
FIXTURE_P_MANIFEST = """# generated by DeclManifest.lean (a real run)
# own roots: Lib
# uses rows: 26
module Lib.P 16
Lib.P Lib.P.Base
Lib.P Lib.P.Conf
Lib.P Lib.P.Good
Lib.P Lib.P.Learner
Lib.P Lib.P.Learner.Reaches
Lib.P Lib.P.Learner.next
Lib.P Lib.P.bound
Lib.P Lib.P.card
Lib.P Lib.P.classify
Lib.P Lib.P.dflt
Lib.P Lib.P.dot
Lib.P Lib.P.instInhabitedLearner
Lib.P Lib.P.reaches
Lib.P Lib.P.sees_hidden
Lib.P Lib.P.viaMatch
field Lib.P Lib.P.Base.size
field Lib.P Lib.P.Conf.k
field Lib.P Lib.P.Conf.name
field Lib.P Lib.P.Learner.missCount
field Lib.P Lib.P.Learner.step
field Lib.P Lib.P.Learner.toBase
private Lib.P Lib.P.hidden
hypothesis Lib.P Lib.P.bound Lib.P.Good
hypothesis Lib.P Lib.P.reaches Lib.P.Learner.Reaches
uses Lib.P Lib.P.Conf Lib.P.card
uses Lib.P Lib.P.Conf Lib.P.classify
uses Lib.P Lib.P.Good Lib.P.Base
uses Lib.P Lib.P.Good Lib.P.Learner
uses Lib.P Lib.P.Learner Lib.P.Base
uses Lib.P Lib.P.Learner.Reaches Lib.P.Base
uses Lib.P Lib.P.Learner.Reaches Lib.P.Learner
uses Lib.P Lib.P.Learner.next Lib.P.Learner
uses Lib.P Lib.P.bound Lib.P.Base
uses Lib.P Lib.P.bound Lib.P.Good
uses Lib.P Lib.P.bound Lib.P.Learner
uses Lib.P Lib.P.classify Lib.P.card
uses Lib.P Lib.P.dflt Lib.P.Learner
uses Lib.P Lib.P.dflt Lib.P.instInhabitedLearner
uses Lib.P Lib.P.dot Lib.P.Learner
uses Lib.P Lib.P.dot Lib.P.Learner.next
uses Lib.P Lib.P.hidden Lib.P.Learner
uses Lib.P Lib.P.instInhabitedLearner Lib.P.Base
uses Lib.P Lib.P.instInhabitedLearner Lib.P.Learner
uses Lib.P Lib.P.reaches Lib.P.Base
uses Lib.P Lib.P.reaches Lib.P.Learner
uses Lib.P Lib.P.reaches Lib.P.Learner.Reaches
uses Lib.P Lib.P.sees_hidden Lib.P.Learner
uses Lib.P Lib.P.sees_hidden Lib.P.hidden
uses Lib.P Lib.P.viaMatch Lib.P.card
uses Lib.P Lib.P.viaMatch Lib.P.classify
"""


# a module of helpers declared under a `where` clause (at column 0, then indented) and by a `let rec`; its manifest rows are
# HAND-WRITTEN in the shape of the real ones above (no Lean run wrote them), `check.go` being a declaration of the manifest
FIXTURE_W = """namespace Lib.W

def step (n : Nat) : Nat := n + 1

def check (n : Nat) : Bool :=
  go n 0
where
  go : Nat → Nat → Bool
    | 0, acc => acc == 0
    | k + 1, acc => go k (acc + step 1)

def checkIndented (n : Nat) : Bool :=
  go n
  where
    go (k : Nat) : Bool := k == step 0

def counted (n : Nat) : Nat :=
  let rec loop : Nat → Nat
    | 0 => 0
    | k + 1 => loop k + 1
  loop n

def plain (n : Nat) : Nat := n

def twin (n : Nat) : Nat := go2 n
where
  go2 (k : Nat) : Nat := k

def lone (n : Nat) : Nat := n
where
  aux (k : Nat) : Nat := k

def viaAux (n : Nat) : Nat := lone.aux n

def front (n : Nat) : Nat := viaAux n + lone n

end Lib.W
"""


FIXTURE_W_MANIFEST = """module Lib.W 16
Lib.W Lib.W.check
Lib.W Lib.W.check.go
Lib.W Lib.W.checkIndented
Lib.W Lib.W.checkIndented.go
Lib.W Lib.W.counted
Lib.W Lib.W.counted.loop
Lib.W Lib.W.front
Lib.W Lib.W.lone
Lib.W Lib.W.lone.aux
Lib.W Lib.W.plain
Lib.W Lib.W.plain.ghost
Lib.W Lib.W.step
Lib.W Lib.W.twin
Lib.W Lib.W.twin.go
Lib.W Lib.W.twin.go2
Lib.W Lib.W.viaAux
uses Lib.W Lib.W.check Lib.W.check.go
uses Lib.W Lib.W.check.go Lib.W.step
uses Lib.W Lib.W.checkIndented Lib.W.checkIndented.go
uses Lib.W Lib.W.checkIndented.go Lib.W.step
uses Lib.W Lib.W.counted Lib.W.counted.loop
uses Lib.W Lib.W.front Lib.W.viaAux
uses Lib.W Lib.W.front Lib.W.lone
uses Lib.W Lib.W.plain Lib.W.plain.ghost
uses Lib.W Lib.W.twin Lib.W.twin.go
uses Lib.W Lib.W.twin Lib.W.twin.go2
uses Lib.W Lib.W.viaAux Lib.W.lone.aux
"""


# What `DeclManifest.lean` wrote under Lean v4.37.1 (`leanprover/lean4:v4.37.1`) for two modules that hold the same
# declarations, `Mod` in the module system under `namespace MO` and `Plain` without it under `namespace PL`: a lemma used
# only by a proof term, by `simp only`, in a nested `have`, by a recursion whose proof Lean keeps in a definition of its
# own, by a `private` name, by instance resolution, in a proof Lean sets apart and in the proof a definition carries, one
# that nothing uses, one `private` name that each module declares for itself, two functions that share a matcher, two that
# share a proof, a proof that makes Lean write the matcher's `congr_eq` lemmas, and a `deriving` clause beside a `Cfg.default` written by hand.
# Continuous integration has no Lean, so the text is kept here.
FIXTURE_PROOF_MANIFEST = """# generated by DeclManifest.lean; modules: 2; total decls: 78; private: 4; fields: 4 (structure projections: citable, NOT counted)
# built with Lean 4.37.1 over two modules of the same hard cases, `Mod` opening with `module` and `Plain` without
# own roots: Plain,Mod
# uses rows: 23
# axiom rows: 0
# proof rows: 23
module Mod 39
module Plain 39
Mod MO.Cfg
Mod MO.Cfg.default
Mod MO.Marked
Mod MO.atZero
Mod MO.atZeroToo
Mod MO.atZero_of
Mod MO.byDecide
Mod MO.capA
Mod MO.capB
Mod MO.carries
Mod MO.carriesBy
Mod MO.carriesTactic
Mod MO.dbl
Mod MO.dbl_zero_add
Mod MO.inAux
Mod MO.inDef
Mod MO.inDefBy
Mod MO.inHave
Mod MO.inOmega
Mod MO.inRec
Mod MO.inTerm
Mod MO.instInhabitedCfg
Mod MO.markedAll
Mod MO.needsMarked
Mod MO.nothingUses
Mod MO.outer
Mod MO.outer.go
Mod MO.usesAux
Mod MO.usesHave
Mod MO.usesInTerm
Mod MO.usesInstance
Mod MO.usesPriv
Mod MO.usesRec
Mod MO.usesSimp
Mod MO.usesWhere
Mod TW.underMO
Mod TW.usesTwinMO
Plain PL.Cfg
Plain PL.Cfg.default
Plain PL.Marked
Plain PL.atZero
Plain PL.atZeroToo
Plain PL.atZero_of
Plain PL.byDecide
Plain PL.capA
Plain PL.capB
Plain PL.carries
Plain PL.carriesBy
Plain PL.carriesTactic
Plain PL.dbl
Plain PL.dbl_zero_add
Plain PL.inAux
Plain PL.inDef
Plain PL.inDefBy
Plain PL.inHave
Plain PL.inOmega
Plain PL.inRec
Plain PL.inTerm
Plain PL.instInhabitedCfg
Plain PL.markedAll
Plain PL.needsMarked
Plain PL.nothingUses
Plain PL.outer
Plain PL.outer.go
Plain PL.usesAux
Plain PL.usesHave
Plain PL.usesInTerm
Plain PL.usesInstance
Plain PL.usesPriv
Plain PL.usesRec
Plain PL.usesSimp
Plain PL.usesWhere
Plain TW.underPL
Plain TW.usesTwinPL
field Mod MO.Cfg.width
field Mod MO.Marked.ok
field Plain PL.Cfg.width
field Plain PL.Marked.ok
private Mod MO.priv
private Mod TW.twin
private Plain PL.priv
private Plain TW.twin
instance Mod MO.needsMarked MO.Marked
instance Plain PL.needsMarked PL.Marked
uses Mod MO.Cfg.default MO.Cfg
uses Mod MO.atZero_of MO.atZero
uses Mod MO.byDecide MO.dbl
uses Mod MO.carries MO.inDef
uses Mod MO.dbl_zero_add MO.dbl
uses Mod MO.instInhabitedCfg MO.Cfg
uses Mod MO.markedAll MO.Marked
uses Mod MO.needsMarked MO.Marked
uses Mod MO.outer MO.outer.go
uses Mod MO.usesSimp MO.dbl
uses Mod MO.usesWhere MO.outer.go
uses Plain PL.Cfg.default PL.Cfg
uses Plain PL.atZero_of PL.atZero
uses Plain PL.byDecide PL.dbl
uses Plain PL.carries PL.inDef
uses Plain PL.carriesBy PL.inDefBy
uses Plain PL.dbl_zero_add PL.dbl
uses Plain PL.instInhabitedCfg PL.Cfg
uses Plain PL.markedAll PL.Marked
uses Plain PL.needsMarked PL.Marked
uses Plain PL.outer PL.outer.go
uses Plain PL.usesSimp PL.dbl
uses Plain PL.usesWhere PL.outer.go
proof Mod MO.carriesBy MO.inDefBy
proof Mod MO.carriesTactic MO.inOmega
proof Mod MO.usesAux MO.inAux
proof Mod MO.usesHave MO.inHave
proof Mod MO.usesInTerm MO.inTerm
proof Mod MO.usesInstance MO.markedAll
proof Mod MO.usesInstance MO.needsMarked
proof Mod MO.usesPriv MO.priv
proof Mod MO.usesRec MO.inRec
proof Mod MO.usesSimp MO.dbl_zero_add
proof Mod TW.twin TW.underMO
proof Mod TW.usesTwinMO TW.twin
proof Plain PL.carriesTactic PL.inOmega
proof Plain PL.usesAux PL.inAux
proof Plain PL.usesHave PL.inHave
proof Plain PL.usesInTerm PL.inTerm
proof Plain PL.usesInstance PL.markedAll
proof Plain PL.usesInstance PL.needsMarked
proof Plain PL.usesPriv PL.priv
proof Plain PL.usesRec PL.inRec
proof Plain PL.usesSimp PL.dbl_zero_add
proof Plain TW.twin TW.underPL
proof Plain TW.usesTwinPL TW.twin
"""


def graph_scenarios(expect):
    """`formal closure`, `formal unused` and the proof half of `formal decl` over a manifest a real Lean run wrote
    (`FIXTURE_PROOF_MANIFEST`), over one an older generator wrote, and across the manifests of two packages."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "ws").mkdir()
        (root / "scripts").mkdir()
        for m in ("Plain", "Mod", "Low", "Up", "Nothing"):
            (root / "ws" / f"{m}.lean").write_text(f"-- {m}\n")
        toml = '[workspace]\ndir = "ws"\n[manifest]\nfiles = [{}]\n[packages]\nPlain = "."\nMod = "."\nLow = "."\nUp = "."\nNothing = "."\n'
        bind = lambda *files: (root / "formal.toml").write_text(toml.format(", ".join(f'"scripts/{f}"' for f in files)))
        manifest = root / "scripts" / "decls.txt"
        bind("decls.txt")
        manifest.write_text(FIXTURE_PROOF_MANIFEST, encoding="utf-8")
        run = lambda *args: subprocess.run([sys.executable, __file__, "--root", str(root), *args], capture_output=True, text=True, encoding="utf-8")
        inside = lambda *args: json.loads(run("closure", "--json", *args).stdout)["inside"]

        rows_ = [r for r in json.loads(run("rows", "--json").stdout)["rows"] if r["kind"] == "proof"]
        expect("proof rows: the 23 the generator wrote are read back, each with its `decl` and `const`",
               len(rows_) == 23 and rows_[0]["module"] == "Mod" and rows_[0]["decl"] == "MO.carriesBy" and rows_[0]["const"] == "MO.inDefBy"
               and "proof 23" in run("rows").stdout, str(rows_[:2]))

        out = run("decl", "MO.usesSimp")
        expect("decl: what a proof uses stands beside what the statement uses",
               out.returncode == 0 and "  uses: MO.dbl\n  used by: none\n  proof uses: MO.dbl_zero_add\n  used in proofs by: none" in out.stdout, out.stdout)
        d = json.loads(run("--json", "decl", "MO.priv").stdout)
        expect("decl --json: `proof_uses` and `proof_used_by` are refs items, `proofs_read` true",
               d["proofs_read"] is True and d["proof_uses"] == [] and [i["id"] for i in d["proof_used_by"]] == ["formal:Mod.lean#MO.usesPriv"], str(d))
        by = lambda name: [i["title"] for i in json.loads(run("--json", "decl", name).stdout)["proof_used_by"]]
        expect("decl: a `private` name two modules declare is each module's own, its users not the other's",
               by("TW.underPL") == ["TW.twin"] and by("TW.underMO") == ["TW.twin"]
               and [i["id"] for i in json.loads(run("--json", "decl", "TW.underPL").stdout)["proof_used_by"]] == ["formal:Plain.lean#TW.twin"]
               and json.loads(run("--json", "decl", "TW.usesTwinMO").stdout)["proof_uses"][0]["id"] == "formal:Mod.lean#TW.twin", str(by("TW.underPL")))
        counted = {r["name"] for r in json.loads(run("rows", "--json").stdout)["rows"] if r["kind"] == "decl"}
        expect("the generator's rows: a proof set apart is its theorem's, two declarations that share a matcher or a proof name neither the other, "
               "and no matcher lemma or `deriving` helper is counted, a `default` written by hand is",
               json.loads(run("--json", "decl", "MO.usesAux").stdout)["proof_uses"][0]["id"] == "formal:Mod.lean#MO.inAux"
               and all(json.loads(run("--json", "decl", n).stdout)["uses"] == [] for n in ("MO.atZeroToo", "PL.atZeroToo", "MO.capB", "PL.capB"))
               and not [n for n in counted if "match_" in n or ".instInhabitedCfg." in n] and {"MO.Cfg.default", "PL.Cfg.default"} <= counted, str(sorted(counted)))
        d = json.loads(run("--json", "decl", "Plain.lean#TW.twin").stdout)
        expect("decl: `Path.lean#name` answers that module's declaration of a name two modules declare `private`",
               d["ambiguous"] is False and d["records"][0]["module"] == "Plain" and [i["id"] for i in d["proof_uses"]] == ["formal:Plain.lean#TW.underPL"]
               and [i["id"] for i in d["proof_used_by"]] == ["formal:Plain.lean#TW.usesTwinPL"], str(d))
        sections = [x["field"] for x in pages_manifest()["routes"][3]["sections"]]
        expect("the dashboard's page of a declaration has a section for what its proof uses and one for the proofs that use it",
               sections == ["candidates", "uses", "used_by", "proof_uses", "proof_used_by"], str(sections))

        out = run("closure", "MO.usesPriv", "--list")
        expect("closure: a declaration reached only through a proof row is inside, a line a module, then how much is outside",
               out.returncode == 0 and out.stdout.splitlines() == ["closure of 1 target(s): 2 declaration(s) in 1 module(s), by statement, value and proof",
                                                                  "  Mod — 2 of its 39", "    MO.priv", "    MO.usesPriv", "outside it: 76 declaration(s) of 78"], out.stdout)
        expect("closure: statements, values and proofs are walked together, on through each declaration reached",
               inside("MO.usesInstance") == {"Mod": ["MO.Marked", "MO.markedAll", "MO.needsMarked", "MO.usesInstance"]}
               and inside("PL.usesRec") == {"Plain": ["PL.inRec", "PL.usesRec"]}, str(inside("MO.usesInstance")))
        got = json.loads(run("--json", "closure", "Mod").stdout)
        expect("closure: a module, by its name or by `Path.lean`, is every declaration of it",
               got["declarations"] == 39 and got["of"] == 78 and list(got["outside"]) == ["Plain"] and inside("Mod.lean") == got["inside"], str(got)[:300])
        out = run("closure", "MO.usesPriv", "--outside")
        expect("closure --outside: names each declaration left outside, and no name of the inside without --list",
               "  Plain PL.usesPriv" in out.stdout and "  Mod MO.nothingUses" in out.stdout and "    MO.priv" not in out.stdout, out.stdout[:400])
        (root / "targets.txt").write_text("MO.usesPriv\n\n  PL.usesInTerm \n")
        expect("closure --from: a target a line beside the ones given",
               inside("--from", str(root / "targets.txt"), "MO.usesHave") == {"Mod": ["MO.inHave", "MO.priv", "MO.usesHave", "MO.usesPriv"],
                                                                             "Plain": ["PL.inTerm", "PL.usesInTerm"]})
        out = run("--json", "closure", "--from", str(root / "gone.txt"), "MO.usesPriv")
        expect("closure --from a file that is not there is could-not-run, exit 2, and says so under --json",
               out.returncode == 2 and "--from" in json.loads(out.stdout)["problems"][0]["msg"] and run("closure").returncode == 2, out.stdout + out.stderr)
        out = run("closure", "Plain.lean#TW.twin", "--list")
        expect("closure: `Path.lean#name` keeps to that module's declaration of the name",
               inside("Plain.lean#TW.twin") == {"Plain": ["TW.twin", "TW.underPL"]} and "is read as" not in out.stdout, out.stdout)
        out = run("closure", "usesRec")
        expect("closure: a name several declarations carry takes each, and says which",
               out.returncode == 0 and out.stdout.startswith("usesRec is read as 2 declarations: MO.usesRec (Mod), PL.usesRec (Plain)\n"), out.stdout)
        out = run("closure", "MO.Marked.ok", "--list")
        expect("closure: a structure's field is read as its structure, and says so",
               "MO.Marked.ok is a field: read as its structure MO.Marked" in out.stdout and "    MO.Marked\n" in out.stdout, out.stdout)
        out = run("closure", "MO.usesPriv", "nope", "Gone.lean")
        expect("closure: every target that does not resolve is named, exit 1, and no count is printed",
               out.returncode == 1 and "formal closure: nope: " in out.stdout and "formal closure: Gone.lean: " in out.stdout and "outside" not in out.stdout
               and json.loads(run("--json", "closure", "nope").stdout)["ok"] is False, out.stdout)
        out = run("closure", "Nothing")
        manifest.write_text(FIXTURE_PROOF_MANIFEST.replace("module Plain 39\n", "module Plain 39\nmodule Nothing 0\n")
                            + "Plain Mod\n", encoding="utf-8")
        expect("closure: a module with no declaration is an empty closure, and a declaration comes before a module of its name",
               inside("Nothing.lean") == {} and inside("Nothing") == {} and inside("Mod") == {"Plain": ["Mod"]}, str(out.stdout))
        manifest.write_text(FIXTURE_PROOF_MANIFEST, encoding="utf-8")

        got = json.loads(run("unused", "--json").stdout)
        free = [n for names in got["unused"].values() for n in names]
        expect("unused: what nothing names is listed, a theorem that only names itself among them",
               {"MO.nothingUses", "PL.nothingUses", "MO.usesRec", "TW.usesTwinMO"} <= set(free) and got["count"] == len(free) == 42 and got["declarations"] == 78, str(free))
        expect("unused: a name only a proof uses is not listed, in a `have`, private, by resolution, in a definition's proof or a tactic's",
               not {f"{ns}.{n}" for ns in ("MO", "PL") for n in ("inHave", "priv", "markedAll", "inDefBy", "inOmega", "inRec", "inTerm", "dbl_zero_add")} & set(free)
               and "TW.twin" not in free, str(free))
        out, listed = run("unused"), run("unused", "--list")
        expect("unused: counted a module, named with --list, and it ends by saying where to look",
               "Mod — 21 of its 39\nPlain — 21 of its 39\n42 declaration(s) are named by no other, of 78; `--list` names them\n" in out.stdout
               and "  MO.nothingUses" in listed.stdout and "  MO.nothingUses" not in out.stdout
               and out.stdout.splitlines()[-1] == listed.stdout.splitlines()[-1] == "This is where to look, not what to delete.", out.stdout)

        manifest.write_text(FIXTURE_PROOF_MANIFEST.replace("proof Plain PL.usesInTerm PL.inTerm\n", ""), encoding="utf-8")
        out = run("unused")
        expect("closure and unused: a manifest with fewer proof rows than its header says is refused",
               out.returncode == 2 and "`# proof rows: 23` and has 22" in out.stdout and run("closure", "Mod").returncode == 2, out.stdout)
        older = "".join(l for l in FIXTURE_PROOF_MANIFEST.splitlines(True) if not l.startswith(("proof ", "# proof")))
        manifest.write_text(older, encoding="utf-8")
        out, two = run("closure", "Mod"), run("--json", "unused")
        expect("closure and unused refuse a manifest with no proof section, exit 2, with the way on",
               out.returncode == two.returncode == 2 and "no `proof` section" in out.stdout and "DeclManifest.lean" in out.stdout
               and json.loads(two.stdout)["ok"] is False, out.stdout + two.stdout)
        out = run("decl", "MO.usesSimp")
        d = json.loads(run("--json", "decl", "MO.usesSimp").stdout)
        expect("decl over a manifest with no proof section says the proofs were not read, and still says what it uses",
               out.returncode == 0 and out.stdout.endswith("  used by: none\n  proof uses: not read, the manifest predates the proof rows\n")
               and d["proofs_read"] is False and d["proof_uses"] == d["proof_used_by"] == [] and d["uses"], out.stdout)

        # two packages of one workspace, a manifest each: a proof of the upper one names a declaration of the lower one
        bind("low.txt", "up.txt")
        (root / "scripts" / "low.txt").write_text("# proof rows: 1\nmodule Low 3\nLow T.base\nLow T.under\nprivate Low T.aux\nproof Low T.base T.aux\n")
        (root / "scripts" / "up.txt").write_text("# proof rows: 2\nmodule Up 2\nUp T.top\nprivate Up T.aux\nproof Up T.top T.base\nproof Up T.aux T.under\nuses Up T.top T.top\n")
        got = json.loads(run("closure", "T.top", "--json").stdout)
        expect("closure crosses the manifests, a private name of one module kept apart from the other's",
               got["inside"] == {"Low": ["T.aux", "T.base"], "Up": ["T.top"]}, str(got))
        free = json.loads(run("unused", "--json").stdout)["unused"]
        expect("unused counts a use from another manifest, and not a row that names its own declaration", free == {"Up": ["T.aux", "T.top"]}, str(free))


def readback_scenarios(expect):
    """The read-back over a manifest a real Lean run wrote (`FIXTURE_P_MANIFEST`): what a statement refers to is read
    from its `uses` rows — a field of the binder's structure, an inherited one, a namespace definition through dot
    notation, a definition's value, a private definition, an instance Lean named — and a manifest without them is refused."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        quiet(do_init, root, "ws")
        (root / "formal.toml").write_text((root / "formal.toml").read_text().replace('# Lib = "."', 'Lib = "."'))
        (root / "ws" / "Lib").mkdir(parents=True)
        (root / "ws" / "Lib" / "P.lean").write_text(FIXTURE_P)
        (root / "ws" / "Lib" / "W.lean").write_text(FIXTURE_W)
        (root / "scripts").mkdir()
        decls = root / "scripts" / "decls.txt"
        decls.write_text(FIXTURE_P_MANIFEST)
        reader = Reader(Config(root))

        def depths(*targets, depth=2):
            sections, missing, cut, thms, unshown = reader.build(list(targets), depth)
            return {n: s["depth"] for n, s in sections.items()}, missing, cut, thms, unshown, render(sections, missing, cut, thms, unshown, depth)

        got, missing, cut, thms, unshown, text = depths("bound")
        expect("a statement reaches the structure of a projection on its binder, the structure an inherited field is of, and the "
               "definition a hypothesis names; an upstream `n.succ` is nothing; nothing is unresolved",
               got == {"Lib.P.bound": 0, "Lib.P.Learner": 1, "Lib.P.Good": 1, "Lib.P.Base": 1} and not missing and not unshown, f"{got} {missing}")
        got, missing, cut, thms, unshown, text = depths("reaches")
        expect("dot notation on a binder reaches the definition of the type's namespace, a field the structure",
               got == {"Lib.P.reaches": 0, "Lib.P.Learner": 1, "Lib.P.Base": 1, "Lib.P.Learner.Reaches": 1} and not missing, f"{got}")
        got, missing, cut, thms, unshown, text = depths("dot")
        expect("a definition reached by a chained projection (`L.next.missCount`) is read to its own uses at the next depth",
               got == {"Lib.P.dot": 0, "Lib.P.Learner": 1, "Lib.P.Learner.next": 1, "Lib.P.Base": 2} and not missing, f"{got}")
        got, missing, cut, thms, unshown, text = depths("Conf", depth=0)
        expect("past the depth bound a use is cut and listed, not shown; a structure's field defaults are its uses",
               got == {"Lib.P.Conf": 0} and set(cut) == {"Lib.P.card", "Lib.P.classify"} and "Named but not shown" in text, f"{got} {dict(cut)}")
        got, missing, cut, thms, unshown, text = depths("viaMatch")
        expect("a definition's value is read, its matcher included: `match` arms reach `classify` and `card`",
               set(got) == {"Lib.P.viaMatch", "Lib.P.classify", "Lib.P.card"} and not missing, f"{got}")
        got, missing, cut, thms, unshown, text = depths("sees_hidden")
        expect("a private definition is reached by its source-level name and shown",
               got.get("Lib.P.hidden") == 1 and "private def hidden" in text and not missing, f"{got} {missing}")
        got, missing, cut, thms, unshown, text = depths("dflt")
        expect("an instance Lean named has no line of its own: listed under its heading, shown nowhere, not unresolved",
               set(unshown) == {"Lib.P.instInhabitedLearner"} and not missing and "no source line of their own" in text, f"{dict(unshown)} {missing}")
        out = root / "packet.md"
        r = subprocess.run([sys.executable, __file__, "readback", "dflt", "-o", str(out), "--root", str(root)], capture_output=True, text=True)
        expect("readback exits 0 over such a packet, 0 unresolved", r.returncode == 0 and "0 unresolved" in r.stdout, r.stdout + r.stderr)
        decls.write_text(FIXTURE_P_MANIFEST + FIXTURE_W_MANIFEST)
        reader = Reader(Config(root))

        def built(*targets, depth=2):
            sections, missing, cut, thms, unshown = reader.build(list(targets), depth)
            return sections, missing, cut, unshown, render(sections, missing, cut, thms, unshown, depth)

        for name, parent, helper, shape, body in (("check", "Lib.W.check", "Lib.W.check.go", "`where` at column 0", "acc == 0"),
                                                  ("checkIndented", "Lib.W.checkIndented", "Lib.W.checkIndented.go", "an indented `where`", "k == step 0")):
            sections, missing, cut, unshown, text = built(name)
            expect(f"a helper under {shape} is shown with its parent, named after the heading, and is in no other list; "
                   "what it uses is followed one level deeper",
                   {n: s["depth"] for n, s in sections.items()} == {parent: 0, "Lib.W.step": 2} and sections[parent]["inside"] == [helper]
                   and f"Declared inside it: `{helper}`" in text and body in text
                   and not missing and not cut and not unshown and f"* `{helper}`" not in text, f"{list(sections)} {missing} {cut} {unshown}")
        sections, missing, cut, unshown, text = built("check")
        expect("the block of a `where` at column 0 goes on through the helper's lines", "| k + 1, acc => go k (acc + step 1)" in text, text)
        sections, missing, cut, unshown, text = built("counted")
        expect("a `let rec` is declared inside its definition, which says so", sections["Lib.W.counted"]["inside"] == ["Lib.W.counted.loop"]
               and "Declared inside it: `Lib.W.counted.loop`" in text and not missing and not cut and not unshown, f"{missing} {cut} {unshown}")
        sections, missing, cut, unshown, text = built("check.go")
        expect("a helper named as a target shows its parent, at depth 0, and what the helper uses one level deeper",
               {n: s["depth"] for n, s in sections.items()} == {"Lib.W.check": 0, "Lib.W.step": 1} and sections["Lib.W.check"]["inside"] == ["Lib.W.check.go"]
               and not missing and "Declared inside it: `Lib.W.check.go`" in text, f"{list(sections)} {missing}")
        sections, missing, cut, unshown, text = built("check", depth=0)
        expect("past the depth bound a helper of a section shown is still shown with it, and not listed as cut",
               set(sections) == {"Lib.W.check"} and set(cut) == {"Lib.W.step"} and sections["Lib.W.check"]["inside"] == ["Lib.W.check.go"], f"{list(sections)} {dict(cut)}")
        sections, missing, cut, unshown, text = built("plain")
        expect("a name no `where` or `let rec` of its parent declares stays listed with no source line of its own",
               set(unshown) == {"Lib.W.plain.ghost"} and not sections["Lib.W.plain"]["inside"] and "Declared inside" not in text and not missing, f"{dict(unshown)}")
        sections, missing, cut, unshown, text = built("front", depth=1)
        expect("a helper cut where its parent was not yet shown is shown with the parent once it is, and is not listed as cut",
               {n: s["depth"] for n, s in sections.items()} == {"Lib.W.front": 0, "Lib.W.viaAux": 1, "Lib.W.lone": 1}
               and sections["Lib.W.lone"]["inside"] == ["Lib.W.lone.aux"] and not cut and not missing and not unshown,
               f"{list(sections)} {dict(cut)}")
        sections, missing, cut, unshown, text = built("twin")
        expect("a helper named `go2` is not the declaration of `go`: a name that is only the prefix of another stays listed",
               sections["Lib.W.twin"]["inside"] == ["Lib.W.twin.go2"] and set(unshown) == {"Lib.W.twin.go"} and not missing and not cut,
               f"{sections['Lib.W.twin']['inside']} {dict(unshown)}")
        decls.write_text(FIXTURE_P_MANIFEST.replace("uses Lib.P Lib.P.viaMatch Lib.P.card", "uses Lib.P Lib.P.viaMatch Lib.P.vanished"))
        reader = Reader(Config(root))
        got, missing, *_ = depths("viaMatch")
        r = subprocess.run([sys.executable, __file__, "readback", "viaMatch", "-o", str(out), "--root", str(root)], capture_output=True, text=True)
        expect("a use no manifest lists is unresolved, naming the declaration that used it, and the exit is 1",
               len(missing) == 1 and "Lib.P.vanished" in missing[0] and "Lib.P.viaMatch" in missing[0] and r.returncode == 1, f"{missing} {r.stdout}")
        decls.write_text("\n".join(ln for ln in FIXTURE_P_MANIFEST.splitlines() if not ln.startswith(("uses ", "# uses rows"))) + "\n")
        r = subprocess.run([sys.executable, __file__, "readback", "bound", "--root", str(root)], capture_output=True, text=True)
        expect("a manifest an older generator wrote, with no `uses` section, is refused with the way to regenerate it",
               r.returncode == 2 and "no `uses` section" in r.stdout and "DeclManifest.lean" in r.stdout, r.stdout + r.stderr)
        decls.write_text("\n".join(ln for ln in FIXTURE_P_MANIFEST.splitlines() if not ln.startswith("uses ")).replace("rows: 26", "rows: 0") + "\n")
        expect("a manifest that says it wrote an empty section is not mistaken for an older generator's", Reader(Config(root)).uses == {})


LATEX = r"""\documentclass{article}
\newcommand{\decl}[1]{\lean{#1}}
\newcommand{\bproof}{\begin{proof}}
\begin{document}
\begin{theorem}\label{thm:a}
  \lean{Lib.A.KB, % Lib.A.commented
        Lib.A.kb\_le,}
  \leanok
  Both ``quoted' words, \texttt{Lib.B.Cond} and \verb|kb_le|, 50\% done. % \lean{Lib.A.commented}
\end{theorem}
\begin{theorem}
  \lean{Lib.A.later}
  \begin{proof}\leanok x\end{proof}
\end{theorem}
\begin{theorem}\lean{Nat.in_mathlib}\mathlibok\end{theorem}
\begin{verbatim}
\lean{Lib.A.in_verbatim} \end{theorem} `no_such_decl`
\end{verbatim}
\iffalse \lean{Lib.A.in_iffalse}\leanok \texttt{no_such_decl} \fi
\end{document}
\texttt{no_such_decl}
"""


def latex_scenarios(root, expect):
    """A LaTeX document against the manifests, beside a Markdown one that says the same, and an anchor into it."""
    (root / "papers").mkdir()
    (root / "scripts").mkdir()
    (root / "scripts" / "decls.txt").write_text(FIXTURE_MANIFEST, encoding="utf-8")
    (root / "formal.toml").write_text('[manifest]\nfiles = ["scripts/decls.txt"]\n[documents]\nscan = ["papers/*.tex", "papers/*.md"]\n'
                                      '[anchors]\nscan = ["Lib/*.lean"]\nP = "papers/p.tex"\n', encoding="utf-8")
    tex, md = root / "papers" / "p.tex", root / "papers" / "p.md"

    def cite():
        code, out = quiet(do_cite, Config(root), True)
        return code, json.loads(out)

    tex.write_bytes(LATEX.replace("\n", "\r\n").encode())
    md.write_text("`Lib.A.KB`, `Lib.A.kb_le`, `Lib.B.Cond` and `kb_le`.\n", encoding="utf-8")
    code, res = cite()
    named = lambda d: sorted({x for r in res["resolved"] if r["doc"] == d for x in r["declarations"]})
    expect("cite: a LaTeX document and a Markdown one that say the same resolve the same declarations, a \\lean list over lines with a comment "
           "and a trailing comma among them", code == 0 and named("papers/p.tex") == named("papers/p.md") == ["Lib.A.KB", "Lib.A.kb_le", "Lib.B.Cond"], str(res))
    expect("cite: a \\lean with \\leanok in the proof alone is planned, a \\mathlibok one Mathlib's, and one in a comment, a verbatim block, "
           "\\iffalse or a macro's definition is none",
           res["allowed"] == {"planned": ["Lib.A.later"], "upstream": ["Nat.in_mathlib"]}, str(res["allowed"]))
    code, out = quiet(do_cite, Config(root))
    expect("cite: the text counts the blueprint names of a run that reads LaTeX", ", blueprint " in out, out)
    expect("cite: the text counts the planned apart from the allowlisted", "planned, named by \\lean in no environment marked \\leanok (1): Lib.A.later" in out
           and ", 1 planned" in out, out)
    tex.write_text(LATEX.replace("Lib.A.KB,", "Lib.A.gone,"), encoding="utf-8")
    code, res = cite()
    expect("cite: a \\leanok name the manifests lack drifts at its line", code == 1 and [d["where"] for d in res["drift"]] == ["papers/p.tex:6"]
           and "\\lean{Lib.A.gone}" in res["drift"][0]["msg"], str(res["drift"]))
    lines = document_lines(tex, lean=True)
    expect("the handback reads the same lines: every line at its number, the \\lean names and the code between backticks, a quotation mark none",
           len(lines) == LATEX.count("\n") + 1 and "`Lib.A.gone`" in lines[5] and "`Lib.A.kb_le`" in lines[6]
           and "`Lib.B.Cond`" in lines[8] and "''quoted' words" in lines[8], str(lines[4:10]))
    tex.write_text("\\begin{theorem}\n\\lean{Lib.A.gone}\n\\leanok\n\\begin{proof}\n\\leanok\n\\end{proof}\n\\end{theorem}\n"
                   "\\begin{definition}\n\\lean{Lib.A.lost}\\leanok\n\\begin{lemma}\\lean{Nat.in_mathlib}\\mathlibok\\end{lemma}\n\\end{definition}\n"
                   "\\texttt{Lib.A.\\allowbreak KB} and \\texttt{Lib.A.\\-kb\\_le}.\n", encoding="utf-8")
    code, res = cite()
    expect("cite: a statement's marks are its own: a proof inside it, written alike, takes none away, and a statement inside it gives none; "
           "a place a name may break at is no part of the name",
           code == 1 and [d["where"] for d in res["drift"]] == ["papers/p.tex:2", "papers/p.tex:9"] and res["allowed"] == {"upstream": ["Nat.in_mathlib"]}
           and "Lib.A.KB" in {x for r in res["resolved"] if r["doc"] == "papers/p.tex" for x in r["declarations"]}, str(res))
    (root / "Lib").mkdir()
    (root / "Lib" / "A.lean").write_text("/- [P] §3, [P] Theorem 1.2, [P] §2 Lemma 2.1 and [P] Appendix A; [P] thm:a -/\n", encoding="utf-8")
    (root / "papers" / "main.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
    item = next(it for it in probe(root)["project"] if it["item"] == "documents")
    expect("probe names the LaTeX documents", "LaTeX documents at papers/*.tex" in item["detail"], item["detail"])
    code, out = quiet(do_anchors, Config(root))
    expect("anchors: a number or an appendix into a LaTeX document is refused, cite its label, and a label after the key is a bare key",
           code == 1 and out.count("is LaTeX, whose numbers are the typesetter's: cite its label, which is not checked") == 4 and "DRIFT (4)" in out
           and "1 bare [Key]" in out, out)


def selftest_cases():
    bad = []

    def expect(name, cond, detail=""):
        print(f"  {'ok ' if cond else 'BAD'} {name}" + (f": {detail}" if detail and not cond else ""))
        if not cond:
            bad.append(name)

    r = subprocess.run([sys.executable, __file__, "--root", ".", "landing"], capture_output=True, text=True)
    expect("a guessed verb is answered with its way, not the list of every command",
           r.returncode == 2 and "`handback`" in r.stderr and "init, check" not in r.stderr)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, "ws")
        cfg = Config(root)
        expect("init writes a bindings file the loader reads", cfg.workspace_name == "ws" and cfg.scan == ["papers/*.md"])
        # the record bindings are the project's (init leaves them empty without a flow.toml): bound here, to test the check itself
        (root / "formal.toml").write_text((root / "formal.toml").read_text().replace('# Lib = "."', 'Lib = "."')
                                          .replace("records = []", 'records = ["records"]')
                                          .replace("id_prefixes = []", 'id_prefixes = ["idea", "question", "task", "finding"]'))
        (root / "ws" / "Lib").mkdir(parents=True)
        (root / "ws" / "Lib.lean").write_text("import Lib.A\nimport Lib.B\npublic import Lib.C\n")
        (root / "ws" / "Lib" / "A.lean").write_text(FIXTURE_A)
        (root / "ws" / "Lib" / "B.lean").write_text(FIXTURE_B)
        (root / "ws" / "Lib" / "C.lean").write_text(FIXTURE_C)
        (root / "ws" / "AGENTS.md").write_text("# rules\n")
        (root / "scripts").mkdir()
        (root / "scripts" / "decls.txt").write_text(FIXTURE_MANIFEST)
        cfg = Config(root)
        expect("check: the fixture is clean", do_check(cfg) == 0)
        try:
            list(rows_from_text("module X Y Z\n"))
            expect("an unparseable row raises", False)
        except ManifestError:
            expect("an unparseable row raises", True)
        reader = Reader(cfg)
        sections, missing, cut, thms, unshown = reader.build(["A.KB", "kb_le", "byarms"], 2)
        text = render(sections, missing, cut, thms, unshown, 2)
        expect("a module-qualified target resolves to its declaration", "### `Lib.A.KB` —" in text)
        expect("the docstring and the comment are stripped", "The doc" not in text and "a comment" not in text)
        nested = "/- a /- b -/\ntheorem fake : True := trivial\n-/\ntheorem real : True := trivial\n"
        lines_in = {nested.count("\n", 0, k) for s, e in comment_spans(nested) for k in range(s, e)}
        expect("a declaration inside a nested block comment is comment, the one after it is not", lines_in == {0, 1, 2})
        expect("a «quoted» name keeps its `--`", strip_comments("theorem «a--b» : True -- c") == "theorem «a--b» : True")
        cut = Reader.cut_at_top_level_assign("theorem t ⦃f : Nat → Nat := id⦄ : True := trivial")
        expect("a `:=` inside ⦃ ⦄ is not the statement's end", "⦄ : True" in cut and "trivial" not in cut, cut)
        cut = Reader.cut_at_top_level_assign("theorem t : ∃ n, let f : Nat → Nat := fun _ => 0; P f := by\n  exact ⟨0, h⟩")
        expect("a `let … :=` inside the statement is kept, the cut is at the proof's `:=`",
               cut == "theorem t : ∃ n, let f : Nat → Nat := fun _ => 0; P f", cut)
        cut = Reader.cut_at_top_level_assign("theorem t : have h : A := a; let g : B := b; Q := by simp")
        expect("a `have` and a `let` in turn are each closed by their own `:=`", cut == "theorem t : have h : A := a; let g : B := b; Q", cut)
        cut = Reader.cut_at_top_level_assign("theorem t : ∃ n, (let f : Nat := 0; P f) := by simp [let_x, have_y]")
        expect("a `let` inside brackets is unchanged: the cut is at the first depth-0 `:=`", cut == "theorem t : ∃ n, (let f : Nat := 0; P f)", cut)
        cut = Reader.cut_at_top_level_assign("theorem t (h : P) : Q := by\n  let x := 1\n  simp")
        expect("a plain theorem is cut at its `:=` as before, a `let` of the proof is not reached", cut == "theorem t (h : P) : Q", cut)
        cut = Reader.cut_at_top_level_assign('theorem t : s = "let (" := by\n  simp')
        expect("a `let` or a bracket inside a string literal opens nothing", cut == 'theorem t : s = "let ("', cut)
        for kw in ("let", "have", "letI", "haveI"):
            cut = Reader.cut_at_top_level_assign(f"theorem t : {kw} x : A := a; P x := by simp")
            expect(f"a `{kw}` of the statement is closed by its own `:=`: the cut is at the proof's", cut == f"theorem t : {kw} x : A := a; P x", cut)
        cut = Reader.cut_at_top_level_assign("theorem t : haveI : Fact (Nat.Prime 211) := ⟨by norm_num⟩; P 211 := by simp")
        expect("a `haveI` with an anonymous constructor in the statement is not its end",
               cut == "theorem t : haveI : Fact (Nat.Prime 211) := ⟨by norm_num⟩; P 211", cut)
        cut = Reader.cut_at_top_level_assign("theorem t (h : P) : Q := by\n  haveI := h\n  simp")
        expect("a `haveI` of the proof is not reached", cut == "theorem t (h : P) : Q", cut)
        expect("a nested block comment is stripped whole, and a `--` in a string literal is kept",
               strip_comments('a /- x /- y -/ z -/ b "c -- d" -- e\nf \'-\' g\' -- h') == 'a  b "c -- d"\nf \'-\' g\'')
        expect("the theorem's proof is cut at :=", "omega" not in text)
        expect("a theorem proved by match arms is cut at its first arm", "rfl" not in text)
        expect("a definition the statement names is included at depth 1", "### `Lib.B.Cond` —" in text and "(def, depth 1)" in text)
        expect("the file's variable line is in scope", "variable (n : ℕ)" in text)
        expect("the manifest's instance classes are listed", "`DecidableEq`" in text)
        expect("nothing unresolved", not missing and not unshown, str(missing) + str(unshown))
        expect("a definition of a module the statement does not use is not followed, whatever its bare name",
               "Lib.C.KB" not in sections and "Lib.B.s" not in sections, str(list(sections)))
        sec2, mis2, *_ = reader.build(["KB"], 2)
        expect("a bare name declared in two modules is refused as ambiguous", not sec2 and len(mis2) == 1 and "ambiguous" in mis2[0])
        readback_scenarios(expect)
        graph_scenarios(expect)
        scope_scenarios(expect)
        resolve_scenarios(root, expect)
        pages_scenarios(root, expect)
        # the handoff check
        base = ("<prompt session=fresh>\nT1\n1. Target: prove `foo` in `Lib/Foo.lean`.\n{refute}{bundle}\n"
                "Commissioned: `foo`.\n\nReport back per ws/AGENTS.md.\n</prompt>\n")
        refute = "Refute first: n ≤ 4.\n"
        two = "Piece 1: the lemma. Piece 2: the capstone.\n"
        cases = [
            ("a single piece with its lines is clean", base.format(refute=refute, bundle=""), True),
            ("no Refute-first line fails", base.format(refute="", bundle=""), False),
            ("two pieces without a Bundle-shape line fail", base.format(refute=refute, bundle=two), False),
            ("two pieces with the shape line and the bundle-words sentence are clean",
             base.format(refute=refute, bundle=two + "Bundle shape: sink-first — sink capstone, predecessors lemma.\n" + BUNDLE_WORDS_PASTE + "\n"), True),
            ("a record id with no register warning fails", base.format(refute=refute, bundle="Source: question-0042.\n"), False),
            ("a record id with the register sentence is clean", base.format(refute=refute, bundle="Source: question-0042.\n" + REGISTER_PASTE + "\n"), True),
            ("a root-relative document path fails", base.format(refute=refute, bundle="Read papers/x.md.\n"), False),
            ("a workspace-prefixed path fails", base.format(refute=refute, bundle="Edit ws/Lib/Foo.lean.\n"), False),
            ("a `./`-led root-relative path fails", base.format(refute=refute, bundle="Read ./papers/x.md.\n"), False),
            ("an absolute path outside the project, through a `ws/` and a `docs/` segment, is clean",
             base.format(refute=refute, bundle="Read /home/u/.claude/plugins/cache/kit/ws/0.3/docs/handoff.md and ~/ws/docs/y.md.\n"), True),
            ("a path under another directory, or a URL, is not root-relative",
             base.format(refute=refute, bundle="See vendor/papers/x.md, ../../docs/z.md and https://example.org/docs/ws/a.html.\n"), True),
            ("no Commissioned line fails", base.format(refute=refute, bundle="").replace("Commissioned: `foo`.\n", ""), False),
            ("`Commissioned: none — why` is clean", base.format(refute=refute, bundle="").replace("Commissioned: `foo`.", "Commissioned: none — a bump."), True),
            ("session=continue without its reason fails", base.format(refute=refute, bundle="").replace("session=fresh", "session=continue"), False),
            ("a second closing tag fails", base.format(refute=refute, bundle="End here: </prompt>\n"), False),
        ]
        for name, draft, clean in cases:
            problems, _ = check_handoff(draft, cfg)
            expect("handoff: " + name, (not problems) == clean, "; ".join(problems)[:200])
        (root / "formal.toml").write_text((root / "formal.toml").read_text().replace("banned = []", 'banned = ["secret/"]'))
        problems, _ = check_handoff(base.format(refute=refute, bundle="See secret/x.md.\n"), Config(root))
        expect("handoff: a banned phrase from the bindings fails", any("secret/" in p for p in problems))
        problems, _ = check_handoff(base.format(refute=refute, bundle="End here: </prompt>\n"), cfg)
        expect("handoff: two closing tags are named as such", any("multiple closing tags" in p for p in problems)
               and not any("content after" in p for p in problems), "; ".join(problems)[:200])
        at_root = Config(root)
        at_root.workspace, at_root.packages = root, {"Lib": root}
        expect("a path pattern from a workspace at the root matches the files under it",
               bool(path_rx("./**/*.lean").match("Lib/A.lean")) and bool(path_rx("./AGENTS.md").match("AGENTS.md"))
               and bool(path_rx(".").match("x/y")) and not path_rx("ws/*.lean").match("ws/Lib/A.lean"))
        expect("a package whose directory is the project root maps its files to modules",
               module_of_file(at_root, "Lib/A.lean", set()) == "Lib.A")
        expect("a wrapped Commissioned line is read to its blank line",
               commissioned_names("x\nCommissioned: `a_b`, `Foo.c`,\n  `a_b_nonvacuous`.\n\nRefute first: n.\n") == ["a_b", "Foo.c", "a_b_nonvacuous"])
        # the handback's pure parts
        prompt = "<prompt session=fresh>\nCommissioned: `foo_bar`, `foo_bar_nonvacuous`,\n  `Baz.qux`.\n\n</prompt>\n"
        b = {"Lib.Old.baz", "Lib.Baz.qux"}
        h = b | {"Lib.Foo.foo_bar"}
        expect("the commission sorts into landed, at base, absent",
               tuple(sort_commission(commission(prompt)[0], b, h)) == (["foo_bar"], ["Baz.qux"], ["foo_bar_nonvacuous"]))
        rs = list(rows_from_text("module M 4\nM M.t\nM M.u\nM M.v\nM M.v_nonvacuous\nhypothesis M M.t M.C1\nhypothesis M M.t M.C2\n"
                                 "hypothesis M M.u M.C1\nhypothesis M M.v M.C1\nhypothesis M M.v M.C2\n"))
        o, w = owed(rs)
        expect("a theorem with two named conditions and no witness is owed; a witnessed one is not",
               [t for t, _ in o] == ["M.t"] and [t for t, _ in w] == ["M.v"])
        inst = instantiations(["Lib.X.count_add_rule150", "Lib.X.other"], {"Lib.X.count_add"})
        expect("an instantiation of a generic is found by its prefix", dict(inst) == {"Lib.X.count_add": ["Lib.X.count_add_rule150"]})
        pub, priv, fld, mods = views(rs)
        expect("views split the rows", pub == {"M.t", "M.u", "M.v", "M.v_nonvacuous"} and mods == {"M": 4})
        g = list(rows_from_text("module M 1\nM M.«main theorem»\n"))
        expect("a «…» name with a space inside is one field", g[1].name == "M.«main theorem»")
        expect("a count in other than ASCII digits does not parse", _raises(lambda: list(rows_from_text("module M ²\n"))))
        (root / "formal.toml").write_text((root / "formal.toml").read_text().replace('banned = ["secret/"]', 'banned = "Project Falcon"'))
        cfg = Config(root)
        expect("a list binding written as one string is that one item", cfg.banned == ("Project Falcon",))
        problems, _ = check_handoff(base.format(refute=refute, bundle="the project\n  falcon notes\n"), cfg)
        expect("handoff: a banned phrase in another case and wrapped still fails", any("Project Falcon" in p for p in problems))
        problems, _ = check_handoff(base.format(refute=refute, bundle="Source: question-00042.\n"), cfg)
        expect("handoff: a record id wider than four digits needs the register warning", any("question-00042" in p for p in problems))
        lines = ["namespace Lib.A", "theorem Weak.foo (h : False) : 1 = 2 := h.elim", "public theorem foo : True := trivial", "end Lib.A"]
        expect("read-back finds a `public` declaration by its qualified name", Reader.find_decl(lines, "Lib.A.foo") == (2, "theorem"))
        expect("read-back never stands one of several same-named declarations for the target",
               Reader.find_decl(lines[:2] + ["theorem Other.foo : True := trivial"] + lines[3:], "Lib.A.foo") == (None, None))
        cite_scenarios(root, expect)
        structure_scenarios(root, expect)
        records = Config(root)
        records.records, records.meta_names, records.key_patterns = ("records", "library/cards"), ("LOG.md",), (r"lib:[a-z0-9-]+",)
        for src, name in (("../library/cards/smith.md", "a library card's path"), ("the LOG.md entry", "the log's file name"),
                          ("lib:smith-2020", "a reference key")):
            problems, _ = check_handoff(base.format(refute=refute, bundle=f"Source: {src}.\n"), records)
            expect(f"handoff: {name} needs the register warning", any("register" in p for p in problems), "; ".join(problems)[:200])
        problems, _ = check_handoff(base.format(refute=refute, bundle="Source: the xLOG.md and LOG.mdx files.\n"), records)
        expect("handoff: a word that only contains a meta name is not one", not problems, "; ".join(problems)[:200])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        expect("--help: the grammar names the `axiom` row", "axiom <module> <name>" in __doc__)
        expect("handback: the landing scenarios", handback_scenarios(root, expect))
    with tempfile.TemporaryDirectory() as tmp:
        files_scenarios(Path(tmp), expect)
    with tempfile.TemporaryDirectory() as tmp:
        package_scenarios(Path(tmp), expect)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "ws").mkdir()
        (root / "ws" / "lakefile.toml").write_text('name = "alt"\n\n[[lean_lib]]\nname = "ALT"\n\n[[lean_lib]]\nname = "Guards"\n', encoding="utf-8")
        (root / "ws" / "lean-toolchain").write_text("leanprover/lean4:v4.0.0\n", encoding="utf-8")
        (root / "ws" / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
        (root / "other").mkdir()
        (root / "other" / "lakefile.lean").write_text('package «demo»\nlean_lib «Demo»\nlean_lib Extra\n', encoding="utf-8")
        (root / "ws" / ".lake" / "packages" / "dep").mkdir(parents=True)
        (root / "ws" / ".lake" / "packages" / "dep" / "lakefile.toml").write_text('name = "dep"\n', encoding="utf-8")
        (root / "flow.toml").write_text("[evidence]\n", encoding="utf-8")
        (root / ".mcp.json").write_text('{"mcpServers": {"other": {"command": "x"}}}', encoding="utf-8")
        rep = probe(root)
        ws = {w["dir"]: w for w in rep["workspaces"]}
        expect("probe finds the workspaces under the root and not a dependency's lakefile", set(ws) == {"ws", "other"})
        expect("probe reads lakefile.toml's package and roots", ws["ws"]["package"] == "alt" and ws["ws"]["roots"] == ["ALT", "Guards"] and ws["ws"]["toolchain"] == "leanprover/lean4:v4.0.0" and ws["ws"]["instructions"] == ["AGENTS.md"])
        expect("probe reads lakefile.lean's package and roots", ws["other"]["package"] == "demo" and ws["other"]["roots"] == ["Demo", "Extra"])
        by = {it["item"]: it for it in rep["project"]}
        expect("probe reports formal.toml absent, no lean server, no hook, and no item on the flow's evidence",
               by["formal.toml"]["need"] == "absent" and "flow.toml [evidence]" not in by and not by["prover language server (.mcp.json)"]["ok"] and not by["formal-check hook"]["ok"])
        gen = [p for p in rep["proposals"] if p["item"] == "manifest of ws"]
        expect("probe proposes the generate command with the roots found", gen and gen[0]["commands"][1] == "lake build ALT Guards" and "--roots ALT,Guards --out ../scripts/decls.txt" in gen[0]["commands"][2])
        def lsp_commands(path):
            was = os.environ.get("PATH")
            os.environ["PATH"] = path
            try:
                return [p for p in probe(root)["proposals"] if p["item"] == "prover language server"][0]["commands"]
            finally:
                if was is None:
                    del os.environ["PATH"]
                else:
                    os.environ["PATH"] = was
        with_uv, without_uv = root / "bin-uv", root / "bin-none"
        with_uv.mkdir()
        without_uv.mkdir()
        (with_uv / "uv").write_text("#!/bin/sh\n")
        (with_uv / "uv").chmod(0o755)
        ws0 = rep["workspaces"][0]["dir"]
        c_uv, c_pip = lsp_commands(str(with_uv)), lsp_commands(str(without_uv))
        expect("the language server's proposal is the `.mcp.json` line with `uvx` where `uv` is on PATH, and names no other tool",
               len(c_uv) == 1 and c_uv[0].startswith(".mcp.json at the project root: ") and '"command": "uvx", "args": ["lean-lsp-mcp", "--lean-project-path", "' + ws0 + '"]' in c_uv[0]
               and "pip" not in c_uv[0] and c_uv[0].endswith("(an absolute path where the agent runs from elsewhere)"))
        expect("where `uv` is not on PATH the proposal is two commands, `pip install lean-lsp-mcp` and the `.mcp.json` line running `lean-lsp-mcp`, and names no `uv` or `uvx`",
               len(c_pip) == 2 and c_pip[0] == "pip install lean-lsp-mcp" and c_pip[1].startswith(".mcp.json at the project root: ")
               and '"command": "lean-lsp-mcp", "args": ["--lean-project-path", "' + ws0 + '"]' in c_pip[1] and not re.search(r"\buvx?\b", " ".join(c_pip))
               and c_pip[1].endswith("(an absolute path where the agent runs from elsewhere)"))
        text = render_probe(rep)
        expect("the probe's report ends with its coverage line", text.splitlines()[-1].startswith("formal probe: 2 workspace(s)") and "wrote nothing" in text)
        (root / ".mcp.json").write_text('{"mcpServers": {"lean-lsp": {"command": "uvx", "args": ["lean-lsp-mcp"]}}}', encoding="utf-8")
        rep = probe(root)
        by = {it["item"]: it for it in rep["project"]}
        expect("probe sees the lean server, and reads no binding of the flow", by["prover language server (.mcp.json)"]["ok"] and "flow.toml [evidence]" not in by and "flow.toml" not in by)
        r = subprocess.run([sys.executable, __file__, "--root", str(root), "probe", "--json"], capture_output=True, text=True)
        expect("formal probe --json runs with no formal.toml and is one JSON document", r.returncode == 0 and json.loads(r.stdout)["root"] == str(root))
        expect("never set up: the probe's line sends to `/formal:init` and proposes no migration",
               "`/formal:init`" in json.loads(r.stdout)["migrate"] and "/formal:migrate" not in json.loads(r.stdout)["migrate"])
        r = subprocess.run([sys.executable, __file__, "probe", "--root", str(root), "--json"], capture_output=True, text=True, cwd=tempfile.gettempdir())
        expect("--root stands after the subcommand as well", r.returncode == 0 and json.loads(r.stdout)["root"] == str(root), r.stderr[-300:])
        expect("probe marks an item not written yet `--`, neither ok nor missing",
               any(ln.lstrip().startswith("--") and "formal.toml [absent]" in ln for ln in text.splitlines()))
        (root / "ws" / "inner").mkdir()
        (root / "ws" / "inner" / "lakefile.toml").write_text('name = "inner"\n\n[[lean_lib]]\nname = "Inner"\n', encoding="utf-8")
        (root / "lib" / "deep" / "base").mkdir(parents=True)
        (root / "lib" / "deep" / "base" / "lakefile.toml").write_text('name = "base"\n\n[[lean_lib]]\nname = "Base"\nroots = ["Base"]\n', encoding="utf-8")
        with open(root / "ws" / "lakefile.toml", "a", encoding="utf-8") as f:
            f.write('\n[[require]]\nname = "base"\npath = "../lib/deep/base"\n[[require]]\nname = "inner"\npath = "inner"\n')
        rep = probe(root)
        ws = {w["dir"]: w for w in rep["workspaces"]}
        pk = {p["dir"]: p for p in ws.get("ws", {}).get("packages", [])}
        expect("probe reads a package under the workspace and one it requires by path as packages of it, not workspaces",
               set(ws) == {"ws", "other"} and set(pk) == {".", "inner", "../lib/deep/base"} and pk["inner"]["roots"] == ["Inner"], str(pk))
        gen = [p for p in rep["proposals"] if p["item"] == "manifest of ws"][0]["commands"]
        expect("probe proposes the generator once, in the workspace, one command per package, the default --own left to it",
               len(gen) == 5 and gen[1] == "lake build ALT Guards base/Base inner/Inner" and not any("--own" in c for c in gen)
               and "--roots Inner --out" in gen[4] and "--out ../scripts/inner-decls.txt" in gen[4], str(gen))
        (root / "ws" / "DeclManifest.lean").write_text("-- an older release's generator\n", encoding="utf-8")
        bound = (root / "formal.toml").is_file()
        (root / "formal.toml").write_text("", encoding="utf-8")
        rep = probe(root)
        expect("set up with a stale generator: the line names `/formal:migrate` and the generator",
               str(rep["migrate"]).startswith("run `/formal:migrate`") and "generator of ws" in str(rep["migrate"]) and f"\n{rep['migrate']}\n" in render_probe(rep), str(rep["migrate"]))
        if not bound:
            (root / "formal.toml").unlink()
        rep = probe(root)
        ws = {w["dir"]: w for w in rep["workspaces"]}
        expect("probe names a generator that differs from the skill's copy as stale, with the copy as a proposal",
               ws["ws"]["generator"] and ws["ws"]["generator_stale"] and "STALE" in render_probe(rep)
               and any(p["item"] == "generator of ws" and "copy the land skill's scripts/DeclManifest.lean over ws/DeclManifest.lean" in p["commands"][0]
                       and len(p["commands"]) == 5 and "--roots ALT,Guards" in p["commands"][2] for p in rep["proposals"])
               and not any(p["item"] == "manifest of ws" for p in rep["proposals"]))
        (root / "ws" / "DeclManifest.lean").write_bytes((Path(__file__).resolve().parent / "DeclManifest.lean").read_bytes())
        rep = probe(root)
        expect("the skill's copy in the workspace is present and not stale",
               not next(w for w in rep["workspaces"] if w["dir"] == "ws")["generator_stale"] and not any(p["item"] == "generator of ws" for p in rep["proposals"]))
        (root / "formal.toml").write_text('[manifest]\nfiles = ["scripts/mine.txt"]\ngenerate = ["gen-one", "gen-two"]\n', encoding="utf-8")
        (root / "ws" / "DeclManifest.lean").write_text("-- an older release's generator\n", encoding="utf-8")
        rep = probe(root)
        gen = [p for p in rep["proposals"] if p["item"] == "generator of ws"][0]["commands"]
        expect("probe's generator proposal prints the bound commands as bound, and none naming a default file",
               gen[2:] == ["gen-one", "gen-two"] and not any("decls.txt" in c for c in gen[2:]), str(gen))
        (root / "formal.toml").write_text('[manifest]\nfiles = ["scripts/mine.txt"]\ngenerate = "gen-one"\n', encoding="utf-8")
        rep = probe(root)
        expect("probe's generator proposal prints a bound command written as one string, as `formal init` writes it for one package",
               [p for p in rep["proposals"] if p["item"] == "generator of ws"][0]["commands"][2:] == ["gen-one"])
        (root / "formal.toml").write_text('[manifest]\nfiles = ["scripts/mine.txt"]\ngenerate = ["gen-one", "gen-two"]\n', encoding="utf-8")
        (root / "ws" / "DeclManifest.lean").unlink()
        rep = probe(root)
        gen = [p for p in rep["proposals"] if p["item"] == "manifest of ws"][0]["commands"]
        expect("probe's manifest proposal prints the bound commands as bound, and none naming a default file",
               gen[2:] == ["gen-one", "gen-two"] and not any("decls.txt" in c for c in gen[2:]), str(gen))
        (root / "formal.toml").unlink()
        quiet(do_init, root, "ws")
        cfg = Config(root)
        (root / "scripts").mkdir(exist_ok=True)
        for m in cfg.manifests:
            m.write_text("", encoding="utf-8")
        code, out = quiet(do_check, cfg)
        expect("check reads the tree under what init wrote, a package required by a `../` path and its order included",
               code in (0, 1) and "package order" not in out, out[-400:])
        expect("init fills [packages] and [manifest] from the lakefiles, the package order from the requirements",
               {r: d.relative_to(root).as_posix() for r, d in cfg.packages.items()} == {"ALT": "ws", "Guards": "ws", "Inner": "ws/inner", "Base": "lib/deep/base"}
               and len(cfg.manifests) == 3 and cfg.package_order[-1] == root / "ws",
               f"{cfg.packages} {cfg.package_order}")
        # the pins, against an install record under CLAUDE_CONFIG_DIR: the machine's own is never read here
        saved = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(root / "claude")
        try:
            ver = skill_version(Path(__file__).resolve().parent.parent / "SKILL.md")
            pins_of = lambda rep_: next(it for it in rep_["project"] if it["item"] == "pins at one tag")
            rep = probe(root)
            expect("probe reads the pins, and says the install record is absent where it is", pins_of(rep)["ok"] and "is absent or unreadable" in pins_of(rep)["detail"])
            (root / ".pre-commit-config.yaml").write_text(f"repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: v{ver}\n  hooks:\n  - id: formal-check\n", encoding="utf-8")
            rec = root / "claude" / "plugins" / "installed_plugins.json"
            rec.parent.mkdir(parents=True)
            installed = lambda v: rec.write_text(json.dumps({"version": 2, "plugins": {"formal@research-kit": [
                {"scope": "project", "projectPath": str(root), "installPath": str(root / "cache" / v), "version": v}]}}), encoding="utf-8")
            installed("0.0.1")
            rep = probe(root)
            expect("probe names an installed plugin off the hooks' rev, with the steps that move it as a proposal",
                   not pins_of(rep)["ok"] and "formal@research-kit differs from" in pins_of(rep)["detail"]
                   and any(p["item"] == "pins" and "claude plugin update formal@research-kit --scope project" in p["commands"]
                           and p["commands"][0].startswith("read the Upgrading paragraph of each release after v0.0.1") for p in rep["proposals"])
                   and "PENDING  pins at one tag" in render_probe(rep) and "MISSING  pins at one tag" not in render_probe(rep), pins_of(rep)["detail"])
            expect("set up and behind on the pins: the line names `/formal:migrate` and the pins",
                   str(rep["migrate"]).startswith("run `/formal:migrate`") and str(rep["migrate"]).endswith("asks: pins"), str(rep["migrate"]))
            expect("status prints PENDING for the pins that differ and MISSING for any other item not ok",
                   status({"item": "pins at one tag", "ok": False, "need": "recommended"}) == "PENDING"
                   and status({"item": "lean", "ok": False, "need": "needed"}) == "MISSING")
            installed(ver)
            rep = probe(root)
            expect("the pins at one tag make no proposal", pins_of(rep)["ok"] and not any(p["item"] == "pins" for p in rep["proposals"]), pins_of(rep)["detail"])
            expect("set up and current: no line on a migration", (root / "formal.toml").is_file() and rep["migrate"] is None
                   and "/formal:migrate" not in render_probe(rep), str(rep["migrate"]))
            expect("the probe says the latest release could not be read with RESEARCH_KIT_OFFLINE set, and reads no more",
                   pins_of(rep)["detail"].startswith("the latest release could not be read (RESEARCH_KIT_OFFLINE is set)")
                   and render_probe(rep).splitlines()[-1].endswith("the probe read the root, PATH and wrote nothing"), pins_of(rep)["detail"])
            r = kit_pins(root, ver, latest=lambda: ("v99.0.0", None))
            expect("pins at one tag behind the latest release move to it",
                   not r["ok"] and r["target"] == "v99.0.0" and "claude plugin update formal@research-kit --scope project" in r["commands"]
                   and f"after v{ver} up to v99.0.0, in {kit_changelog('v99.0.0')}" in str(r["releases"])
                   and "set the hooks' `rev` to v99.0.0 in .pre-commit-config.yaml, on the kit's entry by hand "
                   "(`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file, the others' too)" in r["commands"], r["detail"])
            expect("kit_changelog names the changelog at a release tag, and at main only for what is no release tag",
                   kit_changelog("v0.9.1") == "https://raw.githubusercontent.com/lividgreen/research-kit/v0.9.1/CHANGELOG.md"
                   and kit_changelog("<tag>") == kit_changelog(None) == "https://raw.githubusercontent.com/lividgreen/research-kit/main/CHANGELOG.md")
            if shutil.which("git"):
                with tempfile.TemporaryDirectory() as gt:
                    g, w = Path(gt).resolve() / "main", Path(gt).resolve() / "linked"
                    (g / "sub").mkdir(parents=True)
                    (g / "sub" / "f").write_text("x", encoding="utf-8")
                    git = lambda *a: subprocess.run(["git", "-C", str(g), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True)
                    git("init", "-q")
                    git("add", "-A")
                    git("commit", "-q", "-m", "x")
                    git("worktree", "add", "--detach", "-q", str(w))
                    expect("kit_main_tree answers None in the main work tree and in no work tree, and the main tree's counterpart from a linked one, a subdirectory keeping its prefix",
                           kit_main_tree(g) is None and kit_main_tree(root) is None and kit_main_tree(w) == g and kit_main_tree(w / "sub") == g / "sub",
                           f"{kit_main_tree(w)} {kit_main_tree(w / 'sub')}")
                    rec.write_text(json.dumps({"version": 2, "plugins": {"formal@research-kit": [
                        {"scope": "project", "projectPath": str(q), "installPath": str(root / "cache" / ver), "version": ver} for q in (g, g / "sub")]}}), encoding="utf-8")
                    expect("a linked work tree reads the main work tree's entry as its own, the entry's clause saying so, from its root and from a subdirectory of it",
                           all(f"formal@research-kit is installed at v{ver} (project scope, read for the main work tree {g / sub}, of which this root is a linked one)"
                               in kit_pins(w / sub, ver)["detail"] for sub in ("", "sub")), kit_pins(w / "sub", ver)["detail"])
                    expect("the main work tree reads the entry as its own, with no clause of the kind",
                           f"formal@research-kit is installed at v{ver} (project scope)" in kit_pins(g, ver)["detail"] and "linked" not in kit_pins(g, ver)["detail"])
                    installed(ver)
            rec.write_text(json.dumps({"version": 2, "plugins": {"formal@research-kit": [
                {"scope": "project", "projectPath": "/main/tree", "installPath": str(root / "cache" / ver), "version": ver}]}}), encoding="utf-8")
            expect("a stand-in for kit_main_tree is read where git is not on PATH, and with none a root has its own entry alone",
                   f"(project scope, read for the main work tree {Path('/main/tree')}, of which this root is a linked one)" in kit_pins(root, ver, main_tree=lambda r_: Path("/main/tree"))["detail"]
                   and "no plugin of research-kit is installed" in kit_pins(root, ver, main_tree=lambda r_: None)["detail"])
            installed(ver)
            expect("a remote rev is stated, and no rev-less claim made", f"the hooks pin rev v{ver}" in r["detail"] and "no hook pins" not in r["detail"], r["detail"])
            (root / ".pre-commit-config.yaml").write_text("repos:\n- repo: local\n  hooks:\n  - id: formal-check\n    language: system\n    entry: scripts/kit.py formal check\n", encoding="utf-8")
            r = kit_pins(root, ver, latest=lambda: ("v99.0.0", None))
            expect("local hooks running the kit's scripts are said to carry no rev; `repo: local` is no local repository",
                   "no hook pins the kit by `rev`; the hooks are local (`repo: local`) and run the kit's scripts, which no `rev` pins" in r["detail"]
                   and "local repository" not in r["detail"] and "the hooks pin rev" not in r["detail"], r["detail"])
            expect("local hooks are an upgrade step and no failure: one step replaces them with the kit's hooks pinned by rev, naming the entries and the tag, with no clause for writing them local",
                   not r["ok"] and len([c for c in r["commands"] if c.startswith("replace the local hooks `formal-check` in .pre-commit-config.yaml with the kit's, pinned by `rev`")]) == 1
                   and "`rev: v99.0.0`" in " ".join(r["commands"]) and "which follow the plugins" not in " ".join(r["commands"]), str(r["commands"]))
            (root / ".pre-commit-config.yaml").write_text("repos:\n- repo: local\n  hooks:\n  - id: prover-gate\n    language: system\n    entry: scripts/kit.py formal check\n", encoding="utf-8")
            hk = {it["item"]: it for it in probe(root)["project"]}["formal-check hook"]
            expect("a local hook whose entry runs `formal check` is the formal-check hook, whatever its id", hk["ok"] and "entry runs" in hk["detail"], hk["detail"])
            # the formal plugin on its own: the research setup's marker is no concern of the prover side
            flow_toml = (root / "flow.toml").read_text(encoding="utf-8") if (root / "flow.toml").is_file() else None
            try:
                (root / "flow.toml").write_text((flow_toml or "") + '\n[kit]\nrelease = "v99.0.0"\n', encoding="utf-8")
                rep = probe(root)
                expect("the probe reads no [kit] release and makes no setup proposal, whatever the research setup's marker says",
                       not any(it["item"] == "[kit] release" for it in rep["project"]) and not any(p["item"] == "setup" for p in rep["proposals"]))
                (root / "flow.toml").unlink()
                items = {it["item"]: it for it in probe(root)["project"]}
                expect("with no flow.toml the probe says the research setup is not there, as information: ok, absent, no proposal",
                       items["flow.toml"]["ok"] and items["flow.toml"]["need"] == "absent" and "works on its own" in items["flow.toml"]["detail"]
                       and "MISSING  flow.toml" not in render_probe(probe(root)))
            finally:
                if flow_toml is not None:
                    (root / "flow.toml").write_text(flow_toml, encoding="utf-8")
                elif (root / "flow.toml").is_file():
                    (root / "flow.toml").unlink()
            (root / ".pre-commit-config.yaml").write_text("# formal-check, research-kit\nrepos: []\n", encoding="utf-8")
            hk = {it["item"]: it for it in probe(root)["project"]}["formal-check hook"]
            expect("a config naming formal-check only in a comment has no formal-check hook", not hk["ok"], hk["detail"])
            (root / ".pre-commit-config.yaml").write_text("# research-kit\nrepos: []\n", encoding="utf-8")
            r = kit_pins(root, ver, latest=lambda: ("v99.0.0", None))
            expect("a config naming the kit only in a comment pins nothing, and claims no local hooks",
                   "no hook pins the kit by `rev`" in r["detail"] and "hooks are local" not in r["detail"], r["detail"])
        finally:
            if saved is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = saved
    with tempfile.TemporaryDirectory() as tmp:
        latex_scenarios(Path(tmp), expect)
    with tempfile.TemporaryDirectory() as tmp:
        init_scenarios(Path(tmp), expect)
    with tempfile.TemporaryDirectory() as tmp:
        lake_scenarios(Path(tmp).resolve(), expect)
    print(f"formal selftest: {'OK' if not bad else str(len(bad)) + ' FAILED: ' + '; '.join(bad)}")
    return 1 if bad else 0
