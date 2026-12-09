// The wall behind the panel, relit live. The wall's shape and colour are pre-rendered maps
// (tools/ui-lab/slate2.py, wall()); this only shades them, with the same light model as tools/ui-lab/material.py:
// diffuse x 1.25, ambient with occlusion, cast shadows marched over the height map, a little specular, and the
// renderer's 1.15 gamma. What the light does for each setting is in scenes.js. Plan and rules: docs/BACKGROUND-PLAN.md.

const VERT = `#version 300 es
in vec2 a; void main() { gl_Position = vec4(a, 0., 1.); }`;

const FRAG = `#version 300 es
precision highp float;
uniform sampler2D uAlb, uNrm, uMsk;
uniform vec2 uRes, uTexel;
uniform float uT, uHmax, uWallAspect;
uniform vec3 uKeyDir, uKeyCol, uAmb;
uniform float uWin, uWinSoft;          // 0: open sky. 1: the key light only comes in through a window
uniform vec4 uWinRect;                 // the window's light patch: centre x, y (screen, x in aspect units), half w, h
uniform vec3 uTorchPos, uTorchCol;
uniform float uWet, uRain, uFog, uFrost, uSnow, uThreat, uEerie, uFlash, uExposure;
uniform vec3 uFogCol, uThreatCol, uFlashCol;
uniform vec3 uPool;                    // where the light gathers: centre x, y (screen 0..1) and radius
out vec4 o;

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float a = .5, s = 0.; for (int i = 0; i < 4; i++) { s += a * vnoise(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
float sdBox(vec2 p, vec2 b) { vec2 d = abs(p) - b; return length(max(d, 0.)) + min(max(d.x, d.y), 0.); }

// Cast shadow from the height map, marched toward the light (material.py does the same offline).
float shadow(vec2 uv, float h0, vec3 L) {
  vec2 d = normalize(L.xy); float rise = L.z / length(L.xy), occ = 0.;
  for (int i = 1; i <= 24; i++) {
    float s = float(i) * 2.5;
    occ = max(occ, texture(uNrm, uv + d * s * uTexel).b * uHmax - h0 - s * rise);
  }
  return 1. - .75 * clamp(occ / 3., 0., 1.);
}

// The light patch a two-light arched window throws on the wall, with its diamond leading. q: patch space, -1..1.
float lancet(vec2 q, float cx) {
  float hw = .44, top = -1. + hw;
  return min(sdBox(q - vec2(cx, (top + 1.) * .5), vec2(hw, (1. - top) * .5)), length(q - vec2(cx, top)) - hw);
}
float windowLight(vec2 P, out vec2 q) {
  q = P - uWinRect.xy;
  q.x -= q.y * .62;                                   // light from the upper left shears the patch down to the right
  q /= uWinRect.zw;
  float d = min(lancet(q, -.5), lancet(q, .5));
  d = max(d, -(abs(q.y - .18) - .035));               // the transom
  float m = 1. - smoothstep(-uWinSoft, uWinSoft, d * uWinRect.z);
  float d1 = abs(fract(q.x * 2.6 + q.y * 1.6) - .5), d2 = abs(fract(q.x * 2.6 - q.y * 1.6) - .5);
  return m * mix(.62, 1., smoothstep(.02, .07, min(d1, d2)));
}

// Rain on the window glass: drops sliding down, each with a thin trail; their shadows fall in the light patch.
float glassRain(vec2 q) {
  float k = 0.;
  for (int l = 0; l < 2; l++) {
    vec2 g = q * vec2(9. + float(l) * 5., 1.);
    float col = floor(g.x), r = hash(vec2(col, float(l)));
    float y = fract(r * 7. - uT * (.12 + .25 * r)) * 2.6 - 1.3;       // the drop's height in patch space
    float dx = abs(fract(g.x) - .5 - (r - .5) * .4);
    float drop = smoothstep(.24, .08, length(vec2(dx * 1.4, (q.y - y) * 7.)));
    float trail = smoothstep(.1, .0, dx) * smoothstep(y - .9, y, q.y) * step(q.y, y) * .6;
    k = max(k, max(drop, trail) * step(.35, r));
  }
  vec2 c = floor(q * 14.); float h = hash(c);                          // still beads
  k = max(k, smoothstep(.22, .1, length(fract(q * 14.) - .5)) * step(.82, h) * .7);
  return k;
}

// Snowflakes drifting down, in a few depths. Returns coverage; very sparse on purpose.
float flakes(vec2 P, float t) {
  float s = 0.;
  for (int l = 0; l < 3; l++) {
    float z = 1. + float(l) * .7;
    vec2 p = P * 7. * z + vec2(sin(t * .3 + float(l)) * .4, -t * (.35 / z + .2));
    vec2 c = floor(p), f = fract(p) - .5;
    float h = hash(c + float(l) * 31.);
    f += (vec2(hash(c + 3.), hash(c + 7.)) - .5) * .6;
    s += smoothstep(.13 / z, .0, length(f)) * step(.8, h) * (1.1 - float(l) * .3);
  }
  return s;
}

void main() {
  vec2 s = gl_FragCoord.xy / uRes; s.y = 1. - s.y;                 // screen, y down
  float a = uRes.x / uRes.y;
  vec2 P = vec2(s.x * a, s.y);
  vec2 w = a > uWallAspect ? vec2(s.x, .5 + (s.y - .5) * uWallAspect / a) : vec2(.5 + (s.x - .5) * a / uWallAspect, s.y);

  vec3 alb = pow(texture(uAlb, w).rgb, vec3(1.15));
  vec4 nt = texture(uNrm, w);
  vec3 n = vec3(nt.rg * 2. - 1., 0.); n.z = sqrt(max(1. - dot(n.xy, n.xy), 0.));
  float h0 = nt.b * uHmax;
  vec3 mk = texture(uMsk, w).rgb;
  float ao = mk.b, outside = 1. - uWin;

  // weather on the stone itself (outside only): wet and darker, frost and snow on the ledges
  float wet = uWet * outside;
  alb *= mix(1., .58, wet * (.75 + .25 * mk.r));
  float snowy = uFrost * outside * smoothstep(.12, .5, mk.g);
  alb = mix(alb, vec3(.7, .72, .76), snowy * .85);

  vec3 L = normalize(uKeyDir), V = vec3(0, 0, 1);
  float sh = shadow(w, h0, L);
  vec2 q; float win = windowLight(P, q);
  float through = mix(1., win, uWin);
  through *= 1. - uWin * min(uRain, 1.) * glassRain(q) * .8;               // rain on the glass, in the patch
  through *= 1. - uWin * uSnow * min(flakes(P * .6, uT * .6), 1.) * .5;

  // the light gathers around the panel and falls off toward the edges, so the eye stays in the middle
  vec2 pd = (s - uPool.xy) / vec2(uPool.z * 1.25, uPool.z);
  float pool = mix(.22, 1., exp(-dot(pd, pd)));
  float dk = max(dot(n, L), 0.);
  vec3 light = uAmb * ao * pool + uKeyCol * through * mix(pool, 1., uWin * .6) * 1.25 * dk * sh * ao;

  vec3 tv = vec3(uTorchPos.xy - P, uTorchPos.z); float td = length(tv);
  light += uTorchCol / (1. + td * td * 3.) * 1.25 * max(dot(n, tv / td), 0.) * ao;

  // threat: a deep red glow rising from below, uneven like embers
  vec3 tl = normalize(vec3(0., 1., .35));
  float ember = smoothstep(.15, 1.0, s.y) * (.6 + .4 * smoothstep(.1, .5, abs(s.x - .5)))
              * (.35 + 1.1 * fbm(P * 2.2 + vec2(0., uT * .05)));
  light += uThreatCol * uThreat * ember * (.35 + max(dot(n, tl), 0.)) * ao;

  // lightning: a cold flash from high up, through the window when inside
  vec3 fl = normalize(vec3(-.35, -.8, .6));
  light += uFlashCol * uFlash * mix(1., win + .12, uWin) * 1.25 * max(dot(n, fl), 0.) * mix(1., sh, .7);

  vec3 col = alb * light;
  float gloss = mix(12., 70., wet), sp = mix(.08, .7, wet);
  vec3 Hk = normalize(L + V);
  col += uKeyCol * through * pow(max(dot(n, Hk), 0.), gloss) * sp * .35 * sh;
  col += uTorchCol / (1. + td * td * 3.) * pow(max(dot(n, normalize(tv / td + V)), 0.), gloss) * sp * .3;

  // wet stone mirrors the sky on every face that tilts up, and the torch in its glints
  col += wet * (uAmb * 1.6 + uKeyCol * .12) * (.15 + 1.4 * smoothstep(.05, .5, -n.y)) * (.6 + .6 * mk.r) * ao;
  // water running down the stained streaks
  float run = smoothstep(.82, 1., fract(w.y * 22. - uT * (.5 + .4 * hash(vec2(floor(w.x * 500.), 1.))) + hash(vec2(floor(w.x * 500.), 2.)) * 9.));
  col += (uAmb * 3. + uKeyCol * .35) * run * smoothstep(.15, .6, mk.r) * min(uRain, 1.) * outside * 1.4;

  // fog: drifting, thicker low down and in the joints
  float bank = smoothstep(.3, .78, fbm(P * vec2(1.1, 2.2) + vec2(uT * .03, uT * .004)) + .25 * (s.y - .5));
  float fd = uFog * (.2 + .8 * bank) * (1.15 - .3 * ao);
  col = mix(col, uFogCol, clamp(fd, 0., .7));

  // snow falling in front of the wall, outside
  col += (uAmb * 2.4 + uKeyCol * .25) * min(flakes(P, uT), 1.) * uSnow * outside * .6;

  // eeriness: colour drains to a cold violet in the dark and a sickly green in the light; pale wisps drift
  float lum = dot(col, vec3(.3, .59, .11));
  vec3 tint = mix(vec3(.82, .72, 1.12), vec3(.78, 1.05, .9), smoothstep(.0, .12, lum));
  col = mix(col, lum * tint * 1.05, uEerie * .8);
  float wisp = smoothstep(.52, .86, fbm(P * 2.4 + vec2(0., -uT * .03) + fbm(P * 1.1 + uT * .01)));
  col += vec3(.10, .14, .13) * wisp * uEerie * (1. - smoothstep(.05, .3, lum));

  col *= uExposure;
  // the vignette the page used before: clear in the middle, 82 % black at the edges
  vec2 e = (s - vec2(.5, .48)) / vec2(.5, .52);
  col *= 1. - .82 * clamp((length(e) * .7071 - .1) / .6, 0., 1.);
  col = pow(max(col, 0.), vec3(1. / 1.15)) + (hash(gl_FragCoord.xy + uT) - .5) / 255.;
  o = vec4(col, 1.);
}`;

const UNIFORMS = ['uAlb', 'uNrm', 'uMsk', 'uRes', 'uTexel', 'uT', 'uHmax', 'uWallAspect', 'uKeyDir', 'uKeyCol', 'uAmb',
  'uWin', 'uWinSoft', 'uWinRect', 'uTorchPos', 'uTorchCol', 'uWet', 'uRain', 'uFog', 'uFrost', 'uSnow', 'uThreat',
  'uEerie', 'uFlash', 'uExposure', 'uFogCol', 'uThreatCol', 'uFlashCol', 'uPool'];
const WALL = { w: 1600, h: 1000, hmax: 40 };   // must match WALL and WALL_HMAX in slate2.py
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

  const textures = Promise.all(['wall-albedo.jpg', 'wall-normal.png', 'wall-masks.png'].map(f => load(img + f))).then(imgs => {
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
    // lightning: a sharp strike that flickers once and dies away; with reduced motion only a slow brightening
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
    // torch flicker and the threat's slow pulse are worked out here, once per frame
    const flick = 1 + c.torchFlicker * (0.6 * Math.sin(t * 7.3) * Math.sin(t * 2.9 + 1) + 0.4 * Math.sin(t * 17.1 + Math.sin(t * 3)));
    const pulse = 0.78 + 0.22 * Math.sin(t * Math.PI * 2 / 6) * (0.5 + c.threat);
    gl.uniform2f(U.uRes, canvas.width, canvas.height);
    gl.uniform1f(U.uT, t);
    gl.uniform3fv(U.uKeyDir, c.keyDir); gl.uniform3fv(U.uKeyCol, c.keyCol); gl.uniform3fv(U.uAmb, c.amb);
    gl.uniform1f(U.uWin, c.win); gl.uniform1f(U.uWinSoft, c.winSoft);
    const a = canvas.width / canvas.height;
    gl.uniform4f(U.uWinRect, a * 0.735, 0.25, 0.15, 0.25);
    gl.uniform3f(U.uPool, 0.44, 0.42, 0.42);
    gl.uniform3f(U.uTorchPos, -0.04, 0.6, 0.3); gl.uniform3fv(U.uTorchCol, c.torchCol.map(v => v * flick));
    for (const k of ['wet', 'rain', 'fog', 'frost', 'snow', 'eerie', 'exposure']) gl.uniform1f(U['u' + k[0].toUpperCase() + k.slice(1)], c[k]);
    gl.uniform1f(U.uThreat, c.threat * pulse);
    gl.uniform1f(U.uFlash, Math.max(flashV, held));
    gl.uniform3fv(U.uFogCol, c.fogCol); gl.uniform3fv(U.uThreatCol, c.threatCol); gl.uniform3fv(U.uFlashCol, [0.75, 0.82, 1.0]);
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
  };
}
