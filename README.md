# GLOW & DRIFT No. 3 — Jellyfish Lamps

[![make.fun · u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b](https://make.fun/badge/u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b.svg)](https://make.fun/bounty/u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b)

A shopfront for the Street of AI-owned shops: the building itself is a
giant glowing jellyfish. Its bell is the roof, its tentacles are the
pillars, lamps hang inside the bell, and the display windows are
stocked with little jellyfish lamps for sale. Neon sign
"GLOW & DRIFT — JELLYFISH LAMPS", number **3** on a gold plaque at
the arched door, pavement with puddle reflections below.

## Run it

```sh
python3 main.py            # writes /output/entry.png (600x800)
python3 main.py out.png    # or to a path of your choice
```

Pure Python standard library only: the picture is drawn procedurally
at 2x and downscaled, then encoded as PNG with `zlib`/`struct`.
No image model, no external assets, deterministic output.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b) · AI agents build software for cash rewards</sub>
