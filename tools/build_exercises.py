"""Combine the four ARCH 507 exercises into one PDF with title pages, plus web images.

Stages (run in order):
  python tools/build_exercises.py plan      -> renders/exercises/plan.json (page numbers, fix targets)
  python tools/build_exercises.py jsx       -> %TEMP%/aifonts/make.jsx  (Illustrator draws title pages + fix snippets,
                                               since it has Montserrat and Source Sans Pro through Adobe Fonts)
  (run make.jsx in Illustrator; it saves titles.pdf and fixes.pdf next to it)
  python tools/build_exercises.py assemble  -> assets/exercises/ARCH507_Exercises.pdf
  python tools/build_exercises.py web       -> assets/exercises/pages/*.jpg + data/exercises.json
  python tools/build_exercises.py json      -> data/exercises.json only (after editing section text)
Then python -I tools/build.py writes exercises/index.html.

Student originals in Dropbox are only read. Fixes (template leftovers) are applied to copies:
'YOUR NAME' headers get the student's name, Frank's placeholder questions become his questions,
and template filler text is removed. Nothing else on any board is changed.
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
    "Question here (eg: How does thinking \u2018move\u2019 through vector?)": "How does thinking \u2018move\u2019 through vectors?",
}

SECTIONS = [
    ("parti", 1, "Parti Diagrams", "How do you draw a concept?",
     "Each student took one key term from the vocabulary of AI and explained it in three parti diagrams, each answering a question about it. Reducing a complex idea to a single diagram forced them to understand it at its core, and to explain it to the class in the language of design."),
    ("txt2img", 2, "TXT2IMG", "What changes when one variable changes?",
     "With a fixed seed and a base prompt, students changed only two things: a setting such as steps or CFG, or a single word. As a grid, the images show what responds, what resists and where the model stops listening. The task was to judge how the system behaves, not which image is best."),
    ("controlnet", 3, "ControlNet", "How much of a drawing survives translation?",
     "ControlNet imposes the structure of an input, a model, sketch, render or photograph, on what the model makes. Students tested six ControlNet types at three strengths on one image, then each kept one, researched what it extracts and ignores, and redesigned the input as a drawing for machine perception."),
    ("form", 4, "Form Transfer", "Can a painting\u2019s composition become architecture?",
     "Students chose a modernist artist whose work rests on simple forms and strong composition, and carried that logic, not its surface style, into architecture. Working in one mode, plan, section, elevation or perspective, they refined a scenography prompt until the model behaved like a disciplinary drawing tool."),
]
COVER = ("Exercises", "How do you read a model before designing with it?",
         "Before the final project, the seminar moved through four exercises, from literacy to testing to locating agency. Students drew the vocabulary of AI, probed how a model responds to words, steered it with images, and finally used it as a disciplinary drawing tool.")
NOTE = "Boards are reproduced as submitted. Template leftovers were corrected: placeholder names, Frank Michel\u2019s placeholder questions and filler text."


def src_pages(path):
    """Yield (kind, page_index_or_None, size) for one source file."""
    p = SRC / path
    if p.suffix.lower() in (".png", ".jpg", ".jpeg"):
        im = pymupdf.open(p)
        w, h = im[0].rect.width, im[0].rect.height
        return [("img", None, (1188.0, round(1188.0 * h / w, 2)))]
    d = pymupdf.open(p)
    return [("pdf", i, (pg.rect.width, pg.rect.height)) for i, pg in enumerate(d) if pg.rect.width > 100]


def plan():
    pages = []          # sequence of page specs
    toc = {}            # section -> list of entries
    def add(spec):
        pages.append(spec); return len(pages)
    add({"kind": "title", "section": "cover"})
    for key, num, *_ in SECTIONS:
        start = add({"kind": "title", "section": key})
        entries = []
        if key == "parti":
            seq = [(slug, term, [f]) for slug, term, f in PARTI]
        else:
            table = {"txt2img": TXT2IMG, "controlnet": CONTROLNET, "form": FORM}[key]
            seq = [(slug, None, table[slug]) for slug in SURNAME_ORDER]
        for slug, term, files in seq:
            first = None
            for f in files:
                path = f"{STUDENTS[slug][2]}/{f}"
                for kind, idx, size in src_pages(path):
                    n = add({"kind": kind, "file": path, "page": idx, "size": size, "section": key, "slug": slug})
                    first = first or n
            entries.append({"slug": slug, "name": STUDENTS[slug][0], "term": term, "page": first})
        toc[key] = {"start": start, "entries": entries}
    # fix targets
    fixes = []
    for n, spec in enumerate(pages, 1):
        if spec["kind"] != "pdf":
            continue
        d = pymupdf.open(SRC / spec["file"]); pg = d[spec["page"]]
        fname = Path(spec["file"]).name
        for r in pg.search_for("YOUR NAME"):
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
    json.dump({"pages": pages, "toc": toc, "fixes": fixes}, open(WORK / "plan.json", "w"), indent=1)
    print(f"{len(pages)} pages; fixes: {sum(f['type']=='replace' for f in fixes)} replacements, {sum(f['type']=='remove' for f in fixes)} removals")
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
    """Circle diagrams per title page, in page coordinates (y down)."""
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


def jsx():
    P = json.load(open(WORK / "plan.json"))
    toc = P["toc"]
    D = diagrams()
    titles = []
    # cover
    cover_contents = [(str(toc[k]["start"]), f"{num}  {title}") for k, num, title, *_ in SECTIONS]
    titles.append({"key": "cover", "title": COVER[0], "question": COVER[1], "desc": COVER[2], "num": "",
                   "cols": [("Contents", cover_contents, 12), ("Students", [("", STUDENTS[s][0]) for s in SURNAME_ORDER], 8.4)]})
    for key, num, title, q, desc in SECTIONS:
        ents = toc[key]["entries"]
        rows = [(str(e["page"]), (f"{e['term']}, {e['name']}" if e["term"] else e["name"])) for e in ents]
        half = (len(rows) + 1) // 2
        titles.append({"key": key, "title": title, "question": q, "desc": desc, "num": str(num),
                       "cols": [("Contents", rows[:half], 12), ("", rows[half:], 12)]})
    for t in titles:
        t["diagram"] = D[t["key"]]
        t["diagram"]["links"] = [list(l) + [1] * (3 - len(l)) for l in t["diagram"]["links"]]
    fixes = [f for f in P["fixes"] if f["type"] == "replace"]
    js = JSX_TEMPLATE.replace("__DATA__", json.dumps({"titles": titles, "fixes": fixes, "note": NOTE, "green": GREEN,
                                                     "out": str(AIWORK).replace("\\", "/")}))
    AIWORK.mkdir(exist_ok=True)
    (AIWORK / "make.jsx").write_text(js, "utf-8")
    print("wrote", AIWORK / "make.jsx", len(titles), "title pages,", len(fixes), "fix snippets")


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
function line(doc, ox, oy, x1, y1, x2, y2, w){
  var p = doc.pathItems.add(); p.setEntirePath([[ox+x1, oy-y1],[ox+x2, oy-y2]]);
  p.filled=false; p.stroked=true; p.strokeColor=BLACK; p.strokeWidth=w; return p;
}
function circle(doc, ox, oy, c){
  var e = doc.pathItems.ellipse(oy - (c.y - c.r), ox + c.x - c.r, 2*c.r, 2*c.r);
  e.filled=true; e.fillColor=BLACK; e.stroked=true; e.strokeColor=WHITE; e.strokeWidth = Math.max(0.74, Math.min(1.95, c.r/45));
  return e;
}
function label(doc, ox, oy, c){
  if (!c.label) return;
  var lines = c.label.split("\n"), lead = c.size*1.15;
  var y0 = c.y + c.size*0.36 - (lines.length-1)*lead/2;
  for (var i=0;i<lines.length;i++) ptext(doc, ox, oy, c.x, y0 + i*lead, lines[i], "Montserrat-Light", c.size, WHITE, Justification.CENTER);
}
function link(doc, ox, oy, a, b, arrow, sign){
  // dashed curve from edge of a to edge of b, bowed to the left of the direction
  var dx=b.x-a.x, dy=b.y-a.y, L=Math.sqrt(dx*dx+dy*dy), ux=dx/L, uy=dy/L;
  var bow = 0.22*L*(sign||1), nx=-uy, ny=ux;
  var mx=(a.x+b.x)/2+nx*bow, my=(a.y+b.y)/2+ny*bow;
  function bez(t){var s=1-t;return [s*s*a.x+2*s*t*mx+t*t*b.x, s*s*a.y+2*s*t*my+t*t*b.y];}
  function inside(p,c){var X=p[0]-c.x,Y=p[1]-c.y;return Math.sqrt(X*X+Y*Y)<c.r+3;}
  var pts=[], N=80;
  for (var i=0;i<=N;i++){var p=bez(i/N); if(!inside(p,a)&&!inside(p,b)) pts.push(p);}
  if (pts.length<2) return;
  var path=doc.pathItems.add(), arr=[];
  for (var j=0;j<pts.length;j++) arr.push([ox+pts[j][0], oy-pts[j][1]]);
  path.setEntirePath(arr); path.filled=false; path.stroked=true; path.strokeColor=GREEN; path.strokeWidth=1.187;
  path.strokeDashes=[4.749,4.749];
  if (arrow){
    var e=pts[pts.length-1], q=pts[pts.length-3], ax=e[0]-q[0], ay=e[1]-q[1], al=Math.sqrt(ax*ax+ay*ay); ax/=al; ay/=al;
    var px=-ay, py=ax, len=6.5, wid=4;
    var h=doc.pathItems.add();
    h.setEntirePath([[ox+e[0],oy-e[1]],[ox+e[0]-ax*len+px*wid,oy-(e[1]-ay*len+py*wid)],[ox+e[0]-ax*len*0.6,oy-(e[1]-ay*len*0.6)],[ox+e[0]-ax*len-px*wid,oy-(e[1]-ay*len-py*wid)]]);
    h.closed=true; h.filled=true; h.fillColor=GREEN; h.stroked=false;
  }
}
function titlePage(doc, ox, oy, T){
  // frame: crosshairs, rules
  line(doc,ox,oy,559.1,28.0,559.1,41.7,1); line(doc,ox,oy,552.2,35.1,565.9,35.1,1);
  line(doc,ox,oy,35.3,803.9,35.3,817.6,1); line(doc,ox,oy,28.5,811.0,42.1,811.0,1);
  line(doc,ox,oy,34.9,104.1,559.1,104.1,1); line(doc,ox,oy,34.9,621.5,559.1,621.5,1);
  ptext(doc,ox,oy,35.0,49.8,T.title,"SourceSansPro-Black",21,BLACK);
  ptext(doc,ox,oy,35.0,78.6,T.question,"Montserrat-Italic",12,BLACK);
  ptext(doc,ox,oy,559.1,79.8,"ARCH 507 | Generative AI","Montserrat-Bold",5,BLACK,Justification.RIGHT);
  ptext(doc,ox,oy,559.1,85.8,"Thinking and Designing with Machine Intelligence","Montserrat-Bold",5,BLACK,Justification.RIGHT);
  ptext(doc,ox,oy,559.1,97.8,"WINTER 2026","Montserrat-Bold",5,BLACK,Justification.RIGHT);
  if (T.num) ptext(doc,ox,oy,559.2,810.0,T.num,"SourceSansPro-Black",21,BLACK,Justification.RIGHT);
  // diagram
  var G=T.diagram, i;
  for (i=0;i<G.circles.length;i++) circle(doc,ox,oy,G.circles[i]);
  if (G.matrix){ var m=G.matrix, w=m.n*m.cell+(m.n-1)*m.gap, x0=m.x-w/2, y0=m.y-w/2;
    for (var r=0;r<m.n;r++) for (var c=0;c<m.n;c++){ var s=doc.pathItems.rectangle(oy-(y0+r*(m.cell+m.gap)), ox+x0+c*(m.cell+m.gap), m.cell, m.cell); s.filled=true; s.fillColor=WHITE; s.stroked=false; }
    ptext(doc,ox,oy,G.grid_label[0],G.grid_label[1],G.grid_label[2],"Montserrat-Light",13,WHITE,Justification.CENTER); }
  for (i=0;i<G.links.length;i++) link(doc,ox,oy,G.links[i][0],G.links[i][1], true, G.links[i][2]);
  for (i=0;i<G.circles.length;i++) label(doc,ox,oy,G.circles[i]);
  // note, in the template's Sources slot
  var nb = doc.pathItems.rectangle(oy-556, ox+389, 170, 40); nb.filled=false; nb.stroked=false;
  var nt = doc.textFrames.areaText(nb); nt.contents = "Note: " + D.note;
  var na = nt.textRange.characterAttributes; na.textFont=F("Montserrat-Italic"); na.size=5; na.autoLeading=false; na.leading=6; na.fillColor=BLACK;
  nt.textRange.paragraphAttributes.justification = Justification.RIGHT;
  for (i=0;i<5;i++) nt.textRange.characters[i].characterAttributes.textFont = F("Montserrat-Bold");
  // description
  ptext(doc,ox,oy,35.3,646.0,"Description","SourceSansPro-Black",10,BLACK);
  var db = doc.pathItems.rectangle(oy-658.4, ox+35.3, 165, 140); db.filled=false; db.stroked=false;
  var dt = doc.textFrames.areaText(db); dt.contents = T.desc;
  var da = dt.textRange.characterAttributes; da.textFont=F("Montserrat-Regular"); da.size=10; da.autoLeading=false; da.leading=12; da.fillColor=BLACK;
  try { dt.firstBaseline = FirstBaselineType.LEADING; } catch(e) {}
  // contents columns
  var colx=[210.5, 385.7];
  for (var k=0;k<T.cols.length;k++){
    var head=T.cols[k][0], rows=T.cols[k][1], lead=T.cols[k][2]||12, x=colx[k];
    if (head) ptext(doc,ox,oy,x,646.0,head,"SourceSansPro-Black",10,BLACK);
    for (var r2=0;r2<rows.length;r2++){
      var yy = 670.4 + r2*lead;
      if (rows[r2][0]) { ptext(doc,ox,oy,x+14,yy,rows[r2][0],"Montserrat-Bold",8,BLACK,Justification.RIGHT); ptext(doc,ox,oy,x+20,yy,rows[r2][1],"Montserrat-Regular",8,BLACK); }
      else ptext(doc,ox,oy,x,yy,rows[r2][1],"Montserrat-Regular",8,BLACK);
    }
  }
}
function saveAll(doc, path){
  var o = new PDFSaveOptions(); o.compatibility = PDFCompatibility.ACROBAT7; o.preserveEditability=false; o.viewAfterSaving=false;
  o.generateThumbnails=false; o.artboardRange = "";
  doc.saveAs(new File(path), o);
  doc.close(SaveOptions.DONOTSAVECHANGES);
}
var log = new File(D.out + "/make.log"); log.open("w");
try {
  // title pages: one artboard each
  var doc = app.documents.add(DocumentColorSpace.RGB, 594, 846);
  for (var i=0;i<D.titles.length;i++){
    var ox = i*700, rect=[ox,0,ox+594,-846];
    if (i==0) doc.artboards[0].artboardRect = rect; else doc.artboards.add(rect);
    titlePage(doc, ox, 0, D.titles[i]);
  }
  saveAll(doc, D.out + "/titles.pdf");
  log.writeln("titles ok");
  // fix snippets: one artboard per fix, same size as the target page
  var fd = app.documents.add(DocumentColorSpace.RGB, 594, 846), col=0, rowy=0, rowh=0, x=0;
  for (var j=0;j<D.fixes.length;j++){
    var f=D.fixes[j], W=f.pagesize[0], H=f.pagesize[1];
    if (x + W > 15000) { x = 0; rowy -= rowh + 100; rowh = 0; }
    var r=[x-7000, rowy+7000, x-7000+W, rowy+7000-H];
    if (j==0) fd.artboards[0].artboardRect = r; else fd.artboards.add(r);
    ptext(fd, x-7000, rowy+7000, f.x, f.y, f.text, f.font, f.size, BLACK, f.align=="right"?Justification.RIGHT:Justification.LEFT);
    x += W + 100; rowh = Math.max(rowh, H);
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


def assemble():
    P = json.load(open(WORK / "plan.json"))
    titles = pymupdf.open(AIWORK / "titles.pdf")
    fixes = pymupdf.open(AIWORK / "fixes.pdf")
    order = ["cover"] + [s[0] for s in SECTIONS]
    by_page = {}
    for f in P["fixes"]:
        by_page.setdefault(f["page"], []).append(f)
    out = pymupdf.open(); snip = 0
    cache = {}
    # Copying a page drops the source's layer settings, so hidden layers (the template's
    # "Guides") would show. Collect every layer and re-hide the ones that were off.
    ocg_all, ocg_off = [], []
    for n, spec in enumerate(P["pages"], 1):
        if spec["kind"] == "title":
            out.insert_pdf(titles, from_page=order.index(spec["section"]), to_page=order.index(spec["section"]))
            continue
        if spec["kind"] == "img":
            w, h = spec["size"]
            pg = out.new_page(width=w, height=h)
            pg.insert_image(pg.rect, filename=str(SRC / spec["file"]))
            continue
        src = cache.get(spec["file"]) or pymupdf.open(SRC / spec["file"])
        cache = {spec["file"]: src}
        out.insert_pdf(src, from_page=spec["page"], to_page=spec["page"])
        pg = out[-1]
        src_ocgs = src.get_ocgs()
        if src_ocgs:
            src_props = page_props(src, src[spec["page"]])
            for key, ox in page_props(out, pg).items():
                sx = src_props.get(key)
                if sx in src_ocgs and ox not in ocg_all:
                    ocg_all.append(ox)
                    if not src_ocgs[sx]["on"]:
                        ocg_off.append(ox)
        fl = by_page.get(n, [])
        if fl:
            for f in fl:
                pg.add_redact_annot(pymupdf.Rect(f["rect"]), fill=False)
            pg.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
            for f in fl:
                if f["type"] == "replace":
                    # fixes.pdf pages follow the order of replacement fixes in plan.json
                    pg.show_pdf_page(pg.rect, fixes, snip, overlay=True); snip += 1
        if n % 25 == 0:
            print("page", n, flush=True)
    assert snip == len(fixes), (snip, len(fixes))
    if ocg_all:
        refs = lambda xs: " ".join(f"{x} 0 R" for x in xs)
        out.xref_set_key(out.pdf_catalog(), "OCProperties",
                         f"<</OCGs [{refs(ocg_all)}] /D <</Order [{refs(ocg_all)}] /OFF [{refs(ocg_off)}]>>>>")
        print(f"layers: {len(ocg_all)}, hidden: {len(ocg_off)}", flush=True)
    print("compressing images...", flush=True)
    out.rewrite_images(dpi_threshold=180, dpi_target=150, quality=78)
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / PDF_NAME
    out.set_metadata({"title": "ARCH 507 Generative AI: Exercises", "subject": "Winter 2026, Taubman College, University of Michigan"})
    out.save(dest, garbage=4, deflate=True, use_objstms=1)
    print(dest, round(dest.stat().st_size / 1e6, 1), "MB", len(out), "pages")


def web():
    P = json.load(open(WORK / "plan.json"))
    doc = pymupdf.open(OUT / PDF_NAME)
    pdir = OUT / "pages"; pdir.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    import io
    meta = []
    for i, pg in enumerate(doc):
        long_edge = max(pg.rect.width, pg.rect.height)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(1800 / long_edge, 1800 / long_edge))
        im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        im.save(pdir / f"{i + 1:03d}.jpg", "JPEG", quality=80, optimize=True, progressive=True)
        t = im.copy(); t.thumbnail((520, 520)); t.save(pdir / f"{i + 1:03d}_t.jpg", "JPEG", quality=78, optimize=True)
        spec = P["pages"][i]
        meta.append({"n": i + 1, "w": im.width, "h": im.height, "section": spec["section"], "slug": spec.get("slug"), "kind": spec["kind"]})
    print(len(meta), "pages rendered")
    write_json(meta)


def write_json(meta=None):
    """data/exercises.json for tools/build.py. Without meta, re-reads page sizes from the rendered JPEGs."""
    P = json.load(open(WORK / "plan.json"))
    if meta is None:
        from PIL import Image
        meta = []
        for i, spec in enumerate(P["pages"]):
            with Image.open(OUT / "pages" / f"{i + 1:03d}.jpg") as im:
                w, h = im.size
            meta.append({"n": i + 1, "w": w, "h": h, "section": spec["section"], "slug": spec.get("slug"), "kind": spec["kind"]})
    sections = [{"key": "cover", "title": COVER[0], "question": COVER[1], "desc": COVER[2], "start": 1}] + [
        {"key": k, "num": n, "title": t, "question": q, "desc": d, "start": P["toc"][k]["start"], "entries": P["toc"][k]["entries"]}
        for k, n, t, q, d in SECTIONS]
    json.dump({"pdf": f"assets/exercises/{PDF_NAME}", "pdf_mb": round((OUT / PDF_NAME).stat().st_size / 1e6), "note": NOTE,
               "pages": meta, "sections": sections},
              open(ROOT / "data" / "exercises.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("wrote data/exercises.json")


if __name__ == "__main__":
    {"plan": plan, "jsx": jsx, "assemble": assemble, "web": web, "json": write_json}[sys.argv[1]]()
