// The wall behind the panel, relit live. The wall's shape and colour are pre-rendered maps
// (tools/ui-lab/slate2.py, wall()); this shades them with the same light model as tools/ui-lab/material.py
// (ambient + 1.25 x diffuse, cast shadows marched over the height map, a little specular, the renderer's 1.15 gamma)
// and then lays the old torch glow and vignette over them. With the default scene it looks like the static wall
// (ui/img/backdrop.jpg). Every setting only nudges that: the settings are in scenes.js. Plan: docs/BACKGROUND-PLAN.md.

const VERT = `#version 300 es
in vec2 a; void main() { gl_Position = vec4(a, 0., 1.); }`;

const FRAG = `#version 300 es
precision highp float;
uniform sampler2D uAlb, uNrm, uMsk;
uniform vec2 uRes, uTexel;
uniform float uT, uHmax, uWallAspect;
uniform vec3 uKeyDir;                  // the light on the stone, always from the left
uniform float uAmb, uGlow;             // ambient share; the torch glow's strength (flickers)
uniform vec3 uTint;                    // time of day and weather: a slight shift in colour and strength
uniform float uWin;                    // 1 indoors: a faint patch of daylight from a window
uniform vec3 uWinCol;
uniform vec4 uWinRect;                 // the patch: centre x, y (screen, x in aspect units), half w, h
uniform float uWet, uRain, uFog, uFrost, uSnow, uThreat, uEerie, uFlash;
uniform vec3 uFogCol;
uniform float uPad;                    // 20 CSS px in canvas pixels
out vec4 o;

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float a = .5, s = 0.; for (int i = 0; i < 4; i++) { s += a * vnoise(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
const float ON = .001;
float sdBox(vec2 p, vec2 b) { vec2 d = abs(p) - b; return length(max(d, 0.)) + min(max(d.x, d.y), 0.); }

// Cast shadow from the height map, marched toward the light (Plate.render: 12 steps of a texel, softness 3).
float shadow(vec2 uv, float h0, vec3 L) {
  vec2 d = normalize(L.xy); float rise = L.z / length(L.xy), occ = 0.;
  for (int i = 1; i <= 12; i++) {
    float s = float(i);
    occ = max(occ, texture(uNrm, uv + d * s * uTexel).b * uHmax - h0 - s * rise);
  }
  return 1. - .75 * clamp(occ / 3., 0., 1.);
}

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
  // the wall covers a box 20 CSS px past each edge, as the static picture does, so the two line up exactly
  vec2 R = uRes + 2. * uPad, sv = (s * uRes + uPad) / R;
  float ap = R.x / R.y;
  vec2 w = ap > uWallAspect ? vec2(sv.x, .5 + (sv.y - .5) * uWallAspect / ap) : vec2(.5 + (sv.x - .5) * ap / uWallAspect, sv.y);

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
  // Each effect below is skipped while it's off (ON: below a thousandth it can't be seen anyway). The branches depend
  // only on uniforms, so the whole screen takes the same path and skipping is free; on a weak GPU it's most of the cost.
  // water running down the joints, faint
  if (uRain * outside > ON) {
    float run = smoothstep(.85, 1., fract(w.y * 22. - uT * (.5 + .4 * hash(vec2(floor(w.x * 500.), 1.))) + hash(vec2(floor(w.x * 500.), 2.)) * 9.));
    col += vec3(.05) * run * smoothstep(.3, .8, mk.r) * min(uRain, 1.) * outside;
  }

  // the torch glow from the upper left, warm, as on the static wall
  float torch = exp(-(pow((w.x - .1) / .6, 2.) + pow((w.y - .3) / .7, 2.)));
  col *= (.04 + uGlow * torch) * vec3(1.1, .78, .52) * .8;
  col *= uTint;

  // indoors: a faint patch of daylight from a window, with rain or snow on the glass
  vec2 q; float win = 0.;
  if (uWin > ON) {
    win = windowLight(P, q) * uWin;
    if (uRain > ON) win *= 1. - min(uRain, 1.) * glassRain(q) * .6;
    if (uSnow > ON) win *= 1. - uSnow * min(flakes(P * .6, uT * .6), 1.) * .4;
    col += alb * uWinCol * win * (.3 + 1.25 * dk) * sh * ao * 1.2;
  }

  // threat: a faint red glow from below, uneven like embers
  if (uThreat > ON) {
    float ember = smoothstep(.35, 1., s.y) * (.5 + .9 * fbm(P * 2.2 + vec2(0., uT * .05)));
    col += alb * vec3(.85, .08, .03) * uThreat * ember * (.5 + max(n.y, 0.)) * ao;
  }

  // lightning: a short cold brightening, through the window indoors
  vec3 fl = normalize(vec3(-.35, -.8, .6));
  col += alb * vec3(.85, .88, 1.) * uFlash * mix(1., win * 2. + .15, uWin) * (.4 + 1.25 * max(dot(n, fl), 0.)) * sh;

  // fog: a thin haze drifting in banks
  if (uFog > ON) {
    float bank = smoothstep(.3, .78, fbm(P * vec2(1.1, 2.2) + vec2(uT * .03, uT * .004)) + .25 * (s.y - .5));
    col = mix(col, uFogCol, clamp(uFog * (.3 + .9 * bank), 0., .48));
  }

  // snow falling in front of the wall, outside: a few faint flakes
  if (uSnow * outside > ON) col += vec3(.05, .05, .055) * min(flakes(P, uT), 1.) * uSnow * outside;

  // eeriness: the colour drains a little; very faint pale wisps
  float lum = dot(col, vec3(.3, .59, .11));
  col = mix(col, lum * vec3(.94, 1., .98), uEerie * .5);
  if (uEerie > ON) {
    float wisp = smoothstep(.55, .88, fbm(P * 2.4 + vec2(0., -uT * .03) + fbm(P * 1.1 + uT * .01)));
    col += vec3(.02, .027, .025) * wisp * uEerie;
  }

  // the renderer's gamma, then the page's vignette as CSS drew it over the picture (ellipse at 50% 48%,
  // farthest corner, clear to 10 %, 82 % black at 70 %, on the same padded box)
  col = pow(max(col, 0.), vec3(1. / 1.15));
  vec2 e = (sv - vec2(.5, .48)) / vec2(.5, .48);
  col *= 1. - .82 * clamp((length(e) / 1.4743 - .1) / .6, 0., 1.);
  o = vec4(col + (hash(gl_FragCoord.xy + uT) - .5) / 255., 1.);
}`;

const UNIFORMS = ['uAlb', 'uNrm', 'uMsk', 'uRes', 'uTexel', 'uT', 'uHmax', 'uWallAspect', 'uKeyDir', 'uAmb', 'uGlow',
  'uTint', 'uWin', 'uWinCol', 'uWinRect', 'uWet', 'uRain', 'uFog', 'uFrost', 'uSnow', 'uThreat', 'uEerie', 'uFlash',
  'uFogCol', 'uPad'];
const WALL = { w: 1600, h: 1000, hmax: 30 };   // must match WALL and WALL_HMAX in slate2.py
const SCALE = 0.5;                             // drawn at half the screen's CSS size: the blur comes free
const MAX_W = 1280;                            // and never wider than this, so big screens cost the same
const FPS = 30;

function load(src) {
  return new Promise((ok, fail) => { const i = new Image(); i.onload = () => ok(i); i.onerror = fail; i.src = src; });
}

/**
 * Starts the backdrop on a canvas. Returns null without WebGL 2 (the page then keeps its static backdrop.jpg).
 * setScene(target, playing): the light to fade to (from scenes.js); time only runs while playing.
 * flash(strength): lightning.
 */
export function createBackdrop(canvas, { img = 'ui/img/' } = {}) {
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'low-power' });
  if (!gl) return null;
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);
  const U = Object.fromEntries(UNIFORMS.map(n => [n, gl.getUniformLocation(prog, n)]));
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let held = 0, cur = null, target = null, playing = false, t = 0, last = 0, flashV = 0, flashes = [], raf = 0, ready = false;
  let lightNow = { flick: 0, amount: 0, flash: 0, t: 0 };     // the torch as drawn last, for the panel's candlelight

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
    gl.uniform1i(U.uAlb, 0); gl.uniform1i(U.uNrm, 1); gl.uniform1i(U.uMsk, 2);
    gl.uniform2f(U.uTexel, 1 / WALL.w, 1 / WALL.h); gl.uniform1f(U.uHmax, WALL.hmax); gl.uniform1f(U.uWallAspect, WALL.w / WALL.h);
    ready = true; canvas.classList.add('ready'); wake();
  });

  function resize() {
    const k = Math.min(SCALE, MAX_W / innerWidth);
    const w = Math.max(2, Math.round(innerWidth * k)), h = Math.max(2, Math.round(innerHeight * k));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
  }

  // ease every number toward the target; about 3-5 s to settle
  function ease(c, tg, k) {
    for (const key in tg) {
      if (Array.isArray(tg[key])) c[key] = c[key].map((v, i) => v + (tg[key][i] - v) * k);
      else c[key] += (tg[key] - c[key]) * k;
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
    const c = cur;
    // the torch's flicker and the threat's slow pulse are worked out here, once per frame
    const flick = 1 + c.flicker * (0.6 * Math.sin(t * 7.3) * Math.sin(t * 2.9 + 1) + 0.4 * Math.sin(t * 17.1 + Math.sin(t * 3)));
    const pulse = 0.8 + 0.2 * Math.sin(t * Math.PI * 2 / 6);
    lightNow = { flick: c.flicker ? (flick - 1) / c.flicker : 0, amount: c.flicker, flash: Math.max(flashV, held), t };
    gl.uniform2f(U.uRes, canvas.width, canvas.height);
    gl.uniform1f(U.uT, t);
    gl.uniform3fv(U.uKeyDir, c.keyDir); gl.uniform1f(U.uAmb, c.amb); gl.uniform1f(U.uGlow, c.glow * flick);
    gl.uniform3fv(U.uTint, c.tint);
    gl.uniform1f(U.uWin, c.win); gl.uniform3fv(U.uWinCol, c.winCol);
    gl.uniform4f(U.uWinRect, canvas.width / canvas.height * 0.76, 0.3, 0.13, 0.24);
    for (const k of ['wet', 'rain', 'fog', 'frost', 'snow', 'eerie']) gl.uniform1f(U['u' + k[0].toUpperCase() + k.slice(1)], c[k]);
    gl.uniform1f(U.uThreat, c.threat * pulse);
    gl.uniform1f(U.uFlash, Math.max(flashV, held) * 0.2);
    gl.uniform3fv(U.uFogCol, c.fogCol);
    gl.uniform1f(U.uPad, 20 * canvas.width / innerWidth);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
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
    light: () => lightNow,                  // the torch's flicker (-1..1) and strength, lightning, and the time
  };
}
