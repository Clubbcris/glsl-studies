# GLSL Studies

547 procedural graphics studies for GLSL ES 3.00 and WebGL2. Open a collection to browse its three-second WebP loops. Click an animation to read the complete fragment shader.

| [Involute gear pair](mechanical/lib/02_involute_gear_pair.glsl) | [Glaciated alpine valley](terrain/lib/01_glacial_trough.glsl) | [Amber syrup coil](materials/animated/17_coiling.glsl) |
| :---: | :---: | :---: |
| [![Involute gear pair animation](https://github.com/gokayfem/glsl-studies/releases/download/animated-previews-v1/mechanical-02.webp)](mechanical/lib/02_involute_gear_pair.glsl) | [![Glaciated alpine valley animation](https://github.com/gokayfem/glsl-studies/releases/download/animated-previews-v1/terrain-01.webp)](terrain/lib/01_glacial_trough.glsl) | [![Amber syrup coil animation](https://github.com/gokayfem/glsl-studies/releases/download/animated-previews-v1/materials-17.webp)](materials/animated/17_coiling.glsl) |

[Offline gallery](#offline-gallery) · [Running a study](#running-a-study) · [Validation](#validation) · [Credits](credit.md) · [MIT license](LICENSE)

## Collections

The [animated previews](https://github.com/gokayfem/glsl-studies/releases/tag/animated-previews-v1) run at 640 × 480 and 20 fps. Each gallery page loads a small selection. The repository includes full-size stills for offline use.

| Collection | Studies | Source |
| --- | ---: | --- |
| [Sculpt](sculpt/README.md) | 28 | Live shaders + modules |
| [Materials](materials/README.md) | 19 | Live shaders + modules |
| [Fur](fur/README.md) | 10 | Standalone shaders |
| [Fibres](fibres/README.md) | 11 | Standalone shaders |
| [Leaves](leaves/README.md) | 11 | Standalone shaders |
| [Terrain](terrain/README.md) | 67 | Standalone shaders |
| [Volumes](volumes/README.md) | 41 | Live shaders + modules |
| [Interfaces](interfaces/README.md) | 10 | Live shaders + modules |
| [Mechanical parts](mechanical/README.md) | 11 | Standalone shaders |
| [Construction, joinery and masonry](construction/README.md) | 15 | Standalone shaders |
| [Textiles](textiles/README.md) | 20 | Standalone shaders |
| [Wear, deposits and ageing](wear/README.md) | 16 | Standalone shaders |
| [Liquid behavior and water surfaces](liquids/README.md) | 15 | Standalone shaders |
| [Snow and ice formations](ice/README.md) | 16 | Standalone shaders |
| [Plant structures](plants/README.md) | 22 | Standalone shaders |
| [Animal surface structures](animal/README.md) | 18 | Standalone shaders |
| [Minerals and crystals](minerals/README.md) | 19 | Standalone shaders |
| [Paper, pigment, and print](print/README.md) | 11 | Standalone shaders |
| [Optical components](optics/README.md) | 16 | Standalone shaders |
| [Local deformation](deformation/README.md) | 10 | Standalone shaders |
| [Biological skin and soft tissue](skin/README.md) | 10 | Standalone shaders |
| [Fired ceramics, glazes, and glass](ceramics/README.md) | 15 | Standalone shaders |
| [Food and culinary microstructures](food/README.md) | 15 | Standalone shaders |
| [Granular media, powders, and soils](granular/README.md) | 15 | Standalone shaders |
| [Combustion, plasma, and thermal phenomena](thermal/README.md) | 10 | Standalone shaders |
| [Metallurgy and industrial finishes](metals/README.md) | 15 | Standalone shaders |
| [Foams, emulsions, and porous solids](foams/README.md) | 10 | Standalone shaders |
| [Electronics, microfabrication, and displays](electronics/README.md) | 10 | Standalone shaders |
| [Fungi, mosses, marine life, and biofilms](fungi_marine/README.md) | 10 | Standalone shaders |
| [Urban paving and architectural finishes](urban/README.md) | 10 | Standalone shaders |
| [Consistent-palette game VFX](vfx_palette/README.md) | 10 | Standalone shaders |
| [Stylized multi-color game VFX](vfx_stylized/README.md) | 10 | Standalone shaders |
| [Realistic physically-based VFX](vfx_realistic/README.md) | 11 | Standalone shaders |
| [Choreographed animated game VFX](vfx_animated/README.md) | 10 | Standalone shaders |

## Offline gallery

From the repository root, run the following command with Python 3.9 or newer.

```sh
python3 tools/studies.py gallery
```

Open the generated `gallery.html` in a WebGL2 browser. Search by name or ID, such as `animal/04`. Choose **Render live** to explore the active controls, play an animation or save a PNG. Previews load on demand. Only the selected shader runs. Rebuild after editing GLSL. Keep the file next to the `tools` and `previews` directories. No server or package installation is required.

All 547 studies run in the gallery. Click **Play** to animate a shader. The browser uses local JPEG posters so you can explore the entire collection offline.

## Running a study

Export a complete WebGL2 fragment by its folder and two-digit study number.

```sh
python3 tools/studies.py source volumes/23 > fog.frag
```

Draw a full-screen triangle. Set `uResolution` to the framebuffer dimensions and `uTime` to elapsed seconds modulo three. Set `uLoop = 1` where supported. Use `uTime = 1.2` for the still preview and see each shader header for camera and lighting controls.

The [sculpt](sculpt/README.md), [materials](materials/README.md), [volume](volumes/README.md), and [interface](interfaces/README.md) collections keep reusable modules in `lib/` and provide complete fragments in `animated/`. Use `python3 tools/studies.py source sculpt/13 --library` for the module with its dependencies. Other collections store complete fragments in `lib/`.

See the [fibre presets](fibres/README.md#using-the-shaders), [fur controls](fur/FUR_REPORT.md), [terrain guide](terrain/README.md#technical-guide), and [shared wind functions](common/wind.glsl) for setup details.

**Function modules.** Start with `#version 300 es` and high-precision float and int declarations. Append the collection’s `00_common.glsl`, then `00_fibre.glsl` for strand functions, then the numbered module. For sculpt 13 and 18, insert `12_facetnoise.glsl` before the selected module. Supply the fragment output and `main()`. For example, after appending sculpt’s common layer and `01_terrace.glsl`, this fragment entry point displays the terrace height field.

```glsl
uniform vec2 uResolution;
out vec4 fragColor;

void main() {
    vec2 uv = gl_FragCoord.xy / uResolution;
    Terrace surface = terrace(uv.y, uv, terraceSpec());
    fragColor = vec4(vec3(surface.h), 1.0);
}
```

The [curved engraving and enamel specimens](sculpt/TOOLS.md#cylinder-engraving-and-chipped-enamel) include a plate-to-cylinder comparison and coating cutaway. The [GLSL geometry check](common/checks/README.md) verifies dimensions, material IDs and wind transforms on the GPU.

## Compiler compatibility

Clay Strips exposes `ClayStripsSpec.length` by default. For glslang 16.6.0, define `CLAY_STRIPS_LENGTH_FIELD` as `stripLength` before assembling the module and use `s.stripLength` in that host.

## Validation

Run `python3 tools/studies.py check` with `glslangValidator` on your path. It checks gallery links, counts, credit coverage and study IDs, then compiles the standalone shaders, assembled modules, examples and diagnostic entry points. [WebGL2 validation and measurements](tools/README.md) cover the numerical tests and the optional full-library render.

## Adding a study

Keep IDs stable. Add the numbered source and a matching 1200 × 900 JPEG under `previews/<collection>/`. For a modular study, include the standalone version in `animated/`. Add a three-second animated WebP to the preview release, link it and the source in the collection gallery, and update the counts and [credits](credit.md). Run the checks before publishing.
