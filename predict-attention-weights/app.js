(function(){
  "use strict";
  var SQRT2 = Math.sqrt(2);
  var DEFAULTS = {
    tokens: ["cat","sat","mat"],
    Q: [[2,0],[1,1],[0,2]],
    K: [[2,1],[1,2],[0,1]],
    V: [[1,0],[0,1],[1,1]]
  };
  function clone(x){ return JSON.parse(JSON.stringify(x)); }
  function blankRow(){
    return {
      pred: { scores:["","",""], scaled:["","",""], weights:["","",""], output:["",""] },
      revealed: { scores:false, scaled:false, weights:false, output:false }
    };
  }
  var state = {
    tokens: clone(DEFAULTS.tokens), Q: clone(DEFAULTS.Q), K: clone(DEFAULTS.K), V: clone(DEFAULTS.V),
    query: 0, scalingOn: true, divisor: SQRT2,
    rows: [blankRow(), blankRow(), blankRow()]
  };
  var STEP_KEYS = ["scores","scaled","weights","output"];
  var TOL = { scores:0.1, scaled:0.1, weights:0.03, output:0.1 };

  function fmt(x, d){
    if (!isFinite(x)) return "—";
    var s = x.toFixed(d == null ? 3 : d);
    if (s === "-0.000" || s === "-0.00") s = s.slice(1);
    return s;
  }
  function fmtSigned(x){ return (x > 0 ? "+" : "") + fmt(x, 3); }
  function esc(s){ return String(s).replace(/[&<>"']/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]; }); }
  function token(i){ var t = (state.tokens[i] || "").trim(); return t || ("token " + (i+1)); }
  function effDivisor(){ return state.scalingOn ? state.divisor : 1; }

  function compute(rowIdx){
    var q = state.Q[rowIdx];
    var scores = state.K.map(function(k){ return q[0]*k[0] + q[1]*k[1]; });
    var d = effDivisor();
    var scaled = scores.map(function(s){ return s / d; });
    var m = Math.max.apply(null, scaled);
    var exps = scaled.map(function(z){ return Math.exp(z - m); });
    var sumExp = exps.reduce(function(a,b){ return a+b; }, 0);
    var weights = exps.map(function(e){ return e / sumExp; });
    var output = [0,1].map(function(c){
      return weights[0]*state.V[0][c] + weights[1]*state.V[1][c] + weights[2]*state.V[2][c];
    });
    return { scores:scores, scaled:scaled, weights:weights, output:output, exps:exps, sumExp:sumExp, max:m, divisor:d };
  }

  /* ---------- Setup: tokens and matrices ---------- */
  var tokenInputs = document.getElementById("tokenInputs");
  var matrixEls = { Q: document.getElementById("qMatrix"), K: document.getElementById("kMatrix"), V: document.getElementById("vMatrix") };
  var matrixInputs = { Q:[], K:[], V:[] };
  var tokenInputEls = [];

  for (var i = 0; i < 3; i++){
    (function(i){
      var row = document.createElement("div"); row.className = "token-row";
      var lab = document.createElement("label"); lab.textContent = "Token " + (i+1); lab.htmlFor = "token-" + i;
      var inp = document.createElement("input"); inp.className = "text-input"; inp.id = "token-" + i; inp.value = state.tokens[i];
      inp.setAttribute("aria-label", "Label for token " + (i+1));
      inp.addEventListener("input", function(){ state.tokens[i] = inp.value; refreshLabels(); });
      row.appendChild(lab); row.appendChild(inp); tokenInputs.appendChild(row);
      tokenInputEls.push(inp);
    })(i);
  }
  ["Q","K","V"].forEach(function(mat){
    for (var r = 0; r < 3; r++){
      (function(mat, r){
        var row = document.createElement("div"); row.className = "mrow";
        var lab = document.createElement("div"); lab.className = "rlabel"; lab.dataset.mat = mat; lab.dataset.row = r;
        row.appendChild(lab);
        matrixInputs[mat][r] = [];
        for (var c = 0; c < 2; c++){
          (function(c){
            var inp = document.createElement("input");
            inp.className = "num-input"; inp.type = "number"; inp.step = "0.5"; inp.inputMode = "decimal";
            inp.value = state[mat][r][c];
            inp.setAttribute("aria-label", mat + " row " + (r+1) + " column " + (c+1));
            inp.addEventListener("input", function(){
              var v = parseFloat(inp.value);
              if (isFinite(v)){ state[mat][r][c] = v; inp.classList.remove("invalid"); }
              else { inp.classList.add("invalid"); }
              refresh();
            });
            row.appendChild(inp);
            matrixInputs[mat][r][c] = inp;
          })(c);
        }
        matrixEls[mat].appendChild(row);
      })(mat, r);
    }
  });

  /* ---------- Query selector ---------- */
  var querySelector = document.getElementById("querySelector");
  var queryButtons = [];
  for (var qi = 0; qi < 3; qi++){
    (function(qi){
      var b = document.createElement("button"); b.type = "button";
      b.addEventListener("click", function(){ state.query = qi; refresh(); });
      querySelector.appendChild(b); queryButtons.push(b);
    })(qi);
  }

  /* ---------- Scaling controls ---------- */
  var scalingToggle = document.getElementById("scalingToggle");
  var divisorRange = document.getElementById("divisorRange");
  var divisorReadout = document.getElementById("divisorReadout");
  var scalingDesc = document.getElementById("scalingDesc");
  scalingToggle.addEventListener("change", function(){ state.scalingOn = scalingToggle.checked; refresh(); });
  divisorRange.addEventListener("input", function(){ state.divisor = parseFloat(divisorRange.value); refresh(); });

  document.getElementById("resetPredictions").addEventListener("click", function(){
    state.rows[state.query] = blankRow(); refresh();
    document.getElementById("step-scores").scrollIntoView({behavior:"smooth", block:"start"});
  });
  document.getElementById("resetAll").addEventListener("click", function(){
    state.tokens = clone(DEFAULTS.tokens); state.Q = clone(DEFAULTS.Q); state.K = clone(DEFAULTS.K); state.V = clone(DEFAULTS.V);
    state.rows = [blankRow(), blankRow(), blankRow()]; state.query = 0;
    state.scalingOn = true; state.divisor = SQRT2;
    scalingToggle.checked = true; divisorRange.value = SQRT2;
    syncSetupInputs(); refresh();
  });
  function syncSetupInputs(){
    tokenInputEls.forEach(function(inp, i){ inp.value = state.tokens[i]; });
    ["Q","K","V"].forEach(function(mat){
      for (var r = 0; r < 3; r++) for (var c = 0; c < 2; c++){
        matrixInputs[mat][r][c].value = state[mat][r][c];
        matrixInputs[mat][r][c].classList.remove("invalid");
      }
    });
  }

  /* ---------- Steps ---------- */
  var STEP_DEFS = [
    { key:"scores", title:"Scores: query against every key",
      formula:function(){ return "s<sub>i</sub> = q · k<sub>i</sub> = q<sub>1</sub>k<sub>i1</sub> + q<sub>2</sub>k<sub>i2</sub>"; },
      explain:"The dot product is large when q and k<sub>i</sub> point in a similar direction with large magnitudes, near zero when they are orthogonal, and negative when they oppose. Predict the three scores for the selected query before revealing them. The substitution below gives you the arithmetic; the result stays hidden." },
    { key:"scaled", title:"Scale the scores",
      formula:function(){ return "z<sub>i</sub> = s<sub>i</sub> / √d<sub>k</sub> = s<sub>i</sub> / " + fmt(effDivisor()) + (state.scalingOn ? "" : " &nbsp;(scaling off)"); },
      explain:"Dot products grow with dimension: if the components of q and k have variance 1, their dot product over d<sub>k</sub> terms has variance d<sub>k</sub>. Dividing by √d<sub>k</sub> restores variance near 1, keeping softmax away from saturation where gradients vanish. Predict the three scaled scores." },
    { key:"weights", title:"Softmax: scores become weights",
      formula:function(){ return "a<sub>i</sub> = exp(z<sub>i</sub>) / Σ<sub>j</sub> exp(z<sub>j</sub>)"; },
      explain:"Exponentiation makes every weight positive and amplifies differences; dividing by the sum forces the row to total exactly 1. Only differences between scores matter: adding the same constant to every z<sub>i</sub> leaves the weights unchanged. Predict three weights, each between 0 and 1, summing to 1." },
    { key:"output", title:"Output: weighted sum of values",
      formula:function(){ return "o = Σ<sub>i</sub> a<sub>i</sub> v<sub>i</sub>"; },
      explain:"The output is a convex combination of the value vectors: it lies inside the triangle spanned by v<sub>1</sub>, v<sub>2</sub>, v<sub>3</sub>, pulled toward the values with the largest weights. Predict both components of o." }
  ];

  var stepsEl = document.getElementById("steps");
  var stepEls = {};
  STEP_DEFS.forEach(function(def, idx){
    var sec = document.createElement("section");
    sec.className = "card step"; sec.id = "step-" + def.key;
    sec.setAttribute("aria-labelledby", "step-" + def.key + "-h");
    sec.innerHTML =
      '<div class="step-head"><div class="step-num" aria-hidden="true">' + (idx+1) + '</div><div>' +
      '<h2 id="step-' + def.key + '-h">' + def.title + '</h2>' +
      '<div class="formula" data-role="formula"></div></div></div>' +
      '<p class="explain">' + def.explain + '</p>' +
      '<div class="locked-note" data-role="locked" hidden></div>' +
      '<div class="pred-table" role="group" aria-label="Prediction and computed values">' +
        '<div class="pred-head"><div>Quantity</div><div>Your prediction</div><div>Computed</div></div>' +
        '<div data-role="rows"></div>' +
      '</div>' +
      '<div class="sum-line" data-role="sumline"></div>' +
      '<div class="breakdown" data-role="breakdown"></div>' +
      '<div data-role="extra"></div>' +
      '<div class="btn-row"><button class="btn primary" type="button" data-role="reveal">Reveal computed values</button></div>' +
      '<p class="hint" data-role="reveal-hint"></p>';
    stepsEl.appendChild(sec);
    var rowsEl = sec.querySelector('[data-role="rows"]');
    var n = def.key === "output" ? 2 : 3;
    var predInputs = [], computedCells = [], labelCells = [];
    for (var j = 0; j < n; j++){
      (function(j){
        var row = document.createElement("div"); row.className = "pred-row";
        var lab = document.createElement("div"); lab.className = "cell-label";
        var predCell = document.createElement("div"); predCell.className = "pred-cell";
        var inp = document.createElement("input");
        inp.className = "num-input"; inp.type = "number"; inp.step = "any"; inp.inputMode = "decimal";
        inp.placeholder = "predict";
        inp.addEventListener("input", function(){
          state.rows[state.query].pred[def.key][j] = inp.value;
          refreshStep(def.key);
          refreshProgress();
        });
        predCell.appendChild(inp);
        var comp = document.createElement("div");
        row.appendChild(lab); row.appendChild(predCell); row.appendChild(comp);
        rowsEl.appendChild(row);
        predInputs.push(inp); computedCells.push(comp); labelCells.push(lab);
      })(j);
    }
    var revealBtn = sec.querySelector('[data-role="reveal"]');
    revealBtn.setAttribute("aria-label", "Reveal computed values for step " + (idx+1) + ": " + def.title);
    revealBtn.addEventListener("click", function(){
      var rowState = state.rows[state.query];
      var preds = rowState.pred[def.key];
      var allValid = preds.every(function(p){ return p !== "" && isFinite(parseFloat(p)); });
      if (!allValid) return;
      rowState.revealed[def.key] = true;
      refresh();
    });
    stepEls[def.key] = {
      sec: sec, def: def, idx: idx, predInputs: predInputs, computedCells: computedCells, labelCells: labelCells,
      formula: sec.querySelector('[data-role="formula"]'),
      locked: sec.querySelector('[data-role="locked"]'),
      sumline: sec.querySelector('[data-role="sumline"]'),
      breakdown: sec.querySelector('[data-role="breakdown"]'),
      extra: sec.querySelector('[data-role="extra"]'),
      revealBtn: revealBtn,
      revealHint: sec.querySelector('[data-role="reveal-hint"]')
    };
  });

  function itemLabels(key){
    var q = esc(token(state.query));
    if (key === "scores") return [0,1,2].map(function(i){ return "s(" + q + ", " + esc(token(i)) + ")"; });
    if (key === "scaled") return [0,1,2].map(function(i){ return "z(" + q + ", " + esc(token(i)) + ")"; });
    if (key === "weights") return [0,1,2].map(function(i){ return "a(" + q + " → " + esc(token(i)) + ")"; });
    return ["o<sub>1</sub>", "o<sub>2</sub>"];
  }

  function breakdownHTML(key, res, revealed){
    var q = state.Q[state.query];
    var lines = [];
    if (key === "scores"){
      lines = [0,1,2].map(function(i){
        var k = state.K[i];
        var expr = "q · k<sub>" + esc(token(i)) + "</sub> = (" + fmt(q[0],2) + ")(" + fmt(k[0],2) + ") + (" + fmt(q[1],2) + ")(" + fmt(k[1],2) + ")";
        return "<div>" + expr + (revealed ? " = <b>" + fmt(res.scores[i]) + "</b>" : " = ?") + "</div>";
      });
    } else if (key === "scaled"){
      lines = [0,1,2].map(function(i){
        return "<div>z<sub>" + esc(token(i)) + "</sub> = " + fmt(res.scores[i]) + " / " + fmt(res.divisor) +
          (revealed ? " = <b>" + fmt(res.scaled[i]) + "</b>" : " = ?") + "</div>";
      });
    } else if (key === "weights"){
      if (!revealed){
        lines = ["<div>a<sub>i</sub> = exp(z<sub>i</sub> − m) / Σ<sub>j</sub> exp(z<sub>j</sub> − m), &nbsp;m = max z = " + fmt(res.max) + "</div>",
                 "<div>exp terms and their sum appear here after you predict.</div>"];
      } else {
        lines = [0,1,2].map(function(i){
          return "<div>exp(z<sub>" + esc(token(i)) + "</sub> − m) = exp(" + fmt(res.scaled[i]) + " − " + fmt(res.max) + ") = " + fmt(res.exps[i]) + "</div>";
        });
        lines.push("<div>Σ exp(z<sub>j</sub> − m) = " + fmt(res.sumExp) + "</div>");
        lines = lines.concat([0,1,2].map(function(i){
          return "<div>a<sub>" + esc(token(i)) + "</sub> = " + fmt(res.exps[i]) + " / " + fmt(res.sumExp) + " = <b>" + fmt(res.weights[i]) + "</b></div>";
        }));
      }
    } else if (key === "output"){
      lines = [0,1].map(function(c){
        var terms = [0,1,2].map(function(i){ return "(" + fmt(res.weights[i]) + ")(" + fmt(state.V[i][c],2) + ")"; }).join(" + ");
        return "<div>o<sub>" + (c+1) + "</sub> = " + terms + (revealed ? " = <b>" + fmt(res.output[c]) + "</b>" : " = ?") + "</div>";
      });
    }
    return '<div class="btitle">Substitution for query “' + esc(token(state.query)) + '”</div>' + lines.join("");
  }

  function weightsExtraHTML(res){
    var bars = [0,1,2].map(function(i){
      var pct = Math.max(0, Math.min(100, res.weights[i] * 100));
      return '<div class="bar-row"><div class="blabel">' + esc(token(i)) + '</div>' +
        '<div class="bar-track"><div class="bar-fill" style="width:' + pct.toFixed(1) + '%"></div></div>' +
        '<div class="bar-val">' + fmt(res.weights[i]) + '</div></div>';
    }).join("");
    var sum = res.weights.reduce(function(a,b){ return a+b; }, 0);
    return '<div class="bars" aria-label="Attention weights as bars">' + bars + '</div>' +
      '<div class="sum-line">Row sum: ' + res.weights.map(function(w){ return fmt(w); }).join(" + ") +
      ' = <span class="ok">' + fmt(sum) + '</span></div>' +
      '<div class="mini-toggle"><span>Scaling is currently <strong>' + (state.scalingOn ? "on (÷ " + fmt(state.divisor) + ")" : "off (÷ 1)") +
      '</strong>. Flip it and watch the bars: without scaling the largest score takes a bigger share.</span>' +
      '<button class="btn" type="button" id="miniScalingToggle">' + (state.scalingOn ? "Turn scaling off" : "Turn scaling on") + '</button></div>';
  }

  function outputExtraHTML(res){
    var pts = state.V.map(function(v, i){ return { x:v[0], y:v[1], label:token(i), w:res.weights[i] }; });
    var all = pts.concat([{x:res.output[0], y:res.output[1]}]);
    var xs = all.map(function(p){ return p.x; }), ys = all.map(function(p){ return p.y; });
    var minX = Math.min.apply(null, xs.concat([0])), maxX = Math.max.apply(null, xs.concat([0]));
    var minY = Math.min.apply(null, ys.concat([0])), maxY = Math.max.apply(null, ys.concat([0]));
    var padX = Math.max(0.25, (maxX-minX)*0.2), padY = Math.max(0.25, (maxY-minY)*0.2);
    minX -= padX; maxX += padX; minY -= padY; maxY += padY;
    var W = 320, H = 260, L = 34, R = 14, T = 14, B = 30;
    function X(x){ return L + (x-minX)/(maxX-minX)*(W-L-R); }
    function Y(y){ return H-B - (y-minY)/(maxY-minY)*(H-T-B); }
    var tri = pts.map(function(p){ return X(p.x).toFixed(1) + "," + Y(p.y).toFixed(1); }).join(" ");
    var svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Value vectors and output point in two dimensions">';
    svg += '<line x1="' + X(minX) + '" y1="' + Y(0) + '" x2="' + X(maxX) + '" y2="' + Y(0) + '" stroke="var(--line)" stroke-width="1"/>';
    svg += '<line x1="' + X(0) + '" y1="' + Y(minY) + '" x2="' + X(0) + '" y2="' + Y(maxY) + '" stroke="var(--line)" stroke-width="1"/>';
    svg += '<polygon points="' + tri + '" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1" stroke-dasharray="4 3"/>';
    pts.forEach(function(p){
      var r = 5 + p.w*7;
      svg += '<circle cx="' + X(p.x) + '" cy="' + Y(p.y) + '" r="' + r.toFixed(1) + '" fill="var(--rose)" opacity="0.75"/>';
      svg += '<text x="' + (X(p.x)+10) + '" y="' + (Y(p.y)-8) + '" font-size="12" fill="var(--ink)" font-family="IBM Plex Sans, sans-serif">v ' + esc(p.label) + ' (' + fmt(p.w,2) + ')</text>';
    });
    var ox = X(res.output[0]), oy = Y(res.output[1]);
    svg += '<rect x="' + (ox-7) + '" y="' + (oy-7) + '" width="14" height="14" transform="rotate(45 ' + ox + ' ' + oy + ')" fill="var(--accent)" stroke="var(--panel)" stroke-width="2"/>';
    svg += '<text x="' + (ox+12) + '" y="' + (oy+16) + '" font-size="12" font-weight="700" fill="var(--ink)" font-family="IBM Plex Sans, sans-serif">o = (' + fmt(res.output[0],2) + ', ' + fmt(res.output[1],2) + ')</text>';
    svg += '<text x="' + (W-R-4) + '" y="' + (H-8) + '" font-size="11" text-anchor="end" fill="var(--muted)">component 1</text>';
    svg += '<text x="6" y="' + (T+4) + '" font-size="11" fill="var(--muted)">comp. 2</text>';
    svg += '</svg>';
    var best = res.weights.indexOf(Math.max.apply(null, res.weights));
    return '<div class="plot-wrap">' + svg +
      '<p class="plot-caption">Value vectors (circles, sized by weight), their triangle, and the output o (diamond). A convex combination cannot leave the triangle.</p></div>' +
      '<div class="verdict">For query “' + esc(token(state.query)) + '”, the largest weight is on “' + esc(token(best)) + '” (' + fmt(res.weights[best]) +
      '), so o = (' + fmt(res.output[0]) + ', ' + fmt(res.output[1]) + ') sits closest to v<sub>' + esc(token(best)) + '</sub>. ' +
      'Change any input, the divisor, or the scaling toggle: every revealed value above recomputes from the current numbers.</div>';
  }

  function refreshStep(key){
    var el = stepEls[key];
    var rowState = state.rows[state.query];
    var res = compute(state.query);
    var revealed = rowState.revealed[key];
    var prevKey = el.idx > 0 ? STEP_KEYS[el.idx-1] : null;
    var unlocked = !prevKey || rowState.revealed[prevKey];
    el.sec.classList.toggle("done", revealed);
    el.formula.innerHTML = el.def.formula();
    var labels = itemLabels(key);
    var values = res[key];
    var preds = rowState.pred[key];

    el.locked.hidden = unlocked;
    if (!unlocked){
      el.locked.textContent = "Locked until step " + el.idx + " is revealed for query “" + token(state.query) + "”: this step consumes its result, so predicting it now would be guessing without the input.";
    }
    el.predInputs.forEach(function(inp, j){
      if (document.activeElement !== inp) inp.value = preds[j];
      inp.disabled = !unlocked || revealed;
      inp.setAttribute("aria-label", "Your prediction for " + labels[j].replace(/<[^>]+>/g,""));
    });
    el.labelCells.forEach(function(cell, j){ cell.innerHTML = labels[j]; });
    el.computedCells.forEach(function(cell, j){
      if (!revealed){
        cell.innerHTML = '<span class="computed hidden-val" aria-label="hidden until you predict">? hidden</span>';
      } else {
        var pred = parseFloat(preds[j]);
        var diff = pred - values[j];
        var ad = Math.abs(diff), tol = TOL[key];
        var cls = ad <= tol ? "close" : (ad <= tol*3 ? "" : "far");
        var word = ad <= tol ? "close" : (ad <= tol*3 ? "near" : "far");
        cell.innerHTML = '<span class="computed">' + fmt(values[j]) + '</span>' +
          '<span class="diff ' + cls + '">pred ' + fmt(pred) + ' · diff ' + fmtSigned(diff) + ' (' + word + ')</span>';
      }
    });

    if (key === "weights" && !revealed && unlocked){
      var entered = preds.filter(function(p){ return p !== "" && isFinite(parseFloat(p)); });
      if (entered.length){
        var s = entered.reduce(function(a,p){ return a + parseFloat(p); }, 0);
        el.sumline.innerHTML = "Sum of your predicted weights so far: " + fmt(s) +
          (entered.length === 3 ? (Math.abs(s-1) <= 0.02 ? ' <span class="ok">consistent with a softmax row</span>' : ' <span style="color:var(--rose)">a softmax row must sum to 1</span>') : " (target: 1)");
      } else el.sumline.innerHTML = "";
    } else el.sumline.innerHTML = "";

    el.breakdown.innerHTML = unlocked ? breakdownHTML(key, res, revealed) :
      '<div class="btitle">Substitution</div><div>Appears once the previous step is revealed.</div>';

    if (key === "weights" && revealed){
      el.extra.innerHTML = weightsExtraHTML(res);
      var mini = document.getElementById("miniScalingToggle");
      if (mini) mini.addEventListener("click", function(){
        state.scalingOn = !state.scalingOn; scalingToggle.checked = state.scalingOn; refresh();
      });
    } else if (key === "output" && revealed){
      el.extra.innerHTML = outputExtraHTML(res);
    } else {
      el.extra.innerHTML = "";
    }

    var allValid = preds.every(function(p){ return p !== "" && isFinite(parseFloat(p)); });
    el.revealBtn.disabled = !unlocked || revealed || !allValid;
    el.revealBtn.textContent = revealed ? "Revealed" : "Reveal computed values";
    el.revealHint.textContent = revealed
      ? "Prediction locked beside the computed value. Edits above now update the computed side live; “Predict again” hides this row."
      : (!unlocked ? "Reveal the previous step first."
        : (allValid ? "Prediction entered. Reveal when ready." : "Enter a prediction for every quantity to enable reveal. Nothing is shown before that."));
  }

  /* ---------- Progress and experiments ---------- */
  var progressEl = document.getElementById("progress");
  var progressHint = document.getElementById("progressHint");
  function refreshProgress(){
    var rowState = state.rows[state.query];
    var names = ["Scores","Scale","Softmax","Output"];
    var firstOpen = STEP_KEYS.findIndex(function(k){ return !rowState.revealed[k]; });
    progressEl.innerHTML = STEP_KEYS.map(function(k, i){
      var cls = rowState.revealed[k] ? "done" : (i === firstOpen ? "current" : "");
      var mark = rowState.revealed[k] ? "✓" : (i+1);
      return '<span class="pstep ' + cls + '"><span class="n">' + mark + '</span>' + names[i] + '</span>';
    }).join("");
    var doneRows = state.rows.filter(function(r){ return STEP_KEYS.every(function(k){ return r.revealed[k]; }); }).length;
    progressHint.textContent = "Query “" + token(state.query) + "”: " +
      STEP_KEYS.filter(function(k){ return rowState.revealed[k]; }).length + " of 4 steps revealed. " +
      doneRows + " of 3 query rows completed in full.";
    var unlocked = rowState.revealed.output;
    ["expDouble","expZero","expSameKeys","expSwapV"].forEach(function(id){
      document.getElementById(id).disabled = !unlocked;
    });
  }
  document.getElementById("expDouble").addEventListener("click", function(){
    state.Q[state.query] = state.Q[state.query].map(function(x){ return x*2; }); syncSetupInputs(); refresh();
  });
  document.getElementById("expZero").addEventListener("click", function(){
    state.Q[state.query] = [0,0]; syncSetupInputs(); refresh();
  });
  document.getElementById("expSameKeys").addEventListener("click", function(){
    state.K = [clone(state.K[0]), clone(state.K[0]), clone(state.K[0])]; syncSetupInputs(); refresh();
  });
  document.getElementById("expSwapV").addEventListener("click", function(){
    var tmp = state.V[0]; state.V[0] = state.V[2]; state.V[2] = tmp; syncSetupInputs(); refresh();
  });

  function refreshLabels(){
    document.querySelectorAll(".rlabel").forEach(function(lab){
      var r = parseInt(lab.dataset.row, 10);
      lab.textContent = token(r);
      lab.classList.toggle("query-row", lab.dataset.mat === "Q" && r === state.query);
    });
    queryButtons.forEach(function(b, i){
      b.textContent = token(i);
      b.setAttribute("aria-pressed", i === state.query ? "true" : "false");
      b.setAttribute("aria-label", "Examine query row " + token(i));
    });
    refresh();
  }
  function refresh(){
    divisorReadout.textContent = state.scalingOn ? ("÷ " + fmt(state.divisor)) : "÷ 1 (off)";
    divisorRange.disabled = !state.scalingOn;
    scalingDesc.textContent = state.scalingOn
      ? "On: divisor = " + fmt(state.divisor) + (Math.abs(state.divisor - SQRT2) < 0.005 ? " = √2, the standard √d_k." : " (exploration value; standard is √2 ≈ 1.414).")
      : "Off: divisor = 1, raw scores enter softmax.";
    document.querySelectorAll(".rlabel").forEach(function(lab){
      var r = parseInt(lab.dataset.row, 10);
      lab.textContent = token(r);
      lab.classList.toggle("query-row", lab.dataset.mat === "Q" && r === state.query);
    });
    queryButtons.forEach(function(b, i){
      b.textContent = token(i);
      b.setAttribute("aria-pressed", i === state.query ? "true" : "false");
    });
    STEP_KEYS.forEach(refreshStep);
    refreshProgress();
  }
  refresh();
})();
