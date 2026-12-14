# Character Reference Review

[English](README.en.md) · [CI](https://github.com/khrtz/character-reference-review/actions/workflows/ci.yml) · [Releases](https://github.com/khrtz/character-reference-review/releases)

![複数の向きから、設定画・候補レンダー・輪郭差分を比較する図](docs/overview.png)

GLB を固定カメラでレンダーし、設定画や修正前のレンダーと比較します。足りない輪郭を金色、はみ出した部分を緑色、重なる部分を青色で表示します。髪などの部位マスクも渡せます。HTML と JSON がローカルに出るので、修正の前後を同じ条件で見比べられます。

## 始め方



Python 3.10 以上

```sh
python -m pip install https://github.com/khrtz/character-reference-review/releases/download/v0.1.0/character_reference_review-0.1.0-py3-none-any.whl
```

```sh
python examples/demo.py practice-review
character-reference-review practice-review/compare.json practice-report
```

`practice-report/index.html` を開きます。自分のモデルは `blender --background --python examples/render_blender.py -- model.glb views` で4方向をレンダーし、次の版では `--use-framing views/framing.json` で同じカメラを再利用します。

マニフェストには `views` を置き、各ビューの `name`、`reference.image`、`candidate.image` を指定します。背景が不透明なら `mask` を指定してください。位置合わせが必要なら `anchors.reference` と `anchors.candidate` に対応点を指定できます。輪郭の IoU や境界の距離は、見た目やデザインの良さとは別に解釈します。

## デモとテスト

```sh
python -m pip install -e ".[test]"
python examples/demo.py
python -m pytest
```

[MIT License](LICENSE)
