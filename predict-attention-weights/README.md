# Predict Attention Weights

An interactive lab for one mechanism: **scaled dot-product attention with
softmax**.

Instead of showing the result straight away, the lab asks you to predict each
intermediate value first, then reveals the computed value next to your
prediction. Every number on the page is computed live from the current
inputs; there are no canned examples.

## What it covers

- Editable query, key and value vectors (Q, K, V) for three tokens.
- The full computation, step by step:
  1. raw scores `QK^T`;
  2. scaled scores `QK^T / sqrt(d_k)`, with the scaling factor switchable
     on and off so its effect on the weights is visible;
  3. softmax weights, each row summing to 1;
  4. the output as the weighted sum of the value vectors.
- A prediction gate on every intermediate result: nothing is revealed until
  a prediction has been entered, and after revealing, prediction and
  computation are shown side by side with their difference.
- Guided experiments (for example a zero query, identical keys, or swapped
  values) to test intuitions about the mechanism.

The mathematics is shown explicitly. Any analogy in the page is labelled as
an analogy, not as the mechanism itself.

## Running it

No build step and no dependencies. Either open `index.html` directly in a
browser, or serve the folder:

```sh
python3 -m http.server
```

then open <http://localhost:8000>. The page optionally loads fonts from
Google Fonts; without network access it falls back to system fonts and keeps
working.

## Files

- `index.html`: page structure and explanatory text.
- `styles.css`: all styling, including light and dark colour schemes.
- `app.js`: the attention computation and the prediction/reveal logic.

## Origin and status

Created on 2026-12-12 as the interactive space *Predict Attention Weights*
and added to this repository on 2026-12-24, split into separate HTML, CSS
and JavaScript files. It is a personal study tool; no licence has been
chosen for it.
