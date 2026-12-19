// The wall behind the panel, relit live. The wall's shape and colour are pre-rendered maps
// (tools/ui-lab/slate2.py, wall()); this shades them with the same light model as tools/ui-lab/material.py
// (ambient + 1.25 x diffuse, cast shadows marched over the height map, a little specular, the renderer's 1.15 gamma)
// and then lays the old torch glow and vignette over them. With the default scene it looks like the static wall
// (ui/img/backdrop.jpg). Every setting only nudges that: the settings are in scenes.js. Rules: STYLE.md, "Background".
//
// Drawn in four passes, so that a frame only does the work that changes from frame to frame. On a laptop's built-in
// graphics the whole wall in one pass took 20-35 ms, which at 30 frames a second left nothing for the page itself.
//   LIT    the stone as the light falls on it: shadows, shading, specular. Only depends on the time of day, the
//          weather on the stone and indoors, so it's only redrawn when those change (into float textures, so nothing
//          is lost). Also keeps what the window, the threat's glow and lightning add, per unit of each.
//   NOISE  the slow, soft noise behind the threat's embers, the fog banks and the eerie wisps, at a quarter of the
//          size each way and smoothly scaled up: they have no fine detail to lose.
//   FRAME  everything that moves, on top of LIT: torch, rain, snow, the window, lightning, fog, eeriness, vignette.
//   BLUR   the 1.5 CSS px blur the wall is shown with (it was a CSS filter, which the browser redid on every frame),
//          across and then down: the same Gaussian, in a few reads a pixel instead of dozens.
// The maths is the one-pass shader's, only split up; the result looks the same.

const VERT = `#version 300 es
in vec2 a; void main() { gl_Position = vec4(a, 0., 1.); }`;

const COMMON = `#version 300 es
precision highp float;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float a = .5, s = 0.; for (int i = 0; i < 4; i++) { s += a * vnoise(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
const float ON = .001;
float sdBox(vec2 p, vec2 b) { vec2 d = abs(p) - b; return length(max(d, 0.)) + min(max(d.x, d.y), 0.); }
`;

// Where a pixel is: s, the screen (y down); P, the screen in aspect units; w, the wall's texture coordinates. The wall
// covers a box 20 CSS px past each edge, as the static picture does, so the two line up exactly. sv: s in that box.
const PLACE = `
uniform vec2 uRes;
uniform float uWallAspect;
uniform float uPad;                    // 20 CSS px in canvas pixels
vec2 wallAt(vec2 s, out vec2 sv) {
  vec2 R = uRes + 2. * uPad; sv = (s * uRes + uPad) / R;
  float ap = R.x / R.y;
  return ap > uWallAspect ? vec2(sv.x, .5 + (sv.y - .5) * uWallAspect / ap) : vec2(.5 + (sv.x - .5) * ap / uWallAspect, sv.y);
}
`;

const LIT = COMMON + PLACE + `
uniform sampler2D uAlb, uNrm, uMsk;
uniform vec2 uTexel;
uniform float uHmax;
uniform vec3 uKeyDir;                  // the light on the stone, always from the left
uniform float uAmb;                    // ambient share
uniform float uWin;                    // 1 indoors
uniform float uWet, uFrost;
layout(location = 0) out vec4 oLit;    // the lit stone; a: the joints (masks r), where rain runs
layout(location = 1) out vec4 oEmber;  // what the threat's red glow from below lights, per unit
layout(location = 2) out vec4 oWin;    // what the window's daylight lights, per unit
layout(location = 3) out vec4 oFlash;  // what lightning lights, per unit

// Cast shadow from the height map, marched toward the light (Plate.render: 12 steps of a texel, softness 3).
float shadow(vec2 uv, float h0, vec3 L) {
  vec2 d = normalize(L.xy); float rise = L.z / length(L.xy), occ = 0.;
  for (int i = 1; i <= 12; i++) {
    float s = float(i);
    occ = max(occ, texture(uNrm, uv + d * s * uTexel).b * uHmax - h0 - s * rise);
  }
  return 1. - .75 * clamp(occ / 3., 0., 1.);
}

void main() {
  vec2 s = gl_FragCoord.xy / uRes; s.y = 1. - s.y;
  vec2 sv, w = wallAt(s, sv);

  vec3 alb = pow(texture(uAlb, w).rgb, vec3(1.15));
  vec4 nt = texture(uNrm, w);
  vec3 n = vec3(nt.rg * 2. - 1., 0.); n.z = sqrt(max(1. - dot(n.xy, n.xy), 0.));
  float h0 = nt.b * uHmax;
  vec3 mk = texture(uMsk, w).rgb;
  float ao = mk.b, outside = 1. - uWin;

  // weather on the stone (outside only), kept slight: a little darker when wet, a little frost on the top edges
  float wet = uWet * outside;
  alb *= 1. - .17 * wet * (.7 + .3 * mk.r);
  float frost = uFrost * outside * smoothstep(.15, .6, mk.g);
  alb = mix(alb, vec3(.42, .43, .45), frost * .34);

  // the wall as material.py lights it
  vec3 L = normalize(uKeyDir), V = vec3(0, 0, 1);
  float sh = shadow(w, h0, L), dk = max(dot(n, L), 0.);
  vec3 col = alb * (uAmb + (1. - uAmb) * 1.25 * dk) * sh * ao;
  float gloss = mix(12., 28., wet), sp = mix(.08, .2, wet);
  col += pow(max(dot(n, normalize(L + V)), 0.), gloss) * sp * .35 * sh;
  oLit = vec4(col, mk.r);

  oEmber = vec4(alb * (.5 + max(n.y, 0.)) * ao, 1.);
  oWin = vec4(alb * (.3 + 1.25 * dk) * sh * ao * 1.2, 1.);
  vec3 fl = normalize(vec3(-.35, -.8, .6));               // lightning comes from high up on the left
  oFlash = vec4(alb * (.4 + 1.25 * max(dot(n, fl), 0.)) * sh, 1.);
}`;

// The three noise fields, each only while its effect is on. r: embers, g: fog banks, b: eerie wisps.
const NOISE = COMMON + `
uniform vec2 uRes;                     // this texture's size
uniform float uAspect;                 // the screen's (the wall's canvas), not this texture's rounded one
uniform float uT, uThreat, uFog, uEerie;
out vec4 o;
void main() {
  vec2 s = gl_FragCoord.xy / uRes; s.y = 1. - s.y;
  vec2 P = vec2(s.x * uAspect, s.y);
  o = vec4(uThreat > ON ? fbm(P * 2.2 + vec2(0., uT * .05)) : 0.,
           uFog > ON ? fbm(P * vec2(1.1, 2.2) + vec2(uT * .03, uT * .004)) : 0.,
           uEerie > ON ? fbm(P * 2.4 + vec2(0., -uT * .03) + fbm(P * 1.1 + uT * .01)) : 0., 1.);
}`;

const FRAME = COMMON + PLACE + `
const float CANDLE_WALL = 1.07;        // the candles' light on the wall at full strength
uniform sampler2D uLit, uEmber, uWinLit, uFlashLit, uNoise;
uniform float uT;
uniform float uGlow;                   // the torch glow's strength (flickers)
uniform vec3 uTint;                    // time of day and weather: a slight shift in colour and strength
uniform float uWin;                    // 1 indoors: a faint patch of daylight from a window
uniform vec3 uWinCol;
uniform vec4 uWinRect;                 // the patch: centre x, y (screen, x in aspect units), half w, h
uniform float uRain, uFog, uSnow, uThreat, uEerie, uFlash;
uniform vec3 uFogCol;
uniform float uCandle;                 // how much the candles on the panel's top edge light the wall (scenes.js)
uniform vec4 uCandles[8];              // each flame: where (x, y, in P), how far its light reaches (P), its strength
uniform int uCandleN;
uniform vec4 uCandleBox;               // where their light reaches at all (P): x0, y0, x1, y1; nothing is worked out outside
out vec4 o;

// The light a two-light arched window throws on the wall, nearly straight on. q: patch space, -1..1.
float lancet(vec2 q, float cx) {
  float hw = .44, top = -1. + hw;
  return min(sdBox(q - vec2(cx, (top + 1.) * .5), vec2(hw, (1. - top) * .5)), length(q - vec2(cx, top)) - hw);
}
float windowLight(vec2 P, out vec2 q) {
  q = P - uWinRect.xy;
  q.x -= q.y * .1;                                    // only a slight lean: the light comes from the left
  q /= uWinRect.zw;
  float d = min(lancet(q, -.5), lancet(q, .5));
  d = max(d, -(abs(q.y - .18) - .035));               // the transom
  float m = 1. - smoothstep(-.03, .03, d * uWinRect.z);
  float d1 = abs(fract(q.x * 2.6 + q.y * 1.6) - .5), d2 = abs(fract(q.x * 2.6 - q.y * 1.6) - .5);
  return m * mix(.75, 1., smoothstep(.02, .07, min(d1, d2)));   // the leading, faint
}

// Rain on the window glass: drops sliding down; their shadows fall in the patch.
float glassRain(vec2 q) {
  float k = 0.;
  for (int l = 0; l < 2; l++) {
    vec2 g = q * vec2(9. + float(l) * 5., 1.);
    float col = floor(g.x), r = hash(vec2(col, float(l)));
    float y = fract(r * 7. - uT * (.12 + .25 * r)) * 2.6 - 1.3;
    float dx = abs(fract(g.x) - .5 - (r - .5) * .4);
    float drop = smoothstep(.24, .08, length(vec2(dx * 1.4, (q.y - y) * 7.)));
    float trail = smoothstep(.1, .0, dx) * smoothstep(y - .9, y, q.y) * step(q.y, y) * .6;
    k = max(k, max(drop, trail) * step(.35, r));
  }
  return k;
}

// Snowflakes drifting down, in a few depths. Very sparse on purpose.
float flakes(vec2 P, float t) {
  float s = 0.;
  for (int l = 0; l < 3; l++) {
    float z = 1. + float(l) * .7;
    vec2 p = P * 7. * z + vec2(sin(t * .3 + float(l)) * .4, -t * (.35 / z + .2));
    vec2 c = floor(p), f = fract(p) - .5;
    float h = hash(c + float(l) * 31.);
    f += (vec2(hash(c + 3.), hash(c + 7.)) - .5) * .6;
    s += smoothstep(.13 / z, .0, length(f)) * step(.85, h) * (1.1 - float(l) * .3);
  }
  return s;
}

void main() {
  vec2 s = gl_FragCoord.xy / uRes; s.y = 1. - s.y;                 // screen, y down
  float a = uRes.x / uRes.y;
  vec2 P = vec2(s.x * a, s.y);
  vec2 sv, w = wallAt(s, sv);
  ivec2 px = ivec2(gl_FragCoord.xy);
  vec4 lit = texelFetch(uLit, px, 0);
  vec3 col = lit.rgb;
  float outside = 1. - uWin;
  vec3 nz = uThreat > ON || uFog > ON || uEerie > ON ? texture(uNoise, gl_FragCoord.xy / uRes).rgb : vec3(0.);
  // Each effect below is skipped while it's off (ON: below a thousandth it can't be seen anyway). The branches depend
  // only on uniforms, so the whole screen takes the same path and skipping is free.
  // water running down the joints, faint
  if (uRain * outside > ON) {
    float run = smoothstep(.85, 1., fract(w.y * 22. - uT * (.5 + .4 * hash(vec2(floor(w.x * 500.), 1.))) + hash(vec2(floor(w.x * 500.), 2.)) * 9.));
    col += vec3(.05) * run * smoothstep(.3, .8, lit.a) * min(uRain, 1.) * outside;
  }

  // the torch glow from the upper left, warm, as on the static wall
  float torch = exp(-(pow((w.x - .1) / .6, 2.) + pow((w.y - .3) / .7, 2.)));
  col *= (.04 + uGlow * torch) * vec3(1.1, .78, .52) * .8;
  col *= uTint;

  // the candles on the panel's top edge: warm light on the stone above them, lit from below like the threat's glow
  // (so the joints' lower lips catch it); soft round the flames, with a faint wide spill
  if (uCandle > ON && all(greaterThan(P, uCandleBox.xy)) && all(lessThan(P, uCandleBox.zw))) {
    float c = 0.;
    for (int i = 0; i < 8; i++) {
      if (i >= uCandleN) break;
      vec2 d = (P - uCandles[i].xy) / uCandles[i].z;
      float r2 = dot(d, d);
      c += uCandles[i].w * (.65 * exp(-r2 * 1.6) + .35 / (1. + r2 * 5.));
    }
    col += texelFetch(uEmber, px, 0).rgb * vec3(1., .6, .3) * c * uCandle * CANDLE_WALL;
  }

  // indoors: a faint patch of daylight from a window, with rain or snow on the glass
  vec2 q; float win = 0.;
  if (uWin > ON) {
    win = windowLight(P, q) * uWin;
    if (uRain > ON) win *= 1. - min(uRain, 1.) * glassRain(q) * .6;
    if (uSnow > ON) win *= 1. - uSnow * min(flakes(P * .6, uT * .6), 1.) * .4;
    col += texelFetch(uWinLit, px, 0).rgb * uWinCol * win;
  }

  // threat: a faint red glow from below, uneven like embers
  if (uThreat > ON) {
    float ember = smoothstep(.35, 1., s.y) * (.5 + .9 * nz.r);
    col += texelFetch(uEmber, px, 0).rgb * vec3(.85, .08, .03) * uThreat * ember;
  }

  // lightning: a short cold brightening, through the window indoors
  if (uFlash > 0.) col += texelFetch(uFlashLit, px, 0).rgb * vec3(.85, .88, 1.) * uFlash * mix(1., win * 2. + .15, uWin);

  // fog: a thin haze drifting in banks
  if (uFog > ON) {
    float bank = smoothstep(.3, .78, nz.g + .25 * (s.y - .5));
    col = mix(col, uFogCol, clamp(uFog * (.3 + .9 * bank), 0., .48));
  }

  // snow falling in front of the wall, outside: a few faint flakes
  if (uSnow * outside > ON) col += vec3(.05, .05, .055) * min(flakes(P, uT), 1.) * uSnow * outside;

  // eeriness: the colour drains a little; very faint pale wisps
  float lum = dot(col, vec3(.3, .59, .11));
  col = mix(col, lum * vec3(.94, 1., .98), uEerie * .5);
  if (uEerie > ON) {
    float wisp = smoothstep(.55, .88, nz.b);
    col += vec3(.02, .027, .025) * wisp * uEerie;
  }

  // the renderer's gamma, then the page's vignette as CSS drew it over the picture (ellipse at 50% 48%,
  // farthest corner, clear to 10 %, 82 % black at 70 %, on the same padded box)
  col = pow(max(col, 0.), vec3(1. / 1.15));
  vec2 e = (sv - vec2(.5, .48)) / vec2(.5, .48);
  col *= 1. - .82 * clamp((length(e) / 1.4743 - .1) / .6, 0., 1.);
  o = vec4(col + (hash(gl_FragCoord.xy + uT) - .5) / 255., 1.);
}`;

// A Gaussian with the deviation the page's CSS blur had, edges clamped; one direction a pass (uDir), which together
// make the same 2D Gaussian. Applied before the canvas is scaled up rather than after: the two commute, so it looks
// the same.
const BLUR = `#version 300 es
precision highp float;
uniform sampler2D uImg;
uniform float uSigma;                  // in canvas pixels
uniform ivec2 uDir;                    // (1, 0) across, (0, 1) down
out vec4 o;
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy), hi = textureSize(uImg, 0) - 1;
  int r = min(int(ceil(uSigma * 3.)), 4);
  float k = -.5 / (uSigma * uSigma);
  vec3 s = vec3(0.); float ws = 0.;
  for (int i = -4; i <= 4; i++) {
    if (abs(i) > r) continue;
    float w = exp(float(i * i) * k);
    s += w * texelFetch(uImg, clamp(p + uDir * i, ivec2(0), hi), 0).rgb; ws += w;
  }
  o = vec4(s / ws, 1.);
}`;

const WALL = { w: 1600, h: 1000, hmax: 30 };   // must match WALL and WALL_HMAX in slate2.py
const SCALE = 0.5;                             // drawn at half the screen's CSS size
const MAX_W = 1280;                            // and never wider than this, so big screens cost the same
const NOISE_DIV = 4;                           // the noise fields at a quarter of that, each way
const BLUR_CSS = 1.5;                          // the blur the wall is shown with, in CSS px
const FPS = 30;
// texture units: 0-2 the wall's maps, 3 the frame before its blur, 4-7 the lit stone (LIT's outputs), 8 the noise,
// 9 the frame blurred across
const U_SHARP = 3, U_LIT = 4, U_NOISE = 8, U_HALF = 9;

function load(src) {
  return new Promise((ok, fail) => { const i = new Image(); i.onload = () => ok(i); i.onerror = fail; i.src = src; });
}

/**
 * Starts the backdrop on a canvas. Returns null without WebGL 2 or float render targets (the page then keeps its
 * static backdrop.jpg).
 * setScene(target, playing): the light to fade to (from scenes.js); time only runs while playing.
 * flash(strength): lightning.
 * setCandles(list): where the flames on the panel are, so their light falls on the wall round them.
 */
export function createBackdrop(canvas, { img = 'ui/img/' } = {}) {
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'low-power' });
  if (!gl || !gl.getExtension('EXT_color_buffer_float')) return null;
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
  // a program, with its uniforms' locations by name, and its samplers set to their texture units
  const program = (frag, samplers = {}) => {
    const p = gl.createProgram();
    gl.attachShader(p, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, frag));
    gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {};
    for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) {
      const name = gl.getActiveUniform(p, i).name; u[name] = gl.getUniformLocation(p, name);
    }
    gl.useProgram(p);
    for (const [name, unit] of Object.entries(samplers)) gl.uniform1i(u[name], unit);
    return { p, u };
  };
  const lit = program(LIT, { uAlb: 0, uNrm: 1, uMsk: 2 });
  const noise = program(NOISE);
  const frame_ = program(FRAME, { uLit: U_LIT, uEmber: U_LIT + 1, uWinLit: U_LIT + 2, uFlashLit: U_LIT + 3, uNoise: U_NOISE });
  const blurX = program(BLUR, { uImg: U_SHARP }), blurY = program(BLUR, { uImg: U_HALF });
  gl.useProgram(lit.p);
  gl.uniform2f(lit.u.uTexel, 1 / WALL.w, 1 / WALL.h); gl.uniform1f(lit.u.uHmax, WALL.hmax);
  for (const pr of [lit, frame_]) { gl.useProgram(pr.p); gl.uniform1f(pr.u.uWallAspect, WALL.w / WALL.h); }

  // the render targets, sized with the canvas in resize()
  const target_ = (unit, filter) => {
    const tex = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, filter], [gl.TEXTURE_MAG_FILTER, filter],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    return { tex, unit };
  };
  const sharp = target_(U_SHARP, gl.NEAREST), sharpFbo = gl.createFramebuffer();
  const litTex = [0, 1, 2, 3].map(i => target_(U_LIT + i, gl.NEAREST)), litFbo = gl.createFramebuffer();
  const noiseTex = target_(U_NOISE, gl.LINEAR), noiseFbo = gl.createFramebuffer();
  const half = target_(U_HALF, gl.NEAREST), halfFbo = gl.createFramebuffer();
  const allocate = (t, fmt, w, h) => {
    gl.activeTexture(gl.TEXTURE0 + t.unit);
    if (fmt === gl.RGBA8) gl.texImage2D(gl.TEXTURE_2D, 0, fmt, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    else gl.texImage2D(gl.TEXTURE_2D, 0, fmt, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
  };
  const attach = (fbo, ts) => {
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    ts.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t.tex, 0));
    gl.drawBuffers(ts.map((t, i) => gl.COLOR_ATTACHMENT0 + i));
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  };

  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let held = 0, cur = null, target = null, playing = false, t = 0, last = 0, flashV = 0, flashes = [], raf = 0, ready = false;
  let lightNow = { flick: 0, amount: 0, flash: 0, t: 0 };     // the torch as drawn last, for the panel's candlelight
  let litKey = '', noiseW = 0, noiseH = 0;
  let candles = [];                                           // the flames on the panel, from the page (setCandles)

  const textures = Promise.all(['wall-albedo.jpg', 'wall-normal.jpg', 'wall-masks.jpg'].map(f => load(img + f))).then(imgs => {
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    imgs.forEach((im, i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, im);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    });
    ready = true; canvas.classList.add('ready'); wake();
  });

  function resize() {
    const k = Math.min(SCALE, MAX_W / innerWidth);
    const w = Math.max(2, Math.round(innerWidth * k)), h = Math.max(2, Math.round(innerHeight * k));
    if (canvas.width === w && canvas.height === h && litKey) return;
    canvas.width = w; canvas.height = h;
    allocate(sharp, gl.RGBA8, w, h); attach(sharpFbo, [sharp]);
    allocate(half, gl.RGBA16F, w, h); attach(halfFbo, [half]);
    for (const tx of litTex) allocate(tx, gl.RGBA16F, w, h);
    attach(litFbo, litTex);
    noiseW = Math.max(1, Math.round(w / NOISE_DIV)); noiseH = Math.max(1, Math.round(h / NOISE_DIV));
    allocate(noiseTex, gl.RGBA16F, noiseW, noiseH); attach(noiseFbo, [noiseTex]);
    litKey = '';                                  // redraw the lit stone at the new size
  }

  // ease every number toward the target; about 3-5 s to settle. Within a ten-thousandth it's there: so the lit stone
  // stops being redrawn once the light has settled, rather than creeping on for ever while sound plays.
  function ease(c, tg, k) {
    const step = (v, to) => Math.abs(to - v) < 1e-4 ? to : v + (to - v) * k;
    for (const key in tg) {
      if (Array.isArray(tg[key])) c[key] = c[key].map((v, i) => step(v, tg[key][i]));
      else c[key] = step(c[key], tg[key]);
    }
  }
  const settled = () => Object.keys(target).every(k => Array.isArray(target[k])
    ? target[k].every((v, i) => Math.abs(v - cur[k][i]) < 2e-3) : Math.abs(target[k] - cur[k]) < 2e-3);
  const moving = () => playing && !reduce.matches && !document.hidden;

  function frame(now) {
    raf = 0;
    const dt = Math.min((now - last) / 1000, 0.1);
    if (dt < 1 / FPS - 0.004) { raf = requestAnimationFrame(frame); return; }
    last = now;
    if (moving()) t += dt;
    ease(cur, target, 1 - Math.exp(-dt / 1.1));
    // lightning: a short brightening that flickers once and dies away; with reduced motion only a slow one
    flashes = flashes.filter(f => now - f.at < 1500);
    flashV = 0;
    for (const f of flashes) {
      const x = (now - f.at) / 1000;
      flashV += reduce.matches ? f.s * 0.35 * Math.sin(Math.min(x / 1.5, 1) * Math.PI)
        : f.s * (Math.exp(-x / 0.09) + 0.6 * Math.exp(-Math.max(x - 0.16, 0) / 0.12) * (x > 0.16));
    }
    draw();
    if (moving() || flashes.length || !settled()) raf = requestAnimationFrame(frame);
  }

  function draw() {
    resize();
    const c = cur, W = canvas.width, H = canvas.height, pad = 20 * W / innerWidth;
    // the torch's flicker and the threat's slow pulse are worked out here, once per frame
    const flick = 1 + c.flicker * (0.6 * Math.sin(t * 7.3) * Math.sin(t * 2.9 + 1) + 0.4 * Math.sin(t * 17.1 + Math.sin(t * 3)));
    const pulse = 0.8 + 0.2 * Math.sin(t * Math.PI * 2 / 6);
    const threat = c.threat * pulse;
    lightNow = { flick: c.flicker ? (flick - 1) / c.flicker : 0, amount: c.flicker, flash: Math.max(flashV, held), t };

    // the lit stone, only when its light has changed
    const key = [...c.keyDir, c.amb, c.win, c.wet, c.frost, W, H].join();
    if (key !== litKey) {
      litKey = key;
      const { u } = lit; gl.useProgram(lit.p);
      gl.uniform2f(u.uRes, W, H); gl.uniform1f(u.uPad, pad);
      gl.uniform3fv(u.uKeyDir, c.keyDir); gl.uniform1f(u.uAmb, c.amb); gl.uniform1f(u.uWin, c.win);
      gl.uniform1f(u.uWet, c.wet); gl.uniform1f(u.uFrost, c.frost);
      gl.bindFramebuffer(gl.FRAMEBUFFER, litFbo); gl.viewport(0, 0, W, H);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    // the noise, only while something uses it
    const ON = 0.001;
    if (threat > ON || c.fog > ON || c.eerie > ON) {
      const { u } = noise; gl.useProgram(noise.p);
      gl.uniform2f(u.uRes, noiseW, noiseH); gl.uniform1f(u.uAspect, W / H); gl.uniform1f(u.uT, t);
      gl.uniform1f(u.uThreat, threat); gl.uniform1f(u.uFog, c.fog); gl.uniform1f(u.uEerie, c.eerie);
      gl.bindFramebuffer(gl.FRAMEBUFFER, noiseFbo); gl.viewport(0, 0, noiseW, noiseH);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    const { u } = frame_; gl.useProgram(frame_.p);
    gl.uniform2f(u.uRes, W, H); gl.uniform1f(u.uPad, pad);
    gl.uniform1f(u.uT, t);
    gl.uniform1f(u.uGlow, c.glow * flick);
    gl.uniform3fv(u.uTint, c.tint);
    gl.uniform1f(u.uWin, c.win); gl.uniform3fv(u.uWinCol, c.winCol);
    gl.uniform4f(u.uWinRect, W / H * 0.76, 0.3, 0.13, 0.24);
    for (const k of ['rain', 'fog', 'snow', 'eerie']) gl.uniform1f(u['u' + k[0].toUpperCase() + k.slice(1)], c[k]);
    gl.uniform1f(u.uThreat, threat);
    gl.uniform1f(u.uFlash, Math.max(flashV, held) * 0.2);
    gl.uniform3fv(u.uFogCol, c.fogCol);
    const fl = candles.slice(0, 8);
    gl.uniform1f(u.uCandle, fl.length ? c.candle ?? 0 : 0); gl.uniform1i(u.uCandleN, fl.length);
    if (fl.length) {
      gl.uniform4fv(u['uCandles[0]'], fl.flatMap(f => [f.x / innerHeight, f.y / innerHeight, f.r / innerHeight, f.k]));
      const reach = f => 3 * f.r / innerHeight;                  // past three radii the light is under a hundredth
      gl.uniform4f(u.uCandleBox, Math.min(...fl.map(f => f.x / innerHeight - reach(f))), Math.min(...fl.map(f => f.y / innerHeight - reach(f))),
        Math.max(...fl.map(f => f.x / innerHeight + reach(f))), Math.max(...fl.map(f => f.y / innerHeight + reach(f))));
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, sharpFbo); gl.viewport(0, 0, W, H);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    const sigma = BLUR_CSS * W / innerWidth;
    for (const [b, dir, fbo] of [[blurX, [1, 0], halfFbo], [blurY, [0, 1], null]]) {
      gl.useProgram(b.p);
      gl.uniform1f(b.u.uSigma, sigma); gl.uniform2i(b.u.uDir, ...dir);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
  }

  function wake() {
    if (!ready || !target) return;
    if (!raf) { last = performance.now() - 1000 / FPS; raf = requestAnimationFrame(frame); }
  }

  addEventListener('resize', () => { if (ready && cur) { draw(); wake(); } });
  document.addEventListener('visibilitychange', wake);
  reduce.addEventListener?.('change', wake);

  return {
    ready: textures,
    setScene(next, isPlaying) {
      playing = !!isPlaying;
      target = structuredClone(next);
      if (!cur) cur = structuredClone(next);       // the first scene appears at once, without a fade
      wake();
    },
    flash(strength = 1) { flashes.push({ at: performance.now(), s: strength }); wake(); },
    hold(v) { held = v; wake(); },          // lab only: keep a flash on screen
    setCandles(list) { candles = list; wake(); },   // the panel's flames: x, y, r (how far their light reaches), k; CSS px
    light: () => lightNow,                  // the torch's flicker (-1..1) and strength, lightning, and the time
  };
}
