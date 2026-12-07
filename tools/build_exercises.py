"""Combine the four ARCH 507 exercises into one PDF of spreads with title spreads, plus web images.

Stages (run in order):
  python tools/build_exercises.py plan      -> renders/exercises/plan.json (sheets, spreads, page numbers, fix targets)
  python tools/build_exercises.py jsx       -> %TEMP%/aifonts/make.jsx  (Illustrator draws the title spreads, the concept
                                               and painting pages and the fix snippets, since it has Montserrat and
                                               Source Sans Pro through Adobe Fonts)
  (run make.jsx in Illustrator; it saves titles.pdf, sheets.pdf and fixes.pdf next to it)
  python tools/build_exercises.py assemble  -> assets/exercises/ARCH507_Exercises.pdf
  python tools/build_exercises.py web       -> assets/exercises/pages/*.jpg + data/exercises.json
  python tools/build_exercises.py json      -> data/exercises.json only (after editing section text)
Then python -I tools/build.py writes exercises/index.html.

Every PDF page is a spread. Single sheets (parti and ControlNet sheets, Form Transfer pages) are paired side by
side; boards that are already spread-sized stay as they are. Each parti set opens with a page naming its concept,
each Form Transfer set with a page showing the paintings the student worked from, as named on their boards.
A sheet left without a partner sits beside a blank page.

Student originals in Dropbox are only read. Fixes (template leftovers) are applied to copies: 'YOUR NAME'
headers and a name carried over from another student's template get the student's name, Frank's placeholder
questions become his questions, and template filler text is removed. Nothing else on any board is changed.
"""
import json, math, sys, re
from pathlib import Path
import pymupdf

SRC = Path(r"C:\Users\ishanpal\University of Michigan Dropbox\Ishan Pal Singh\TEACHING\ARCH 507 - GenAI\Assignments\Student Work")
ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "renders" / "exercises"
OUT = ROOT / "assets" / "exercises"
AIWORK = Path(r"C:\Users\ishanpal\AppData\Local\Temp\aifonts")  # no spaces, for Illustrator
PDF_NAME = "ARCH507_Exercises.pdf"

# slug, display name, header name (caps), folder
STUDENTS = {
    "jack-barbour": ("Jack Barbour", "JACK BARBOUR", "Jack Barbour"),
    "arushi-chopra": ("Arushi Chopra", "ARUSHI CHOPRA", "Arushi Chopra"),
    "angelica-facey": ("Angelica Facey", "ANGELICA FACEY", "Angelica Facey"),
    "leo-georges": ("Leo Georges", "LEO GEORGES", "Leo Georges"),
    "ravi-kumar": ("Ravi Kumar", "RAVI KUMAR", "Ravi Kumar"),
    "hua-lin": ("Hua Lin (Dylan)", "HUA LIN (DYLAN)", "Hua Lin (Dylan)"),
    "frank-michel": ("Frank Michel", "FRANK MICHEL", "Frank Michel"),
    "riley-montgomery": ("Riley Montgomery", "RILEY MONTGOMERY", "Riley Montgomery"),
    "michael-natinsky": ("Michael Natinsky", "MICHAEL NATINSKY", "Michael Natinsky"),
    "emily-naumann": ("Emily Naumann", "EMILY NAUMANN", "Emily Naumann"),
    "yewon-seo": ("Yewon Seo", "YEWON SEO", "Yewon Seo"),
    "jack-smith": ("Jack Smith", "JACK SMITH", "Jack Smith"),
    "tamer-tubishat": ("Tamer Tubishat", "TAMER TUBISHAT", "Tamer Tubishat"),
    "itamar-yahav": ("Itamar Yahav", "ITAMAR YAHAV", "Itamar Yahav"),
    "shuyang-zhang": ("Shuyang Zhang", "SHUYANG ZHANG", "Shuyang Zhang"),
}
SURNAME_ORDER = list(STUDENTS)  # dict above is already in surname order

# Assignment 1, in the concept order the user chose: (slug, term label, file)
PARTI = [
    ("angelica-facey", "Data Labelling", "AngelicaFacey_DataLabelling_PartiDiagram.pdf"),
    ("ravi-kumar", "Normalization", "RaviKumar_Normalization_PartiDiagram.pdf"),
    ("yewon-seo", "Tokens", "YewonSeo_Tokens_PartiDiagram.pdf"),
    ("frank-michel", "Vectors", "YourName_YourWord_PartiDiagramfrankv.pdf"),
    ("itamar-yahav", "Word Embeddings", "Itamar_Yahav_LLM_Parti_Diagram.pdf"),
    ("jack-barbour", "Neural Network", "Barbour_NeuralNetwork_Parti_Combined.pdf"),
    ("hua-lin", "Convolution", "Hua Lin_Convolution_PartiDiagram.pdf"),
    ("shuyang-zhang", "Attention", "ShuyangZhang_Attention_PartiDiagram.pdf"),
    ("tamer-tubishat", "Diffusion", "TamerTubishat_Diffusion_PartiDiagram.pdf"),
    ("jack-smith", "LoRA", "Jack Smith_LoRA_PartiDiagram.pdf"),
    ("riley-montgomery", "Hallucination", "RileyMontgomery_Hallucination_PartiDiagram.pdf"),
    ("leo-georges", "Alignment", "LeoGeorges_Allignment_PartiDiagram.pdf"),
    ("arushi-chopra", "Narrow AI", "ArushiChopra_NarrowAI_PartiDiagram.pdf"),
    ("michael-natinsky", "AGI", "Natinsky_AGI_PartiDiagram.pdf"),
    ("emily-naumann", "Turing Test", "Naumann_TuringTest_PartiDiagram.pdf"),
]
# Assignments 2-4 in surname order. Files listed in the order they appear.
TXT2IMG = {
    "jack-barbour": ["JackBarbour_TXT2IMG_GRAPH.pdf", "JackBarbour_TXT2IMG_GRAPH_2.pdf"],
    "arushi-chopra": ["ArushiChopra_TXT2IMG_GRAPH.pdf"],
    "angelica-facey": ["Angelica Facey_TXT2IMG_GRAPH.pdf", "Angelica Facey_TXT2IMG_GRAPH2.pdf"],
    "leo-georges": ["LeoGeorges_TXT2IMG_GRAPH.pdf", "LeoGeorges_TXT2IMG_GRAPH 2.13.pdf"],
    "ravi-kumar": ["RaviKumar_TXT2IMG_GRAPH.pdf", "RaviKumar_TXT2IMG_GRAPH_v2.pdf"],
    "hua-lin": ["HuaLin_TXT2IMG_GRAPH.pdf", "HuaLin_TXT2IMG2_GRAPH.pdf"],
    "frank-michel": ["YourName_TXT2IMG_GRAPH.pdf"],
    "riley-montgomery": ["RileyMontgomery_TXT2IMG_GRAPH.pdf", "RileyMontgomery_TXT2IMG_GRAPH_2.pdf"],
    "michael-natinsky": ["Natinsky_TXT2IMG_GRAPH.png", "Natinsky_TXT2IMG_GRAPH_v2.png"],
    "emily-naumann": ["EmilyNaumann_TXT2IMG_GRAPH.png", "EmilyNaumann_TXT2IMG_GRAPH_v2.pdf"],
    "yewon-seo": ["YewonSeo_TXT2IMG_GRAPH_1.pdf", "YewonSeo_TXT2IMG_GRAPH_2.pdf"],
    "jack-smith": ["JackSmith_TXT2IMG_GRAPH.pdf", "JackSmith_TXT2IMG_GRAPH-PART2.pdf"],
    "tamer-tubishat": ["TamerTubishat_TXT2IMG_GRAPH.pdf", "TamerTubishat_TXT2IMG_GRAPH_2.pdf"],
    "itamar-yahav": ["ItamarYahav_TXT2IMG_GRAPH_1.pdf", "Itamar_Yahav_TXT2IMG_GRAPH_2.pdf"],
    "shuyang-zhang": ["ShuyangZhang_TXT2IMG_GRAPH.pdf", "ShuyangZhang_TXT2IMG_GRAPH_2.pdf"],
}
CONTROLNET = {
    "jack-barbour": ["Barbour_ControlNet_GRAPH (1).pdf", "Barbour_ControlNet_Part2.jpg"],
    "arushi-chopra": ["ArushiChopra_ControlNet_GRAPH.pdf", "ArushiChopra_ControlNet_FakeScribblePreprocessor.pdf", "ArushiChopra_ControlNet_ColorPreprocessor.pdf"],
    "angelica-facey": ["AngelicaFacey_ControlNet_GRAPH.pdf", "AngelicaFacey_ControlNet_Metric3D-Depthmap.pdf"],
    "leo-georges": ["LeoGeorges_ControlNet_GRAPH.pdf", "LeoGeorges_ControlNet_ScribbleProcessor.pdf"],
    "ravi-kumar": ["RaviKumar_ControlNet_GRAPH.pdf", "RaviKumar_ControlNet_BAE-NormalMap.pdf"],
    "hua-lin": ["HuaLin_ControlNet_GRAPH.pdf", "HuaLin_ControlNet_NameOfControlNet.pdf"],
    "frank-michel": ["FrankMichel_ControlNet_GRAPH.pdf", "frankMichel_ControlNet_BinaryPreprocessor121.pdf"],
    "riley-montgomery": ["RileyMontgomery_ControlNet_GRAPH.pdf", "RileyMontgomery_ControlNet_LeReSDepthMapPreprocessor.pdf"],
    "michael-natinsky": ["Natinsky_ControlNet_GRAPH.pdf", "Natinsky_ControlNet_HEDPreprocessor.pdf"],
    "emily-naumann": ["Emily Naumann_ControlNet_GRAPH.pdf", "Emily Naumann_ControlNet_ImageLuminanceDetector GRAPH.pdf", "Emily Naumann_ControlNet_ImageLuminanceDetector.pdf"],
    "yewon-seo": ["YewonSeo_ControlNet_GRAPH.pdf", "YewonSeo_ControlNet_ImageIntensityDetector.pdf", "YewonSeo_ControlNet_Collection.pdf"],
    "jack-smith": ["JackSmith_ControlNet_GRAPH.pdf", "JackSmith_ControlNet_CannyEdgeDedection_GRAPH.pdf"],
    "tamer-tubishat": ["TamerTubishat_ControlNet_GRAPH.pdf", "TamerTubishat_ControlNet_SemSeg.pdf"],
    "itamar-yahav": ["ItamarYahav_ControlNet_GRAPH.pdf", "Itamar_ControlNet_PidiNetPreprocessor.pdf"],
    "shuyang-zhang": ["ShuyangZhang_ControlNet_GRAPH.pdf", "ShuyangZhang_ControlNet_6ControlNet.pdf"],
}
FORM = {  # latest submission only
    "jack-barbour": ["Barbour_FormTransferAssignemnt.pdf"],
    "arushi-chopra": ["Form2Form_ArushiChopra_updated.pdf"],
    "angelica-facey": ["Form2Form_Angelica Facey.pdf"],
    "leo-georges": ["LeoGeorges_Form2Form_3-20.pdf"],
    "ravi-kumar": ["RaviKumar_FormTransfer.pdf"],
    "hua-lin": ["txt+art 3.20- Hua Lin.pdf"],
    "frank-michel": ["FrankMichel_GENAI 3.pdf"],
    "riley-montgomery": ["RileyMontgomery_Form2Form.pdf"],
    "michael-natinsky": ["Natinsky_Assignment_4.pdf"],
    "emily-naumann": ["EmilyNaumann_GENAI.pdf"],
    "yewon-seo": ["GENAI_YewonSeo new.pdf"],
    "jack-smith": ["JackSmith-Form2form.pdf"],
    "tamer-tubishat": ["Form2Form_Tamer Tubishat_2.pdf"],
    "itamar-yahav": ["Itamar_Yahav_Assignment4_Redo.pdf"],
    "shuyang-zhang": ["Zhang_FormTransferAssignemnt2.pdf"],
}
# Filler to delete (file name -> list of (start words, end words or None)).
FILLER = {
    "YourName_YourWord_PartiDiagramfrankv.pdf": [("Insert sources here in Chicago Style.", None)],
    "ItamarYahav_TXT2IMG_GRAPH_1.pdf": [("In the analysis section,", "Evaluate how the system behaves.")],
    "RaviKumar_ControlNet_GRAPH.pdf": [("Lorem ipsum dolor sit amet,", None)],
    "ShuyangZhang_ControlNet_GRAPH.pdf": [("Insert here your analysis of your generation.", None)],
    "ArushiChopra_ControlNet_ColorPreprocessor.pdf": [("pending", None)],
}
# Frank's placeholder questions -> his questions (same font, size and position)
FRANK_Q = {
    "Question here (eg: What is vector?)": "What is a vector?",
    "Question here (eg: How does vector work?)": "How does a vector work?",
    "Question here (eg: How does thinking ‘move’ through vector?)": "How does thinking ‘move’ through vectors?",
}
# A header name carried over from another student's template (file -> wrong name)
WRONG_NAME = {"FrankMichel_GENAI 3.pdf": "ITAMAR YAHAV"}

# Form Transfer: the paintings each student worked from, as named on their own boards.
# (image xref in their Form Transfer PDF, artist, title). Where a board left the artist or
# title out, it was identified by reverse image search and checked against the museum record
# (2026-12-07): Barbour, Kumar, Lin, Naumann, Tubishat (his board also captions a Kelly
# print, but the image is Bolotowsky), Yahav, Zhang.
ART = {
    "jack-barbour": [(3, "Mark Rothko", "Untitled, 1952")],
    "arushi-chopra": [(254, "Agnes Martin", "Untitled, 1960"), (253, "Agnes Martin", "Eye Detail, 1998"), (252, "Agnes Martin", "Untitled, 1974")],
    "angelica-facey": [(67, "Bruno Munari", "Negativo - positivo, 1996")],
    "leo-georges": [(26, "Kazimir Malevich", "Morning in the Village After Snowstorm"), (25, "Kazimir Malevich", "Untitled"),
                    (24, "Kazimir Malevich", "Suprematist Composition")],
    "ravi-kumar": [(65, "László Moholy-Nagy", "Architecture (Eccentric Construction), ca. 1921"), (84, "László Moholy-Nagy", "K XVII, 1923"),
                   (90, "László Moholy-Nagy", "Z VIII, 1924"), (38, "László Moholy-Nagy", "Z IX, 1924")],
    "hua-lin": [(7289, "Ellsworth Kelly", "Colors for a Large Wall, 1951"), (7290, "Ellsworth Kelly", "La Combe III, 1951")],
    "frank-michel": [(86, "Sol LeWitt", "Untitled, 1983"), (88, "Sol LeWitt", "Untitled, 1982"), (87, "Sol LeWitt", "Incomplete Open Cube No. 5-6, 1974")],
    "riley-montgomery": [(751, "George Miller", "Modern Art Geometric Colorful Canvas Urban Landscape Contemporary Artwork"),
                         (766, "George Miller", "Waterlily Pond"),
                         (768, "George Miller", "Abstract Painting, Oil Painting, Original Painting, Living Room Art")],
    "michael-natinsky": [(62, "El Lissitzky", "Proun 30 T, 1920")],
    "emily-naumann": [(9, "Josef Albers", "Variant/Adobe: Settled, 1954")],
    "yewon-seo": [(107, "Andy Warhol", "Leonardo da Vinci, The Annunciation 1473, from the series Details of Renaissance Paintings, 1984")],
    "jack-smith": [(337, "Josef Albers", "Formulation: Articulation, 1972"), (338, "Anni Albers", "Rug Design for Child’s Room, 1928"),
                   (339, "Anni Albers", "Nylon Rug, 1959"), (340, "Anni Albers", "Rug Design for Child’s Room, 1928"),
                   (341, "Josef Albers", "Circle, 1933")],
    "tamer-tubishat": [(5, "Ilya Bolotowsky", "Blue Rectangles, 1953")],
    "itamar-yahav": [(156, "Donald Judd", "Untitled (Stack), 1967")],
    "shuyang-zhang": [(20, "Agnes Martin", "Mid Winter, ca. 1954")],
}

SECTIONS = [
    ("parti", 1, "Parti Diagrams", "How do you draw a concept?",
     "Each student took one key term from the vocabulary of AI and explained it in three parti diagrams, each answering a question about it. Reducing a complex idea to a single diagram forced them to understand it at its core, and to explain it to the class in the language of design."),
    ("txt2img", 2, "TXT2IMG", "What changes when one variable changes?",
     "With a fixed seed and a base prompt, students changed only two things: a setting such as steps or CFG, or a single word. As a grid, the images show what responds, what resists and where the model stops listening. The task was to judge how the system behaves, not which image is best."),
    ("controlnet", 3, "ControlNet", "How much of a drawing survives translation?",
     "ControlNet imposes the structure of an input, a model, sketch, render or photograph, on what the model makes. Students tested six ControlNet types at three strengths on one image, then each kept one, researched what it extracts and ignores, and redesigned the input as a drawing for machine perception."),
    ("form", 4, "Form Transfer", "Can a painting’s composition become architecture?",
     "Students chose a modernist artist whose work rests on simple forms and strong composition, and carried that logic, not its surface style, into architecture. Working in one mode, plan, section, elevation or perspective, they refined a scenography prompt until the model behaved like a disciplinary drawing tool."),
]
COVER = ("Exercises", "How do you read a model before designing with it?",
         "Before the final project, the seminar moved through four exercises, from literacy to testing to locating agency. Students drew the vocabulary of AI, probed how a model responds to words, steered it with images, and finally used it as a disciplinary drawing tool.")
NOTE = ("Boards are reproduced as submitted. Template leftovers were corrected: placeholder and carried-over names, "
        "Frank Michel’s placeholder questions and filler text.")

SHEET = (594.0, 846.0)        # parti / ControlNet sheet; two make a 1188 x 846 spread
TABLOID = (792.0, 1224.0)     # Form Transfer page; two make a 1584 x 1224 spread
SPREAD = (1188.0, 846.0)      # title spreads


def same(a, b):
    return abs(a[0] - b[0]) < 2 and abs(a[1] - b[1]) < 2


def is_half(size):
    return same(size, SHEET) or same(size, TABLOID)


def src_pages(path):
    """Yield (kind, page_index_or_None, size) for one source file."""
    p = SRC / path
    if p.suffix.lower() in (".png", ".jpg", ".jpeg"):
        im = pymupdf.open(p)
        w, h = im[0].rect.width, im[0].rect.height
        return [("img", None, (1188.0, round(1188.0 * h / w, 2)))]
    d = pymupdf.open(p)
    return [("pdf", i, (pg.rect.width, pg.rect.height)) for i, pg in enumerate(d) if pg.rect.width > 100]


def art_layout(slug):
    """Painting page: the student's source paintings, small and centred, with artist and title captions."""
    works = ART[slug]
    path = f"{STUDENTS[slug][2]}/{FORM[slug][0]}"
    d = pymupdf.open(SRC / path)
    W, H = TABLOID
    n = len(works)
    box = 150 if n == 1 else (130 if n <= 3 else 110)
    cols = min(n, 3); rows = math.ceil(n / cols)
    cellw, gapx, gapy, caph = 150, 24, 22, 40
    artists = {a for _, a, _ in works}
    shared = n > 1 and len(artists) == 1 and None not in artists
    lines = []
    for _, a, t in works:
        ls = []
        if t:
            ls.append([t, "Montserrat-Italic"])
        if a and not shared:
            ls.append([a, "Montserrat-Regular"])
        lines.append(ls)
    rowh = box + (10 + caph if any(lines) else 0)
    footer = 18 if shared else 0
    bh = rows * rowh + (rows - 1) * gapy + footer
    y0 = H / 2 - bh / 2
    imgs, caps = [], []
    for i, (xref, a, t) in enumerate(works):
        r, c = divmod(i, cols)
        k = min(cols, n - r * cols)
        cx0 = W / 2 - (k * cellw + (k - 1) * gapx) / 2 + c * (cellw + gapx)
        ry = y0 + r * (rowh + gapy)
        iw, ih = int(d.xref_get_key(xref, "Width")[1]), int(d.xref_get_key(xref, "Height")[1])
        s = min(box / iw, box / ih)
        w, h = iw * s, ih * s
        x0 = cx0 + (cellw - w) / 2
        imgs.append({"xref": xref, "rect": [x0, ry + box - h, x0 + w, ry + box]})
        if lines[i]:
            caps.append({"rect": [cx0, ry + box + 10, cx0 + cellw, ry + box + 10 + caph], "lines": lines[i]})
    if shared:
        caps.append({"rect": [W / 2 - 200, y0 + bh - footer + 6, W / 2 + 200, y0 + bh + 12], "lines": [[works[0][1], "Montserrat-Regular"]]})
    return {"file": path, "imgs": imgs, "caps": caps}


def plan():
    """Sheets (single pages, in order) and the spreads they are paired into. Contents page numbers are spreads."""
    sheets, runs = [], []
    def add(spec):
        sheets.append(spec); return len(sheets)
    runs.append({"section": "cover", "slug": None, "term": None, "sheets": [add({"kind": "title", "section": "cover", "size": list(SPREAD)})]})
    for key, num, *_ in SECTIONS:
        runs.append({"section": key, "slug": None, "term": None, "sheets": [add({"kind": "title", "section": key, "size": list(SPREAD)})]})
        if key == "parti":
            seq = [(slug, term, [f]) for slug, term, f in PARTI]
        else:
            table = {"txt2img": TXT2IMG, "controlnet": CONTROLNET, "form": FORM}[key]
            seq = [(slug, None, table[slug]) for slug in SURNAME_ORDER]
        for slug, term, files in seq:
            run = []
            if key == "parti":   # a page naming the concept, left of the first sheet
                run.append(add({"kind": "concept", "section": key, "slug": slug, "term": term, "size": list(SHEET)}))
            if key == "form":    # the paintings the student worked from, left of their first page
                run.append(add({"kind": "art", "section": key, "slug": slug, "size": list(TABLOID), "art": art_layout(slug)}))
            for f in files:
                path = f"{STUDENTS[slug][2]}/{f}"
                for kind, idx, size in src_pages(path):
                    run.append(add({"kind": kind, "file": path, "page": idx, "size": list(size), "section": key, "slug": slug}))
            runs.append({"section": key, "slug": slug, "term": term, "sheets": run})
    spreads, toc = [], {}
    for r in runs:
        ss, i, first = r["sheets"], 0, None
        while i < len(ss):
            a = sheets[ss[i] - 1]
            if is_half(a["size"]):
                if i + 1 < len(ss) and same(sheets[ss[i + 1] - 1]["size"], a["size"]):
                    pair = [ss[i], ss[i + 1]]; i += 2
                else:   # no partner: a blank page of the same size
                    pair = [ss[i], add({"kind": "blank", "section": r["section"], "slug": r["slug"], "size": a["size"]})]; i += 1
                size = [a["size"][0] * 2, a["size"][1]]
            else:
                pair, size = [ss[i]], a["size"]; i += 1
            spreads.append({"sheets": pair, "size": size, "section": r["section"], "slug": r["slug"],
                            "kind": "title" if a["kind"] == "title" else "board"})
            first = first or len(spreads)
        if r["slug"] is None:
            if r["section"] != "cover":
                toc[r["section"]] = {"start": first, "entries": []}
        else:
            toc[r["section"]]["entries"].append({"slug": r["slug"], "name": STUDENTS[r["slug"]][0], "term": r["term"], "page": first})
    # fix targets (page = sheet number)
    fixes = []
    for n, spec in enumerate(sheets, 1):
        if spec["kind"] != "pdf":
            continue
        d = pymupdf.open(SRC / spec["file"]); pg = d[spec["page"]]
        fname = Path(spec["file"]).name
        for probe in ["YOUR NAME"] + ([WRONG_NAME[fname]] if fname in WRONG_NAME else []):
            for r in pg.search_for(probe):
                span = span_at(pg, r)
                fixes.append({"page": n, "type": "replace", "rect": list(r), "text": STUDENTS[spec["slug"]][1],
                              "font": span["font"], "size": span["size"], "align": "right",
                              "x": r.x1, "y": span["origin"][1], "pagesize": spec["size"]})
        if fname == "YourName_YourWord_PartiDiagramfrankv.pdf":
            for old, new in FRANK_Q.items():
                for r in pg.search_for(old):
                    span = span_at(pg, r)
                    fixes.append({"page": n, "type": "replace", "rect": list(r), "text": new,
                                  "font": span["font"], "size": span["size"], "align": "left",
                                  "x": r.x0, "y": span["origin"][1], "pagesize": spec["size"]})
        for start, end in FILLER.get(fname, []):
            for r in phrase_rects(pg, start, end):
                fixes.append({"page": n, "type": "remove", "rect": list(r)})
    WORK.mkdir(parents=True, exist_ok=True)
    json.dump({"sheets": sheets, "spreads": spreads, "toc": toc, "fixes": fixes}, open(WORK / "plan.json", "w"), indent=1)
    blanks = sum(s["kind"] == "blank" for s in sheets)
    print(f"{len(sheets)} sheets -> {len(spreads)} spreads ({blanks} blank halves); "
          f"fixes: {sum(f['type'] == 'replace' for f in fixes)} replacements, {sum(f['type'] == 'remove' for f in fixes)} removals")
    for k, v in toc.items():
        print(k, v["start"], [(e["name"], e["page"]) for e in v["entries"]])


def span_at(pg, r):
    best = None
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                sr = pymupdf.Rect(s["bbox"])
                if sr.intersects(r) and (best is None or (sr & r).get_area() > (pymupdf.Rect(best["bbox"]) & r).get_area()):
                    best = s
    return best


def phrase_rects(pg, start, end):
    """Rects of the words from `start` phrase through `end` phrase (or just `start`)."""
    words = pg.get_text("words")
    toks = [w[4] for w in words]
    s_t = start.split(); e_t = end.split() if end else None
    out = []
    for i in range(len(toks) - len(s_t) + 1):
        if toks[i:i + len(s_t)] == s_t:
            j = i + len(s_t)
            if e_t:
                k = next(k for k in range(i, len(toks)) if toks[k:k + len(e_t)] == e_t)
                j = k + len(e_t)
            out += [pymupdf.Rect(w[:4]) for w in words[i:j]]
    return out


# ---------------------------------------------------------------- Illustrator
GREEN = (138, 255, 46)   # template dashed-line green (0.541, 1.0, 0.18)

def diagrams():
    """Circle diagrams per title spread, drawn in 594 x 846 page coordinates (y down), scaled up by spread_diagram()."""
    D = {}
    def C(x, y, r, label="", size=6.7, stroke=None): return {"x": x, "y": y, "r": r, "label": label, "size": size, "stroke": stroke}
    # cover: four exercises
    main = [C(128, 212, 60, "Parti\nDiagrams", 13), C(248, 310, 60, "TXT2IMG", 13), C(368, 408, 60, "ControlNet", 13), C(478, 490, 56, "Form\nTransfer", 13)]
    sats = [C(70, 145, 26, "Literacy"), C(312, 228, 26, "Testing"), C(300, 476, 26, "Agency"), C(538, 418, 25, "Translation", 6)]
    D["cover"] = {"circles": main + sats, "links": [(main[i], main[i + 1]) for i in range(3)]}
    # parti: three groups of five terms
    groups = [("Data", 165, 252, [120, 165, -150, -105, -60]), ("Model", 297, 432, [180, 140, 90, 40, 0]), ("Behavior", 430, 252, [60, 15, -30, -75, -120])]
    terms = ["Data\nLabelling", "Normal-\nization", "Tokens", "Vectors", "Word\nEmbeddings", "Neural\nNetwork", "Convolution", "Attention", "Diffusion", "LoRA",
             "Halluci-\nnation", "Alignment", "Narrow AI", "AGI", "Turing\nTest"]
    radii = [31, 30, 27, 27, 33, 30, 33, 30, 29, 25, 30, 30, 29, 25, 28]
    circles, seq = [], []
    for g, (name, gx, gy, angs) in enumerate(groups):
        circles.append(C(gx, gy, 58, name, 20))
        for k, a in enumerate(angs):
            i = g * 5 + k
            c = C(gx + 92 * math.cos(math.radians(a)), gy + 92 * math.sin(math.radians(a)), radii[i], terms[i], 6.7)
            circles.append(c); seq.append(c)
    D["parti"] = {"circles": circles, "links": [(seq[i], seq[i + 1], -1 if i == 4 else 1) for i in range(14)]}
    # txt2img
    prompt = C(128, 330, 72, "Prompt", 20); grid = C(445, 318, 86, "", 0)
    var = [C(292, 205, 31, "Steps"), C(305, 318, 31, "CFG"), C(292, 431, 31, "One word")]
    D["txt2img"] = {"circles": [prompt, C(92, 243, 27, "Seed\n(fixed)"), C(70, 410, 27, "Model"), grid,
                                C(392, 432, 27, "Sensitive"), C(470, 446, 27, "Resistant"), C(530, 398, 27, "Stops\nresponding")] + var,
                    "links": [(prompt, v) for v in var] + [(v, grid) for v in var],
                    "matrix": {"x": 445, "y": 305, "n": 5, "cell": 9, "gap": 4}, "grid_label": (445, 362, "Grid")}
    # controlnet
    inp = C(122, 228, 64, "Input", 20); pre = C(282, 190, 40, "Pre-\nprocessor", 8.5); cmap = C(318, 318, 40, "Control\nmap", 8.5)
    model = C(448, 405, 80, "Model", 20); outp = C(190, 438, 50, "Output", 13)
    D["controlnet"] = {"circles": [inp, C(62, 160, 21, "Sketch"), C(46, 230, 21, "Model"), C(70, 296, 21, "Photo"), C(150, 152, 21, "Render"),
                                   pre, cmap, model, C(394, 316, 27, "Prompt"), C(532, 340, 27, "Strength"), C(520, 478, 24, "Seed\n(fixed)"), outp],
                       "links": [(inp, pre), (pre, cmap), (cmap, model), (model, outp), (outp, inp)]}
    # form transfer
    art = C(128, 225, 66, "Artwork", 20); cn = C(300, 292, 38, "ControlNet", 7.5); scen = C(150, 438, 48, "Scenography\nprompt", 8)
    arch = C(440, 395, 84, "Architecture", 15)
    D["form"] = {"circles": [art, C(66, 152, 26, "Simple\nforms"), C(196, 158, 30, "Composition"), cn, scen, arch,
                             C(405, 302, 22, "Plan"), C(512, 308, 24, "Section"), C(534, 418, 26, "Elevation"), C(470, 494, 28, "Perspective")],
                 "links": [(art, cn), (cn, arch), (scen, arch), (arch, scen)]}
    return D


def spread_diagram(G, box=(60, 150, 860, 790)):
    """Scale a page diagram up so it runs across the title spread, left of the text column."""
    cs = G["circles"]
    x0 = min(c["x"] - c["r"] for c in cs); x1 = max(c["x"] + c["r"] for c in cs)
    y0 = min(c["y"] - c["r"] for c in cs); y1 = max(c["y"] + c["r"] for c in cs)
    s = min((box[2] - box[0]) / (x1 - x0), (box[3] - box[1]) / (y1 - y0))
    ox = box[0] + ((box[2] - box[0]) - (x1 - x0) * s) / 2 - x0 * s
    oy = box[1] + ((box[3] - box[1]) - (y1 - y0) * s) / 2 - y0 * s
    for c in cs:   # the link endpoints are these same dicts
        c.update(x=ox + c["x"] * s, y=oy + c["y"] * s, r=c["r"] * s, size=c["size"] * s)
    if "matrix" in G:
        m = G["matrix"]; m.update(x=ox + m["x"] * s, y=oy + m["y"] * s, cell=m["cell"] * s, gap=m["gap"] * s)
        gx, gy, gt = G["grid_label"]; G["grid_label"] = [ox + gx * s, oy + gy * s, gt, 13 * s]
    G["scale"] = s
    return G


def jsx():
    P = json.load(open(WORK / "plan.json"))
    toc = P["toc"]
    D = {k: spread_diagram(G) for k, G in diagrams().items()}
    titles = [{"key": "cover", "kicker": "ARCH 507  |  Generative AI: Thinking and Designing with Machine Intelligence  |  Winter 2026",
               "title": COVER[0], "question": COVER[1], "desc": COVER[2],
               "rows": [[str(toc[k]["start"]), f"{num}  {title}"] for k, num, title, *_ in SECTIONS],
               "students": [STUDENTS[s][0] for s in SURNAME_ORDER], "note": NOTE, "diagram": D["cover"]}]
    for key, num, title, q, desc in SECTIONS:
        rows = [[str(e["page"]), f"{e['term']}, {e['name']}" if e["term"] else e["name"]] for e in toc[key]["entries"]]
        titles.append({"key": key, "kicker": f"Exercise {num:02d}", "title": title, "question": q, "desc": desc, "rows": rows, "diagram": D[key]})
    for t in titles:
        t["diagram"]["links"] = [list(l) + [1] * (3 - len(l)) for l in t["diagram"]["links"]]
    extra = [{"kind": "concept", "size": s["size"], "term": s["term"]} if s["kind"] == "concept" else
             {"kind": "art", "size": s["size"], "caps": s["art"]["caps"]}
             for s in P["sheets"] if s["kind"] in ("concept", "art")]
    fixes = [f for f in P["fixes"] if f["type"] == "replace"]
    js = JSX_TEMPLATE.replace("__DATA__", json.dumps({"titles": titles, "extra": extra, "fixes": fixes, "green": GREEN,
                                                     "out": str(AIWORK).replace("\\", "/")}))
    AIWORK.mkdir(exist_ok=True)
    (AIWORK / "make.jsx").write_text(js, "utf-8")
    print("wrote", AIWORK / "make.jsx", len(titles), "title spreads,", len(extra), "concept/painting pages,", len(fixes), "fix snippets")


JSX_TEMPLATE = r"""
#target illustrator
app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
var D = __DATA__;
function rgb(r,g,b){var c=new RGBColor();c.red=r;c.green=g;c.blue=b;return c;}
var BLACK=rgb(0,0,0), WHITE=rgb(255,255,255), GREEN=rgb(D.green[0],D.green[1],D.green[2]);
function F(n){return app.textFonts.getByName(n);}
function ptext(doc, ox, oy, x, y, s, font, size, color, just){
  var t = doc.textFrames.pointText([ox + x, oy - y]);
  t.contents = s;
  var a = t.textRange.characterAttributes; a.textFont = F(font); a.size = size; a.fillColor = color;
  if (just) { t.textRange.paragraphAttributes.justification = just; }
  return t;
}
function line(doc, ox, oy, x1, y1, x2, y2, w, color){
  var p = doc.pathItems.add(); p.setEntirePath([[ox+x1, oy-y1],[ox+x2, oy-y2]]);
  p.filled=false; p.stroked=true; p.strokeColor=color||BLACK; p.strokeWidth=w; return p;
}
function cross(doc, ox, oy, x, y, color){ line(doc,ox,oy,x,y-6.85,x,y+6.85,1,color); line(doc,ox,oy,x-6.85,y,x+6.85,y,1,color); }
function area(doc, ox, oy, r, lines, size, lead, color, just){
  // r = [x0, y0, x1, y1] (y down); lines = [[text, font], ...], one paragraph each
  var b = doc.pathItems.rectangle(oy - r[1], ox + r[0], r[2] - r[0], r[3] - r[1]); b.filled=false; b.stroked=false;
  var t = doc.textFrames.areaText(b), s = [];
  for (var i=0;i<lines.length;i++) s.push(lines[i][0]);
  t.contents = s.join("\r");
  var a = t.textRange.characterAttributes; a.size=size; a.autoLeading=false; a.leading=lead; a.fillColor=color;
  t.textRange.paragraphAttributes.justification = just || Justification.LEFT;
  for (var k=0;k<lines.length;k++) t.paragraphs[k].characterAttributes.textFont = F(lines[k][1]);
  try { t.firstBaseline = FirstBaselineType.LEADING; } catch(e) {}
  return t;
}
// title spreads are the template's colours flipped: white circles with black labels on black
function circle(doc, ox, oy, c){
  var e = doc.pathItems.ellipse(oy - (c.y - c.r), ox + c.x - c.r, 2*c.r, 2*c.r);
  e.filled=true; e.fillColor=WHITE; e.stroked=true; e.strokeColor=BLACK; e.strokeWidth = Math.max(0.74, Math.min(1.95, c.r/45));
  return e;
}
function label(doc, ox, oy, c){
  if (!c.label) return;
  var lines = c.label.split("\n"), lead = c.size*1.15;
  var y0 = c.y + c.size*0.36 - (lines.length-1)*lead/2;
  for (var i=0;i<lines.length;i++) ptext(doc, ox, oy, c.x, y0 + i*lead, lines[i], "Montserrat-Light", c.size, BLACK, Justification.CENTER);
}
function link(doc, ox, oy, a, b, sign, S){
  // dashed curve from the edge of a to the edge of b, bowed to the left of the direction
  var dx=b.x-a.x, dy=b.y-a.y, L=Math.sqrt(dx*dx+dy*dy), ux=dx/L, uy=dy/L;
  var bow = 0.22*L*(sign||1), nx=-uy, ny=ux;
  var mx=(a.x+b.x)/2+nx*bow, my=(a.y+b.y)/2+ny*bow;
  function bez(t){var s=1-t;return [s*s*a.x+2*s*t*mx+t*t*b.x, s*s*a.y+2*s*t*my+t*t*b.y];}
  function inside(p,c){var X=p[0]-c.x,Y=p[1]-c.y;return Math.sqrt(X*X+Y*Y)<c.r+3*S;}
  var pts=[], N=100;
  for (var i=0;i<=N;i++){var p=bez(i/N); if(!inside(p,a)&&!inside(p,b)) pts.push(p);}
  if (pts.length<3) return;
  var path=doc.pathItems.add(), arr=[];
  for (var j=0;j<pts.length;j++) arr.push([ox+pts[j][0], oy-pts[j][1]]);
  path.setEntirePath(arr); path.filled=false; path.stroked=true; path.strokeColor=GREEN; path.strokeWidth=1.187*S;
  path.strokeDashes=[4.749*S,4.749*S];
  var e=pts[pts.length-1], q=pts[pts.length-3], ax=e[0]-q[0], ay=e[1]-q[1], al=Math.sqrt(ax*ax+ay*ay); ax/=al; ay/=al;
  var px=-ay, py=ax, len=6.5*S, wid=4*S;
  var h=doc.pathItems.add();
  h.setEntirePath([[ox+e[0],oy-e[1]],[ox+e[0]-ax*len+px*wid,oy-(e[1]-ay*len+py*wid)],[ox+e[0]-ax*len*0.6,oy-(e[1]-ay*len*0.6)],[ox+e[0]-ax*len-px*wid,oy-(e[1]-ay*len-py*wid)]]);
  h.closed=true; h.filled=true; h.fillColor=GREEN; h.stroked=false;
}
function titleSpread(doc, ox, oy, T){
  var W=1188, H=846, i;
  var bg = doc.pathItems.rectangle(oy, ox, W, H); bg.filled=true; bg.fillColor=BLACK; bg.stroked=false;
  cross(doc,ox,oy,W-34.9,35.1,WHITE); cross(doc,ox,oy,35.3,H-35.0,WHITE);
  ptext(doc,ox,oy,35,44,T.kicker,"Montserrat-Regular",9,WHITE);
  ptext(doc,ox,oy,35,88,T.title,"SourceSansPro-Black",40,WHITE);
  ptext(doc,ox,oy,35,114,T.question,"Montserrat-Italic",15,WHITE);
  // diagram across the spread
  var G=T.diagram, S=G.scale;
  for (i=0;i<G.circles.length;i++) circle(doc,ox,oy,G.circles[i]);
  if (G.matrix){ var m=G.matrix, w=m.n*m.cell+(m.n-1)*m.gap, x0=m.x-w/2, y0=m.y-w/2;
    for (var r=0;r<m.n;r++) for (var c=0;c<m.n;c++){ var s=doc.pathItems.rectangle(oy-(y0+r*(m.cell+m.gap)), ox+x0+c*(m.cell+m.gap), m.cell, m.cell); s.filled=true; s.fillColor=BLACK; s.stroked=false; }
    ptext(doc,ox,oy,G.grid_label[0],G.grid_label[1],G.grid_label[2],"Montserrat-Light",G.grid_label[3],BLACK,Justification.CENTER); }
  for (i=0;i<G.links.length;i++) link(doc,ox,oy,G.links[i][0],G.links[i][1],G.links[i][2],S);
  for (i=0;i<G.circles.length;i++) label(doc,ox,oy,G.circles[i]);
  // text column on the right page
  var x=900, xr=W-34.9, y;
  ptext(doc,ox,oy,x,150,"Description","SourceSansPro-Black",10,WHITE);
  area(doc,ox,oy,[x,158,xr,330],[[T.desc,"Montserrat-Regular"]],9.5,12.5,WHITE);
  y = 350;
  ptext(doc,ox,oy,x,y,"Contents","SourceSansPro-Black",10,WHITE); y += 20;
  for (i=0;i<T.rows.length;i++){
    ptext(doc,ox,oy,x+16,y,T.rows[i][0],"Montserrat-Bold",8.5,WHITE,Justification.RIGHT);
    ptext(doc,ox,oy,x+24,y,T.rows[i][1],"Montserrat-Regular",8.5,WHITE); y += 13;
  }
  if (T.students){
    y += 16; ptext(doc,ox,oy,x,y,"Students","SourceSansPro-Black",10,WHITE); y += 20;
    for (i=0;i<T.students.length;i++){ ptext(doc,ox,oy,x,y,T.students[i],"Montserrat-Regular",8.5,WHITE); y += 12; }
  }
  if (T.note){
    var nt = area(doc,ox,oy,[x,772,xr,800],[["Note: " + T.note,"Montserrat-Italic"]],6,7.5,WHITE);
    for (i=0;i<5;i++) nt.textRange.characters[i].characterAttributes.textFont = F("Montserrat-Bold");
  }
}
function conceptPage(doc, ox, oy, E){
  // left of a student's first parti sheet: the template's crosshairs and the concept, small and centred
  cross(doc,ox,oy,559.1,35.1,BLACK); cross(doc,ox,oy,35.3,811.0,BLACK);
  ptext(doc,ox,oy,297,426.6,E.term,"Montserrat-Regular",10,BLACK,Justification.CENTER);
}
function artPage(doc, ox, oy, E){
  // left of a student's first Form Transfer page: crosshair as on the template's left pages, captions
  // (the paintings themselves are placed afterwards, from the student's PDF)
  cross(doc,ox,oy,36,1188,BLACK);
  for (var i=0;i<E.caps.length;i++) area(doc,ox,oy,E.caps[i].rect,E.caps[i].lines,7,9,BLACK,Justification.CENTER);
}
function saveAll(doc, path){
  var o = new PDFSaveOptions(); o.compatibility = PDFCompatibility.ACROBAT7; o.preserveEditability=false; o.viewAfterSaving=false;
  o.generateThumbnails=false; o.artboardRange = "";
  doc.saveAs(new File(path), o);
  doc.close(SaveOptions.DONOTSAVECHANGES);
}
// lays artboards out in rows on the canvas; returns [ox, oy] for the next one
function Placer(doc){ this.doc=doc; this.x=-7500; this.y=7500; this.rowh=0; this.n=0; }
Placer.prototype.add = function(W, H){
  if (this.x + W > 7500) { this.x = -7500; this.y -= this.rowh + 100; this.rowh = 0; }
  var r=[this.x, this.y, this.x+W, this.y-H], o=[this.x, this.y];
  if (this.n==0) this.doc.artboards[0].artboardRect = r; else this.doc.artboards.add(r);
  this.n++; this.x += W + 100; this.rowh = Math.max(this.rowh, H);
  return o;
};
var log = new File(D.out + "/make.log"); log.open("w");
try {
  var doc = app.documents.add(DocumentColorSpace.RGB, 1188, 846), pl = new Placer(doc), o;
  for (var i=0;i<D.titles.length;i++){ o = pl.add(1188, 846); titleSpread(doc, o[0], o[1], D.titles[i]); }
  saveAll(doc, D.out + "/titles.pdf");
  log.writeln("titles ok");
  var sd = app.documents.add(DocumentColorSpace.RGB, 594, 846), ps = new Placer(sd);
  for (var k=0;k<D.extra.length;k++){
    var E = D.extra[k]; o = ps.add(E.size[0], E.size[1]);
    if (E.kind == "concept") conceptPage(sd, o[0], o[1], E); else artPage(sd, o[0], o[1], E);
  }
  saveAll(sd, D.out + "/sheets.pdf");
  log.writeln("sheets ok");
  // fix snippets: one artboard per fix, same size as the target page
  var fd = app.documents.add(DocumentColorSpace.RGB, 594, 846), pf = new Placer(fd);
  for (var j=0;j<D.fixes.length;j++){
    var f=D.fixes[j]; o = pf.add(f.pagesize[0], f.pagesize[1]);
    ptext(fd, o[0], o[1], f.x, f.y, f.text, f.font, f.size, BLACK, f.align=="right"?Justification.RIGHT:Justification.LEFT);
  }
  saveAll(fd, D.out + "/fixes.pdf");
  log.writeln("fixes ok");
} catch(e) { log.writeln("ERROR " + e + " line " + e.line); }
log.close();
"""


def page_props(doc, page):
    """Optional-content names on a page's resources: {"MC0": xref, ...}."""
    kind, val = doc.xref_get_key(page.xref, "Resources/Properties")
    if kind == "xref":
        val = doc.xref_object(int(val.split()[0]), compressed=True)
    return {k: int(x) for k, x in re.findall(r"/(\w+)\s+(\d+)\s+0\s+R", val or "")}


def image_bytes(doc, xref):
    """An image from a student's PDF as RGB JPEG bytes (no edits)."""
    pix = pymupdf.Pixmap(doc, xref)
    if pix.alpha:
        pix = pymupdf.Pixmap(pix, 0)
    if pix.colorspace is None or pix.colorspace.n != 3:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    return pix.tobytes("jpeg", jpg_quality=92)


OFF_TAG = "~hidden"

def assemble():
    P = json.load(open(WORK / "plan.json"))
    sheets, spreads = P["sheets"], P["spreads"]
    titles = pymupdf.open(AIWORK / "titles.pdf")
    extra = pymupdf.open(AIWORK / "sheets.pdf")
    fixes = pymupdf.open(AIWORK / "fixes.pdf")
    order = ["cover"] + [s[0] for s in SECTIONS]
    by_sheet = {}
    for f in P["fixes"]:
        by_sheet.setdefault(f["page"], []).append(f)
    # 1) every sheet as its own page, with fixes applied
    single, where = pymupdf.open(), {}
    snip = k_extra = 0
    cache = {}
    # Copying a page drops the source's layer settings, so hidden layers (the template's "Guides")
    # would show. Collect every layer and remember the ones that were off.
    ocg_all, ocg_off = [], []
    for n, spec in enumerate(sheets, 1):
        kind = spec["kind"]
        if kind == "title":
            continue
        w, h = spec["size"]
        if kind == "img":
            pg = single.new_page(width=w, height=h)
            pg.insert_image(pg.rect, filename=str(SRC / spec["file"]))
        elif kind == "blank":
            single.new_page(width=w, height=h)
        elif kind in ("concept", "art"):
            single.insert_pdf(extra, from_page=k_extra, to_page=k_extra); k_extra += 1
            if kind == "art":
                pg, A = single[-1], spec["art"]
                src = pymupdf.open(SRC / A["file"])
                for im in A["imgs"]:
                    pg.insert_image(pymupdf.Rect(im["rect"]), stream=image_bytes(src, im["xref"]))
        else:
            src = cache.get(spec["file"]) or pymupdf.open(SRC / spec["file"])
            cache = {spec["file"]: src}
            single.insert_pdf(src, from_page=spec["page"], to_page=spec["page"])
            pg = single[-1]
            src_ocgs = src.get_ocgs()
            if src_ocgs:
                src_props = page_props(src, src[spec["page"]])
                for key, ox in page_props(single, pg).items():
                    sx = src_props.get(key)
                    if sx in src_ocgs and ox not in ocg_all:
                        ocg_all.append(ox)
                        if not src_ocgs[sx]["on"]:
                            ocg_off.append(ox)
            fl = by_sheet.get(n, [])
            if fl:
                for f in fl:
                    pg.add_redact_annot(pymupdf.Rect(f["rect"]), fill=False)
                pg.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
                for f in fl:
                    if f["type"] == "replace":
                        # fixes.pdf pages follow the order of replacement fixes in plan.json
                        pg.show_pdf_page(pg.rect, fixes, snip, overlay=True); snip += 1
        where[n] = len(single) - 1
        if n % 50 == 0:
            print("sheet", n, flush=True)
    assert snip == len(fixes), (snip, len(fixes))
    assert k_extra == len(extra), (k_extra, len(extra))
    # tag the hidden layers by name, so they can be found again once the pages are copied into spreads
    for x in ocg_off:
        single.xref_set_key(x, "Name", pymupdf.get_pdf_str(single.xref_get_key(x, "Name")[1] + OFF_TAG))
    print("compressing images...", flush=True)
    single.rewrite_images(dpi_threshold=180, dpi_target=150, quality=78)
    # 2) spreads
    out = pymupdf.open()
    for sp in spreads:
        ks = sp["sheets"]
        if sp["kind"] == "title":
            t = order.index(sp["section"])
            out.insert_pdf(titles, from_page=t, to_page=t)
        elif len(ks) == 1:
            out.insert_pdf(single, from_page=where[ks[0]], to_page=where[ks[0]])
        else:
            W, H = sp["size"]
            pg = out.new_page(width=W, height=H); x = 0
            for k in ks:
                w, h = sheets[k - 1]["size"]
                pg.show_pdf_page(pymupdf.Rect(x, 0, x + w, h), single, where[k]); x += w
    layers, hidden = [], []
    for x in range(1, out.xref_length()):
        if out.xref_get_key(x, "Type") == ("name", "/OCG"):
            layers.append(x)
            name = out.xref_get_key(x, "Name")[1]
            if name.endswith(OFF_TAG):
                hidden.append(x)
                out.xref_set_key(x, "Name", pymupdf.get_pdf_str(name[:-len(OFF_TAG)]))
    if layers:
        refs = lambda xs: " ".join(f"{x} 0 R" for x in xs)
        out.xref_set_key(out.pdf_catalog(), "OCProperties",
                         f"<</OCGs [{refs(layers)}] /D <</Order [{refs(layers)}] /OFF [{refs(hidden)}]>>>>")
    print(f"layers: {len(layers)}, hidden: {len(hidden)} (tagged {len(ocg_off)})", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / PDF_NAME
    out.set_metadata({"title": "ARCH 507 Generative AI: Exercises", "subject": "Winter 2026, Taubman College, University of Michigan"})
    out.save(dest, garbage=4, deflate=True, use_objstms=1)
    print(dest, round(dest.stat().st_size / 1e6, 1), "MB", len(out), "spreads")


def web():
    P = json.load(open(WORK / "plan.json"))
    doc = pymupdf.open(OUT / PDF_NAME)
    pdir = OUT / "pages"
    pdir.mkdir(parents=True, exist_ok=True)
    for old in pdir.glob("*.jpg"):
        old.unlink()
    from PIL import Image
    import io
    meta = []
    for i, pg in enumerate(doc):
        z = 2400 / max(pg.rect.width, pg.rect.height)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z))
        im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        im.save(pdir / f"{i + 1:03d}.jpg", "JPEG", quality=78, optimize=True, progressive=True)
        t = im.copy(); t.thumbnail((640, 640)); t.save(pdir / f"{i + 1:03d}_t.jpg", "JPEG", quality=78, optimize=True)
        sp = P["spreads"][i]
        meta.append({"n": i + 1, "w": im.width, "h": im.height, "section": sp["section"], "slug": sp["slug"], "kind": sp["kind"]})
    print(len(meta), "spreads rendered")
    write_json(meta)


def write_json(meta=None):
    """data/exercises.json for tools/build.py. Without meta, re-reads image sizes from the rendered JPEGs."""
    P = json.load(open(WORK / "plan.json"))
    if meta is None:
        from PIL import Image
        meta = []
        for i, sp in enumerate(P["spreads"]):
            with Image.open(OUT / "pages" / f"{i + 1:03d}.jpg") as im:
                w, h = im.size
            meta.append({"n": i + 1, "w": w, "h": h, "section": sp["section"], "slug": sp["slug"], "kind": sp["kind"]})
    sections = [{"key": "cover", "title": COVER[0], "question": COVER[1], "desc": COVER[2], "start": 1}] + [
        {"key": k, "num": n, "title": t, "question": q, "desc": d, "start": P["toc"][k]["start"], "entries": P["toc"][k]["entries"]}
        for k, n, t, q, d in SECTIONS]
    json.dump({"pdf": f"assets/exercises/{PDF_NAME}", "pdf_mb": round((OUT / PDF_NAME).stat().st_size / 1e6), "note": NOTE,
               "pages": meta, "sections": sections},
              open(ROOT / "data" / "exercises.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("wrote data/exercises.json")


if __name__ == "__main__":
    {"plan": plan, "jsx": jsx, "assemble": assemble, "web": web, "json": write_json}[sys.argv[1]]()
