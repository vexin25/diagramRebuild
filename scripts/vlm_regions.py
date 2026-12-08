"""Step 4 core: ask the local VLM (Ollama qwen3.8:27b, same setup as slideRAG) for every visual element on a slide,
with bounding box + fine-grained type, so charts/diagrams can be cropped and screenshots/photos/decoration excluded.
"""
import base64, io, json, os
from PIL import Image

MODEL = os.getenv("VLM_OLLAMA_MODEL", os.getenv("OLLAMA_MODEL", "qwen3.8:27b"))
BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# kept = information graphics we want to rebuild; excluded = everything the user asked to drop
KEEP = {
    "bar_chart": "vertical/horizontal/stacked/grouped bar or column chart",
    "line_chart": "line or area chart, time series, curves on axes",
    "pie_chart": "pie or donut chart",
    "scatter_plot": "scatter or bubble plot",
    "histogram": "histogram or distribution plot",
    "other_chart": "any other quantitative chart (radar, gauge, heatmap, box plot, waterfall, function plot on axes)",
    "table": "grid of rows/columns with cells (drawn as a table, not bullet text)",
    "flowchart": "flowchart, decision diagram, process flow with boxes and arrows",
    "architecture_diagram": "system/software/network architecture, block diagram, layered stack",
    "uml_er_diagram": "UML class/sequence/state diagram, ER diagram, database schema",
    "tree_hierarchy": "tree, hierarchy, org chart, taxonomy",
    "network_graph": "graph of nodes and edges (graph theory, network topology)",
    "venn_diagram": "Venn or Euler diagram",
    "cycle_diagram": "cycle/loop diagram",
    "timeline": "timeline or roadmap",
    "matrix_diagram": "2x2 matrix, quadrant chart, SWOT grid",
    "concept_diagram": "concept map, mind map, labeled conceptual illustration of a mechanism",
    "map": "geographic map",
    "other_diagram": "any other informative diagram",
}
EXCLUDE = {
    "web_screenshot": "screenshot of a web page, web app, browser, or social media post",
    "software_screenshot": "screenshot of desktop/mobile software UI, terminal, or IDE",
    "photo": "photograph of people, objects, places, products",
    "decorative": "clip art, stock illustration, background art, ornaments that carry no data or structure",
    "logo_icon": "logo, icon, emoji, small pictogram",
    "code_or_text": "a block that is only code or text (no graphic)",
}
CATEGORIES = list(KEEP) + list(EXCLUDE)

SCHEMA = {
    "type": "object",
    "properties": {
        "regions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "enum": CATEGORIES},
                    "bbox_2d": {"type": "array", "items": {"type": "integer"}, "minItems": 4, "maxItems": 4},
                    "description": {"type": "string"},
                },
                "required": ["category", "bbox_2d", "description"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["regions"],
    "additionalProperties": False,
}

PROMPT = ("You are analyzing one lecture slide image.\n"
          "List the visual elements on the slide: charts, tables, diagrams, maps, and also screenshots, photos and "
          "decorative art. Do NOT list the title, bullet text, plain code blocks, or small logos/icons.\n"
          "For each element give its tight bounding box bbox_2d = [x1, y1, x2, y2] in coordinates normalized to "
          "0-1000 (0,0 = top-left, 1000,1000 = bottom-right), one category, and a description of at most 8 words.\n"
          "Categories to KEEP (information graphics):\n"
          + "\n".join(f"- {k}: {v}" for k, v in KEEP.items())
          + "\nCategories to EXCLUDE:\n"
          + "\n".join(f"- {k}: {v}" for k, v in EXCLUDE.items())
          + "\nRules: a screenshot that happens to show a chart or table is still web_screenshot/software_screenshot. "
          "A chart drawn inside a photo is photo. One box per element; do not box the whole slide unless the element "
          "really fills it. If there are no visual elements, return an empty list.")


def encode(path, max_side=1024):
    im = Image.open(path).convert("RGB")
    if max(im.size) > max_side:
        im.thumbnail((max_side, max_side))
    buf = io.BytesIO(); im.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode(), im.size


def make_model(num_ctx=8192):
    from langchain_ollama import ChatOllama
    return ChatOllama(model=MODEL, base_url=BASE_URL, temperature=0, format=SCHEMA, reasoning=False, num_ctx=num_ctx,
                      num_predict=2048)  # cap output: without it a looping generation never ends


def analyze(model, path):
    b64, _ = encode(path)
    msg = {"role": "user", "content": [
        {"type": "text", "text": PROMPT},
        {"type": "image_url", "image_url": f"data:image/jpeg;base64,{b64}"},
    ]}
    r = model.invoke([msg])
    regions = json.loads(r.content)["regions"]
    out = []
    for g in regions:
        x1, y1, x2, y2 = [min(1000, max(0, int(v))) for v in g["bbox_2d"]]
        if x2 - x1 < 5 or y2 - y1 < 5:
            continue
        out.append(dict(category=g["category"], bbox=[x1, y1, x2, y2], description=g["description"],
                        keep=g["category"] in KEEP))
    return out


def crop(path, bbox, pad=0.01):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    x1, y1, x2, y2 = bbox
    p = pad * 1000
    box = (int(max(0, x1 - p) * W / 1000), int(max(0, y1 - p) * H / 1000),
           int(min(1000, x2 + p) * W / 1000), int(min(1000, y2 + p) * H / 1000))
    return im.crop(box)


VERIFY_SCHEMA = {
    "type": "object",
    "properties": {"category": {"type": "string", "enum": CATEGORIES}, "reason": {"type": "string"}},
    "required": ["category", "reason"], "additionalProperties": False,
}
VERIFY_PROMPT = ("This image is a region cropped from a lecture slide. Classify it into exactly one category.\n"
                 "KEEP only genuine information graphics whose content (axes, data values, cells, labeled boxes/nodes and "
                 "connectors) carries the information:\n"
                 + "\n".join(f"- {k}: {v}" for k, v in KEEP.items())
                 + "\nEXCLUDE:\n" + "\n".join(f"- {k}: {v}" for k, v in EXCLUDE.items())
                 + "\nStock photos or 3D renderings that merely evoke a concept (e.g. people figures connected by lines, "
                 "a photo of paper with a graph on it) are photo or decorative, not charts. "
                 "Any browser/app window is a screenshot even if it contains a table, chart, map or diagram: look for "
                 "window frames, address/tool bars, buttons, menus, tabs, input fields, scroll bars, or UI panels. "
                 "A map inside a web app (search box, zoom buttons) is web_screenshot. A diagram editor or IDE canvas is "
                 "software_screenshot. Purely visual effects without labels or data (radar scope, glowing globe) are "
                 "decorative. Reason: at most 12 words.")


def verify(model_v, img):
    buf = io.BytesIO(); img.save(buf, format="JPEG", quality=90)
    msg = {"role": "user", "content": [
        {"type": "text", "text": VERIFY_PROMPT},
        {"type": "image_url", "image_url": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()},
    ]}
    d = json.loads(model_v.invoke([msg]).content)
    return d["category"], d["reason"]


def make_verifier(num_ctx=8192):  # same num_ctx as detector, else Ollama reloads the model
    from langchain_ollama import ChatOllama
    return ChatOllama(model=MODEL, base_url=BASE_URL, temperature=0, format=VERIFY_SCHEMA, reasoning=False, num_ctx=num_ctx,
                      num_predict=2048)  # cap output: without it a looping generation never ends
