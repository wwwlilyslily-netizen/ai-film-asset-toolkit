# AI Film Asset Toolkit

Small Python tools for independent filmmakers who build sets, props and characters
with image-generation models and need them to hold together as **one film**.

Made while producing the AI short film *Late Checkout* (dir. Jaeeun Seo).
Generated images look good one at a time; the trouble starts when the same room has
to match across a front shot, a reverse shot and two side walls, or when an edit
makes a prop look plastic. These tools fix those problems locally, without spending
more generation credits.

| Tool | What it fixes |
|---|---|
| `tools/match_materials.py` | Colour drift between shots of the same set. Matches each material (wallpaper, paint, carpet…) to a reference shot by median Lab colour, with gold trim excluded. |
| `tools/match_feel.py` | A prop edit that looks flatter, crisper or "AI-smooth". Maps tone, chroma, detail energy and grain onto an approved reference. |
| `tools/remove_softbox.py` | Studio softboxes / light spill painted into product shots. Rebuilds the background from a polynomial fit plus matching grain. |
| `tools/blockout_render.py` | Wrong proportions. Ray-casts an exact room from floor-plan measurements (JSON) and maps your approved textures onto it, for storyboards and geometry references. |
| `tools/inspect_tiles.py` | Faults hidden in previews. Cuts an image into full-resolution tiles to check before approving. |

## Install
```
pip install -r requirements.txt
```

## Quick start
```
python tools/blockout_render.py examples/room.json out.png
python tools/match_materials.py new_wall.png approved_front.png fixed.png
python tools/match_feel.py edited_prop.png approved_prop.png fixed.png
python tools/remove_softbox.py shot.png clean.png --box 0 0 400 300
python tools/inspect_tiles.py plate.png tiles/
```

See [`docs/workflow.md`](docs/workflow.md) for the production workflow and the lessons behind each tool.

## Licence
MIT — see `LICENSE`.

---

## 한국어 요약
이미지 생성 모델로 영화 세트·소품·인물을 만들 때, 컷끼리 같은 공간·같은 재질로 이어지게 맞추는 파이썬 도구 모음입니다. AI 단편 「체크아웃 (Late Checkout)」 작업 중에 만들었습니다. 재질별 색 맞춤, 소품 질감 맞춤, 스튜디오 조명 자국 제거, 평면도 치수 그대로의 3D 블록아웃 렌더, 원본 크기 타일 검수 도구가 들어 있습니다.
