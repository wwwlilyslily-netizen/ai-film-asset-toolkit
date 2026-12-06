# Workflow notes: keeping AI-generated sets consistent

These are the working rules that came out of building the auction room, hotel corridor,
lobby, kitchen and ~70 approved assets for *Late Checkout*.

## 1. Lock one plate per angle, then derive
Generate the main angle (front), approve it, and derive every other angle from it.
Never regenerate a set from scratch for a new angle: the model invents a new room.

## 2. Fix proportions with geometry, not prompts
Models ignore numbers ("a 6 m alcove between 3 m walls"). What works:
- give an exact elevation diagram or a blockout render as a layout reference, and say
  "layout only, ignore its colours";
- check the result by overlaying it on the blockout;
- if perspective is wrong (panels drawn as parallelograms, vanishing points disagree),
  no colour fix or patch will save it — rebuild with `blockout_render.py`.

## 3. Match materials by measurement
Eyeballing "same red" fails across shots. Measure each material's median Lab value in the
approved shot and move the new shot onto it (`match_materials.py`). Exclude gold/brass
trim from the masks, or the paint colour drags the metal with it.

## 4. Edit locally, composite carefully
- Composite whole aligned frames rather than small cut-outs: seams across mouldings
  are the most visible artefact.
- Never put an arbitrary horizontal or vertical edge in a correction mask. Follow real
  lines (cornice, chair rail, floor line).
- Image-model "tone" edits can leave blotches on fabric and walls. Check every result
  at 100% with `inspect_tiles.py` before approving.

## 5. "AI-looking" is a material problem
Plastic or waxy smoothness, uniform gel gloss and over-sharpening read as AI. Fix with
tone and grain matching to a real-looking reference (`match_feel.py`), not by blurring.
Keep this separate from *unrealistic* elements (e.g. sparkles), which are a design call.

## 6. Keep every attempt
Log every generation, including failures, with the prompt, model, cost and why it failed.
The failure notes become the list of things to avoid in the next prompt.
