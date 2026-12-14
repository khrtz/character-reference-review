# Character Reference Review

[日本語](README.md) · [CI](https://github.com/khrtz/character-reference-review/actions/workflows/ci.yml) · [Releases](https://github.com/khrtz/character-reference-review/releases)

![Matched character reference, candidate render, and silhouette overlay from multiple views.](docs/overview.png)

Render a character from fixed orthographic cameras and compare it with reference artwork or an earlier render. The report shows missing, extra and shared silhouette regions and can score separately supplied part masks. It writes a local HTML report and JSON metrics.

## Getting started



Requires Python 3.10 or newer

```sh
python -m pip install https://github.com/khrtz/character-reference-review/releases/download/v0.1.0/character_reference_review-0.1.0-py3-none-any.whl
```

```sh
python examples/demo.py practice-review
character-reference-review practice-review/compare.json practice-report
```

Open `practice-report/index.html`. Render your own GLB with `blender --background --python examples/render_blender.py -- model.glb views`. Reuse the exact framing for the next candidate with `--use-framing views/framing.json`.

The manifest has `views` with a `name`, `reference.image`, and `candidate.image`. Supply a separate `mask` for opaque images. Optional paired `anchors.reference` and `anchors.candidate` align a view without mirroring it. Overlap and boundary distances describe geometric differences for human review.

## Demo and tests

```sh
python -m pip install -e ".[test]"
python examples/demo.py
python -m pytest
```

[MIT License](LICENSE)
