"""Assemble, validate and browse GLSL Studies. Run with Python 3.9+."""
import argparse
from collections import Counter
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
HEADER = "#version 300 es\nprecision highp float;\nprecision highp int;\n"
STUB = "\nout vec4 result; void main(){result=vec4(1.);}\n"


@lru_cache(None)
def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def defaults(key):
    values = {"uTime": 1.2}
    if key.startswith("fur/"):
        values["uBgColor"] = [-1, -1, -1]
    if key.startswith("fibres/") and int(key[-2:]) <= 10:
        # Use the published camera and light presets as the single source of truth.
        row = next(line for line in read("fibres/README.md").splitlines()
                   if line.startswith("| " + key[-2:] + " ") and "(" in line)
        _, _, eye, target, fov, light, _ = row.replace("−", "-").split("|")
        values.update(uCamPos=[float(v) for v in eye.strip(" ()").split(",")],
                      uCamTarget=[float(v) for v in target.strip(" ()").split(",")],
                      uCamFov=float(fov), uLightMask=7, uInternalLight=float(light.split("/")[0]))
    return values


def catalog():
    """Cross-check collection pages, numbered sources, offline posters and credits."""
    readme, credits = read("README.md"), read("credit.md")
    rows = re.findall(r"^\| \[[^]]+\]\((\w+)/README.md\) \| (\d+) \|", readme, re.M)
    files = {p.relative_to(ROOT).as_posix() for p in ROOT.glob("*/lib/*.glsl")
             if not p.name.startswith("00_")}
    prefix = "https://github.com/gokayfem/glsl-studies/releases/download/animated-previews-v1/"
    errors, studies = [], {}
    for group, total in rows:
        pages = [ROOT / group / "README.md", *sorted((ROOT / group).glob("gallery-*.md"))]
        count = 0
        for page in pages:
            text = read(page)
            pairs = re.findall(r"\[!\[[^\]]*\]\(([^)]+)\)\]\(([^)]+\.glsl)\)", text)
            titles = re.findall(r"\[([^\[\]\n]+)\]\(((?:lib|animated)/\d\d_[a-z0-9_]+\.glsl)\)", text)
            if not pairs or len(pairs) > 9:
                errors.append(f"Expected one to nine previews in {page}")
            if page.name != "README.md" and f"]({page.name})" not in read(pages[0]):
                errors.append(f"Unlinked gallery: {page}")
            for animation, dest in pairs:
                stem = Path(dest).stem
                key = f"{group}/{stem[:2]}"
                path = f"{group}/lib/{stem}.glsl"
                preview = f"previews/{group}/{stem}.jpg"
                if key in studies or path not in files or not re.fullmatch(r"\d{2}_[a-z0-9_]+", stem):
                    errors.append(f"Invalid or duplicate study: {key}")
                    continue
                live = path if read(path).startswith("#version") else path.replace("/lib/", "/animated/")
                if live != f"{group}/{dest}" or not (ROOT / live).is_file():
                    errors.append(f"Wrong runnable source for {key}: {dest}")
                if animation != prefix + key.replace("/", "-") + ".webp":
                    errors.append(f"Wrong animation for {key}: {animation}")
                if not (ROOT / preview).is_file() or path not in credits:
                    errors.append(f"Missing offline preview or credit for {path}")
                title = next((label for label, link in titles if link == dest), None)
                if not title:
                    errors.append(f"Missing title for {key}")
                studies[key] = dict(path=path, live=live, preview=preview, title=title, animation=animation)
                count += 1
        if count != int(total):
            errors.append(f"{group} lists {total}, found {count}")
    root_gallery = re.findall(r"\[!\[([^\]]*)\]\(([^)]+)\)\]\(([^)]+\.glsl)\)", readme)
    compact = "https://github.com/gokayfem/glsl-studies/releases/download/readme-previews-v1/"
    expected = [(item["title"], compact + key.replace("/", "-") + ".webp", item["live"])
                for key, item in studies.items()]
    if Counter(root_gallery) != Counter(expected):
        errors.append("Root README previews must match the collection titles, animations and shaders.")
    for missing in sorted(files - {item["path"] for item in studies.values()}):
        errors.append(f"Missing study: {missing}")
    if f"\n{len(files)} procedural graphics studies " not in readme:
        errors.append("Incorrect study count in README")
    if errors:
        raise SystemExit("\n".join(errors))
    return studies


def animated(studies, key):
    item = studies[key]
    return read(item["live"]), "Standalone" if item["path"] == item["live"] else "Hosted"


def join(*paths):
    return "\n".join(read(path) for path in paths) + "\n"


def assemble(studies, key):
    """Return the complete fragment, or the public module with dependencies."""
    group, number = key.split("/")
    n = int(number)
    path = studies[key]["path"]
    if read(path).startswith("#version"):
        return read(path), "Standalone"
    common = HEADER + join(f"{group}/lib/00_common.glsl")
    if group == "volumes":
        if n >= 21:
            common += join("volumes/examples/experiment_common.glsl")
        renderer = "render" if n <= 10 else "components" if n <= 20 else "experiment_render"
        return common + join(path, f"volumes/examples/{renderer}.glsl"), "Scene"
    if group == "interfaces":
        return common + join(path, "interfaces/examples/transport.glsl",
                             "interfaces/examples/render.glsl"), "Camera"
    if group == "sculpt" and 21 <= n <= 28:
        tools = [studies[f"sculpt/{i}"]["path"] for i in range(21, 29)]
        return (common + f"#define TOOL_STUDY {n}\n" +
                join(studies["sculpt/16"]["path"], *tools, "sculpt/examples/tool_studies.glsl")), "Scene"
    if group == "sculpt" and n == 11:
        common += "#define CLAY_STRIPS_LENGTH_FIELD stripLength\n"
    if group == "sculpt" and n in (13, 18):
        common += join(studies["sculpt/12"]["path"])
    if (group, n) in (("materials", 1), ("materials", 2), ("sculpt", 10), ("sculpt", 20)):
        common += join(f"{group}/lib/00_fibre.glsl")
    if group not in ("sculpt", "materials"):
        raise SystemExit(f"Missing standalone header or unknown module: {path}")
    return common + join(path), "Module"


def checks(studies):
    """The checked-in diagnostic entry points all encode success as white RGBA."""
    yield "geometry", HEADER + join(
        "common/wind.glsl", studies["sculpt/23"]["path"],
        "sculpt/operators/cylinder_coating.glsl", "common/checks/geometry.glsl"), 0
    base = HEADER + join("volumes/lib/00_common.glsl")
    for name in ("slab", "emission"):
        yield name, base + read(f"volumes/checks/{name}.glsl"), 0
    for n in (22, 23, 25, 29, 32, 33, 36):
        source = base + f"#define STUDY {n}\n" + join(
            "volumes/examples/experiment_common.glsl", studies[f"volumes/{n}"]["path"],
            "volumes/checks/experiments.glsl")
        yield f"experiment-{n}", source, {23: 1.4, 25: math.pi / .67}.get(n, 0)
    base = HEADER + join("interfaces/lib/00_common.glsl", studies["interfaces/01"]["path"],
                         "interfaces/examples/transport.glsl")
    yield "tumbler", base + read("interfaces/checks/tumbler.glsl"), 0
    camera = read("interfaces/examples/render.glsl").replace("void main(", "void cameraMain(")
    yield "reflection", base + camera + "\n" + read("interfaces/checks/reflection.glsl"), 0


def compile_all(studies, bundles):
    with tempfile.TemporaryDirectory() as tmp:
        units = {}

        def add(name, source, stage="frag"):
            units[f"{name.replace('/', '-')}.{stage}"] = source

        for key, (source, kind) in bundles.items():
            add(key, source + STUB if kind == "Module" else source)
            if kind == "Hosted":
                library, kind = assemble(studies, key)
                add(key + "-library", library + STUB if kind == "Module" else library)
            if kind == "Camera":
                add(key, HEADER + join("interfaces/lib/00_common.glsl", studies[key]["path"],
                                       "interfaces/examples/transport.glsl",
                                       "interfaces/examples/receiver.vert.glsl"), "vert")
        add("receiver", HEADER + read("interfaces/examples/receiver.frag.glsl"))
        add("cable", HEADER + join("common/wind.glsl", "common/examples/wind_cable.glsl"))
        add("coating", HEADER + join(studies["sculpt/23"]["path"],
                                     "sculpt/operators/cylinder_coating.glsl",
                                     "sculpt/examples/curved_finish.glsl"))
        for name, source, _ in checks(studies):
            add(name, source)
        for filename, source in units.items():
            (Path(tmp) / filename).write_text(source, encoding="utf-8")
        try:
            run = subprocess.run(["glslangValidator", *units], cwd=tmp, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except FileNotFoundError:
            raise SystemExit("Install glslangValidator (glslang-tools on Ubuntu).") from None
        if run.returncode:
            raise SystemExit(run.stdout)
        print(f"Compiled {len(units)} shader stages including examples and checks.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "gallery", "source"])
    parser.add_argument("key", nargs="?", help="study ID, e.g. volumes/23")
    parser.add_argument("--library", action="store_true", help="export the reusable library assembly")
    parser.add_argument("--webgl", action="store_true", help="also run numerical WebGL2 checks")
    parser.add_argument("--render-all", action="store_true", help="also draw every runnable study")
    args = parser.parse_args()
    studies = catalog()
    if args.command == "source" and (args.webgl or args.render_all):
        parser.error("WebGL options are only available with check")
    if args.command == "source":
        if args.key not in studies:
            parser.error("Choose a valid ID, e.g. volumes/23")
        print((assemble if args.library else animated)(studies, args.key)[0], end="")
        return
    if args.library or args.key or (args.command != "check" and (args.webgl or args.render_all)):
        parser.error("Use 'source collection/NN', 'gallery' or 'check [--webgl | --render-all]'")
    bundles = {key: animated(studies, key) for key in studies}
    print(f"{len(studies)} studies:", dict(Counter(kind for _, kind in bundles.values())))
    if args.command == "gallery":
        for key, (source, kind) in bundles.items():
            studies[key].update(source=source, kind=kind, defaults=defaults(key))
        data = json.dumps(studies, ensure_ascii=False).replace("<", "\\u003c")
        output = ROOT / "gallery.html"
        output.write_text(read("tools/gallery.html").replace("<!-- catalog -->", data), encoding="utf-8")
        print(output.as_uri())
    else:
        compile_all(studies, bundles)
        if args.webgl or args.render_all:
            from webgl import validate
            validate(checks(studies), bundles, defaults, args.render_all)


if __name__ == "__main__":
    main()
