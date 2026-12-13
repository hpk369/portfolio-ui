// The studio: one scene system for every generated image. tools/film/studio.py writes a
// header in front of this file that picks the hero (HERO_*), the place (ENV_*), the figure
// (FIGURE) and sets every constant used below: camera, sun and sky, colours, sizes. Nothing
// here is a reference image; it is all built from shapes, light and noise.
//
// Output: colour in rgb, depth in alpha (1.0 near, 0.5 at the horizon), so the lens and
// film finish in Python can add depth of field and light shafts.
//
// Loop rule (see common.glsl): everything that moves returns to where it started at uT = 1.

const vec3 SUN = normalize(SUN_DIR);

mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float sdBox(vec3 p, vec3 b) { vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float sdRoundBox(vec3 p, vec3 b, float r) { return sdBox(p, b - r) - r; }
float sdCap(vec3 p, vec3 a, vec3 b, float r) {
    vec3 pa = p - a, ba = b - a;
    return length(pa - ba * sat(dot(pa, ba) / dot(ba, ba))) - r;
}
float sdCylY(vec3 p, float r, float h) { vec2 d = vec2(length(p.xz) - r, abs(p.y) - h); return min(max(d.x, d.y), 0.0) + length(max(d, 0.0)); }

// ------------------------------------------------------------------ the person (for scale)
float sdPerson(vec3 p) {
    p.xz = rot(FIG_YAW) * p.xz;
    float d = length((p - vec3(0.0, 1.63, 0.0)) * vec3(1.0, 0.92, 1.0)) - 0.105;
    float b = sdCap(p, vec3(0.0, 1.02, 0.0), vec3(0.0, 1.38, 0.0), 0.16);
    b = smin(b, sdCap(p, vec3(-0.16, 1.43, 0.0), vec3(0.16, 1.43, 0.0), 0.075), 0.06);
    b = smin(b, sdCap(p, vec3(-0.21, 1.4, 0.0), vec3(-0.25, 0.9, 0.03), 0.052), 0.04);
    b = smin(b, sdCap(p, vec3(0.21, 1.4, 0.0), vec3(0.25, 0.9, 0.03), 0.052), 0.04);
    b = smin(b, sdCap(p, vec3(-0.085, 1.0, 0.0), vec3(-0.1, 0.07, 0.0), 0.075), 0.04);
    b = smin(b, sdCap(p, vec3(0.085, 1.0, 0.0), vec3(0.1, 0.07, 0.0), 0.075), 0.04);
    return smin(d, b, 0.04);
}

// ------------------------------------------------------------------ the hero
// Materials: 1 main surface, 2 mirror, 3 glass, 4 light-emitting, 5 the person, 6 metal
vec2 heroMap(vec3 p, bool withGlass) {
    vec3 q = p - HERO_POS;
    float d = 1e5, m = 1.0;
#if defined(HERO_MONOLITHS)
    for (int i = 0; i < DATA_N; i++) {
        float x = (float(i) - 0.5 * float(DATA_N - 1)) * 1.4 * S;
        float h = DATA[i] * S;
        float z = 0.4 * S * sin(float(i) * 2.3 + SEEDF);
        float di = sdRoundBox(q - vec3(x, 0.5 * h, z), vec3(0.34 * S, 0.5 * h, 0.34 * S), 0.025 * S);
        if (di < d) { d = di; m = (i == DATA_HI) ? 6.0 : 1.0; }
    }
#elif defined(HERO_PORTAL)
    float wall = sdBox(q - vec3(0.0, 3.6 * S, 0.0), vec3(5.6 * S, 3.6 * S, 0.5 * S));
  #if defined(VARIANT_DOOR)
    float hole = sdBox(q - vec3(0.0, 1.75 * S, 0.0), vec3(0.72 * S, 1.75 * S, 1.0 * S));
  #else
    float hole = length(q.xy - vec2(0.0, 2.75 * S)) - 1.75 * S;
  #endif
    d = max(wall, -hole);
  #if defined(VARIANT_DOOR)
    float back = sdBox(q - vec3(0.0, 1.75 * S, 0.42 * S), vec3(0.72 * S, 1.75 * S, 0.02 * S));   // the lit room beyond
    if (back < d) { d = back; m = 4.0; }
  #endif
#elif defined(HERO_SPHERE)
    d = length(q - vec3(0.0, 1.8 * S, 0.0)) - 1.8 * S;
    m = 2.0;
#elif defined(HERO_DOME)
    float plinth = sdCylY(q - vec3(0.0, 0.08 * S, 0.0), 2.6 * S, 0.08 * S) - 0.02 * S;
    float boxd = sdRoundBox(q - vec3(0.0, 0.62 * S, 0.0), vec3(0.8 * S, 0.45 * S, 0.8 * S), 0.16 * S);
    d = plinth; m = 1.0;
    if (boxd < d) { d = boxd; m = 6.0; }
    if (withGlass) {
        float dome = max(abs(length(q - vec3(0.0, 0.16 * S, 0.0)) - 2.3 * S) - 0.015 * S, 0.16 * S - q.y);
        if (dome < d) { d = dome; m = 3.0; }
    }
#elif defined(HERO_RING)
    vec3 r = q - vec3(0.0, 2.55 * S, 0.0);
    r.xy = rot(TAU * uT / 12.0) * r.xy;                                 // one segment a loop
    float a = atan(r.y, r.x);
    float seg = abs(fract(a / (TAU / 12.0)) - 0.5);
    d = length(vec2(length(r.xy) - 3.0 * S, r.z)) - 0.3 * S + 0.03 * S * smoothstep(0.44, 0.5, seg);
    m = 6.0;
#elif defined(HERO_STACK)
    for (int i = 0; i < 6; i++) {
        float y = 1.1 * S + float(i) * 0.6 * S + 0.06 * S * sin(TAU * uT + float(i) * 1.1);
        vec3 s = q - vec3(0.0, y, 0.0);
        s.xz = rot((float(i) - 2.5) * 0.08 + 0.3) * s.xz;
  #if defined(VARIANT_PAGES)
        float di = sdRoundBox(s, vec3(1.5 * S, 0.035 * S, 1.05 * S), 0.02 * S);
  #else
        float di = sdRoundBox(s, vec3(1.6 * S, 0.14 * S, 1.6 * S), 0.04 * S);
  #endif
        if (di < d) { d = di; m = (i == DATA_HI) ? 4.0 : 1.0; }
    }
#elif defined(HERO_STAIRS)
    for (int k = 0; k < 11; k++) {
        float di = sdBox(q - vec3(0.0, (float(k) + 0.5) * 0.3 * S, float(k) * 0.55 * S), vec3(3.0 * S, 0.15 * S, 0.3 * S));
        d = min(d, di);
    }
    vec3 w = q - vec3(0.0, 3.3 * S + 2.4 * S, 6.2 * S);
    float wall = sdBox(w + vec3(0.0, 2.85 * S, 0.0), vec3(5.0 * S, 5.25 * S, 0.35 * S));
    float hole = sdBox(w - vec3(0.0, -0.6 * S, 0.0), vec3(0.75 * S, 1.8 * S, 1.0 * S));
    d = min(d, max(wall, -hole));
    float lit = sdBox(w - vec3(0.0, -0.6 * S, 0.32 * S), vec3(0.75 * S, 1.8 * S, 0.02 * S));
    if (lit < d) { d = lit; m = 4.0; }
#elif defined(HERO_SCREEN)
    float panel = sdRoundBox(q - vec3(0.0, 3.4 * S, 0.0), vec3(3.4 * S, 1.95 * S, 0.06 * S), 0.03 * S);
    d = panel; m = q.z < -0.03 * S ? 4.0 : 1.0;
#elif defined(HERO_PILLARS)
    for (int i = 0; i < 7; i++) {
        for (int j = 0; j < 2; j++) {
            vec3 c = q - vec3((float(j) * 2.0 - 1.0) * 2.4 * S, 3.0 * S, float(i) * 3.2 * S);
            float di = sdCylY(c, 0.36 * S, 3.0 * S) - 0.02 * S;
            di = min(di, sdBox(c - vec3(0.0, 3.05 * S, 0.0), vec3(0.5 * S, 0.12 * S, 0.5 * S)));
            d = min(d, di);
        }
    }
    d = min(d, sdBox(q - vec3(0.0, 6.25 * S, 9.6 * S), vec3(2.9 * S, 0.2 * S, 10.0 * S)));
#elif defined(HERO_BEACON)
    float tower = sdCap(q, vec3(0.0, 0.0, 0.0), vec3(0.0, 8.0 * S, 0.0), 0.42 * S) + 0.05 * S * sat(q.y / (8.0 * S));
    d = tower;
    float lamp = length(q - vec3(0.0, 8.6 * S, 0.0)) - 0.5 * S;
    if (lamp < d) { d = lamp; m = 4.0; }
#elif defined(HERO_CUBE)
    vec3 c = q - vec3(0.0, 2.3 * S, 0.0);
    c.xz = rot(0.62) * c.xz;
    d = sdRoundBox(c, vec3(2.0 * S), 0.05 * S);
#elif defined(HERO_ARCH)
    // One span of a concrete bridge standing alone in the water: a deck on a shallow
    // elliptical arch, with heavy abutments and a shadow gap under the deck slab.
    float batter = 0.04 * (3.1 * S - q.y);                                // abutments lean in a little as they rise
    float body = sdBox(q - vec3(0.0, 1.55 * S, 0.0), vec3(6.3 * S + batter, 1.55 * S, 0.8 * S));
    vec2 er = vec2(5.0, 2.65) * S;                                        // the arch's half-span and rise
    float k0 = length(q.xy / er), k1 = length(q.xy / (er * er));
    float open = k0 * (k0 - 1.0) / max(k1, 1e-5);                         // ellipse distance (close enough)
    d = max(body, -open);
    float deck = sdBox(q - vec3(0.0, 3.3 * S, 0.0), vec3(6.6 * S, 0.17 * S, 0.95 * S));   // the slab overhangs a little
    float gap = sdBox(q - vec3(0.0, 3.1 * S, 0.0), vec3(6.9 * S, 0.03 * S, 1.1 * S));
    d = min(max(d, -gap), deck);
    float rail = sdBox(vec3(q.x, q.y - 3.55 * S, abs(q.z) - 0.9 * S), vec3(6.6 * S, 0.08 * S, 0.03 * S));
    d = min(d, rail);
#endif
#if FIGURE
    float f = sdPerson(p - FIG_POS);
    if (f < d) { d = f; m = 5.0; }
#endif
    return vec2(d, m);
}

vec2 boundHit(vec3 ro, vec3 rd) {
    vec3 oc = ro - BOUND_C;
    float b = dot(oc, rd), h = b * b - dot(oc, oc) + BOUND_R * BOUND_R;
    if (h < 0.0) return vec2(-1.0);
    h = sqrt(h);
    return vec2(max(-b - h, 0.0), -b + h);
}

vec2 traceHero(vec3 ro, vec3 rd, bool withGlass) {
    vec2 bh = boundHit(ro, rd);
    if (bh.y <= 0.0) return vec2(-1.0, 0.0);
    float t = bh.x;
    for (int i = 0; i < 140; i++) {
        vec2 h = heroMap(ro + rd * t, withGlass);
        if (h.x < 0.0015 * t) return vec2(t, h.y);
        t += h.x * 0.9;
        if (t > bh.y) break;
    }
    return vec2(-1.0, 0.0);
}

vec3 heroNormal(vec3 p, bool withGlass) {
    vec2 e = vec2(0.002 * S, 0.0);
    return normalize(vec3(heroMap(p + e.xyy, withGlass).x - heroMap(p - e.xyy, withGlass).x,
                          heroMap(p + e.yxy, withGlass).x - heroMap(p - e.yxy, withGlass).x,
                          heroMap(p + e.yyx, withGlass).x - heroMap(p - e.yyx, withGlass).x));
}

float softShadow(vec3 ro, vec3 rd) {
    vec2 bh = boundHit(ro, rd);
    if (bh.y <= 0.0) return 1.0;
    float res = 1.0, t = max(bh.x, 0.02 * S);
    for (int i = 0; i < 48; i++) {
        float h = heroMap(ro + rd * t, false).x;
        res = min(res, 10.0 * h / t);
        if (res < 0.002 || t > bh.y) break;
        t += clamp(h, 0.02 * S, 0.6 * S);
    }
    return sat(res);
}

float heroAO(vec3 p, vec3 n) {
    float occ = 0.0, w = 1.0;
    for (int i = 1; i <= 5; i++) {
        float h = 0.12 * S * float(i);
        occ += w * (h - heroMap(p + n * h, false).x);
        w *= 0.6;
    }
    return sat(1.0 - 1.6 * occ / S);
}

// ------------------------------------------------------------------ light-emitting content
vec3 emission(vec3 p) {
    vec3 q = p - HERO_POS;
#if defined(HERO_SCREEN)
    // A slow pan across a landscape at sunset; the hills repeat once a loop (seamless).
    vec2 f = vec2(q.x / (1.95 * S), (q.y - 3.4 * S) / (1.95 * S));
    float w = 0.5 + 0.5 * sin(TAU * uT);
    vec3 top = mix(vec3(0.1, 0.18, 0.4), vec3(0.32, 0.14, 0.24), w);
    vec3 low = mix(vec3(1.0, 0.66, 0.42), vec3(1.25, 0.52, 0.2), w);
    vec3 c = mix(low, top, smoothstep(-0.3, 0.9, f.y));
    vec2 sp = vec2(-0.6 * f.x, f.y) - vec2(0.35 + 0.2 * cos(TAU * uT), -0.05);
    c += vec3(1.6, 1.1, 0.6) * (smoothstep(0.16, 0.14, length(sp)) + 0.25 * exp(-length(sp) * 3.0));
    float pan = -f.x + 4.0 * uT;
    c = mix(c, mix(low, top, 0.55) * 0.45, step(f.y, -0.2 + 0.25 * pfbm1(pan * 1.5, 6.0)));
    c = mix(c, vec3(0.04, 0.03, 0.04), step(f.y, -0.55 + 0.3 * pfbm1(pan * 3.0 + 1.0, 12.0)));
    return c * 2.2;
#elif defined(HERO_BEACON)
    return GLOW_COL * 6.0;
#else
    return GLOW_COL * (2.2 + 0.4 * fbm(q.xy * 2.0 / S));
#endif
}

// Where light-emitting heroes throw their light, for nearby surfaces.
vec3 glowAt(vec3 p) {
#if defined(HERO_SCREEN)
    vec3 e = HERO_POS + vec3(0.0, 3.4 * S, 0.0);
    float d = length(p - e) / S;
    return vec3(0.9, 0.6, 0.45) * 1.6 / (1.0 + d * d * 0.12) * sat(0.3 + 0.7 * sat(-(p.z - e.z) / (S * 3.0)));
#elif defined(HERO_BEACON)
    float d = length(p - HERO_POS - vec3(0.0, 8.6 * S, 0.0)) / S;
    return GLOW_COL * 2.0 / (1.0 + d * d * 0.05);
#elif defined(HERO_STAIRS) || defined(VARIANT_DOOR)
  #if defined(HERO_STAIRS)
    vec3 e = HERO_POS + vec3(0.0, 4.5 * S, 6.0 * S);
  #else
    vec3 e = HERO_POS + vec3(0.0, 1.6 * S, 0.0);
  #endif
    float d = length(p - e) / S;
    return GLOW_COL * 1.4 / (1.0 + d * d * 0.25);
#elif defined(HERO_STACK)
    vec3 e = HERO_POS + vec3(0.0, 1.1 * S + float(DATA_HI) * 0.6 * S, 0.0);
    float d = length(p - e) / S;
    return GLOW_COL * 0.6 / (1.0 + d * d * 0.6);
#else
    return vec3(0.0);
#endif
}

// ------------------------------------------------------------------ sky, horizon, ground
vec3 skyColor(vec3 rd) {
    float h = max(rd.y, 0.0), s = max(dot(rd, SUN), 0.0);
    vec3 col = mix(SKY_HOR, SKY_TOP, 1.0 - exp(-h * 9.0));
    col += SUN_COL * (pow(s, 6.0) * 0.06 + pow(s, 40.0) * 0.25) * exp(-h * 2.5);
#if STARS > 0
    vec2 g = rd.xz / (rd.y + 0.2) * 220.0;
    col += step(0.9965, hash12(floor(g))) * smoothstep(0.4, 0.0, length(fract(g) - 0.5)) * 0.8 * sat(rd.y * 6.0);
#endif
    if (rd.y > 0.0 && CLOUDS > 0.0) {
        vec2 cp = rd.xz / (rd.y + 0.09) * 0.35;
        float c = driftFbm(cp * vec2(0.7, 2.2) + 4.0, vec2(0.3, 0.0));
        float cov = smoothstep(1.0 - CLOUDS, 1.15 - CLOUDS * 0.5, c);
        float lit = 0.55 + 0.6 * pow(s, 3.0) + 0.3 * (c - 0.5);
        vec3 cc = mix(SKY_HOR * 0.6 + SKY_TOP, SUN_COL * 0.45 + SKY_HOR * 0.5, lit);
        col = mix(col, cc, cov * smoothstep(0.0, 0.12, rd.y) * 0.85);
    }
    col += SUN_COL * smoothstep(0.99965, 0.9999, s) * 4.0;        // the sun's disc
    return col;
}

float ridgeLine(float x) {
#if defined(ENV_MEADOW) || defined(ENV_SALTFLAT)
    float v = 0.0, a = 0.55;
    vec2 p = vec2(x * 2.4 + 7.0, 3.3);
    for (int i = 0; i < 5; i++) { v += a * (1.0 - abs(2.0 * vnoise(p) - 1.0)); p *= 2.1; a *= 0.5; }
  #if defined(ENV_SALTFLAT)
    return 0.004 + 0.05 * pow(v, 2.0);
  #else
    return 0.01 + 0.14 * pow(v, 2.0);
  #endif
#elif defined(ENV_DESERT) || defined(ENV_NIGHT)
    return 0.006 + 0.05 * fbm(vec2(x * 1.3, 2.0)) + 0.02 * fbm(vec2(x * 4.0, 5.0));
#else
    return -1.0;
#endif
}

vec3 envColor(vec3 rd) {
    float az = atan(rd.x, rd.z);
    float r = ridgeLine(az);
    if (rd.y > 0.0 && rd.y < r) {
        vec3 hz = mix(FOG_COL, SKY_HOR, 0.5);
        float face = fbm(vec2(az * 30.0, rd.y * 80.0));
        vec3 land = GROUND_A * (0.6 + 0.6 * face) * (AMBIENT + SUN_COL * 0.3 * max(SUN.y, 0.0));
        return mix(land, hz, 0.55 + 0.35 * (1.0 - rd.y / max(r, 1e-3)) * 0.4);
    }
    if (rd.y < 0.0) return mix(GROUND_A, GROUND_B, 0.5) * (AMBIENT + SUN_COL * max(SUN.y, 0.0) * 0.6);
    return skyColor(rd);
}

vec3 groundNormal(vec2 p) {
#if defined(ENV_SEA)
    float e = 0.05;
    vec2 w = p * vec2(0.08, 0.3);
    float h0 = driftFbm3(w, vec2(0.0, -0.45));
    float hx = driftFbm3(w + vec2(e, 0.0), vec2(0.0, -0.45));
    float hz = driftFbm3(w + vec2(0.0, e), vec2(0.0, -0.45));
    return normalize(vec3(-(hx - h0) / e * 0.035, 1.0, -(hz - h0) / e * 0.06));
#elif defined(ENV_DESERT) || defined(ENV_NIGHT)
    float w = fbm(p * 0.12);
    float r = sin(p.x * 3.4 + p.y * 1.2 + 7.0 * w) * (0.35 + 0.65 * fbm(p * 0.4 + 3.0));
    return normalize(vec3(r * 0.035, 1.0, r * 0.012));
#elif defined(ENV_SALTFLAT)
    return normalize(vec3((fbm(p * 1.5) - 0.5) * 0.04, 1.0, (fbm(p * 1.5 + 9.0) - 0.5) * 0.04));
#else
    return vec3(0.0, 1.0, 0.0);
#endif
}

vec3 groundAlbedo(vec2 p, float t) {
    float n = fbm(p * 0.25), m = fbm(p * 2.5 + 3.0);
    vec3 a = mix(GROUND_A, GROUND_B, n) * mix(0.75 + 0.5 * m, 1.0, sat(t / 80.0));
#if defined(ENV_SALTFLAT)
    vec2 c = p * 0.6;                                      // salt crust cracks
    vec2 g = fract(c + 0.5 * vec2(fbm(c), fbm(c + 4.0))) - 0.5;
    a *= 1.0 - 0.18 * smoothstep(0.42, 0.5, max(abs(g.x), abs(g.y))) * sat(1.0 - t / 60.0);
#endif
    return a;
}

// ------------------------------------------------------------------ shading
vec3 shadeHero(vec3 p, vec3 rd, float m) {
    vec3 n = heroNormal(p, true);
    float sh = softShadow(p + n * 0.01 * S, SUN);
    float ao = heroAO(p, n);
    vec3 amb = mix(mix(GROUND_A, GROUND_B, 0.5) * 0.8, SKY_TOP + SKY_HOR * 0.4, 0.5 + 0.5 * n.y) * AMBIENT;
    float dif = max(dot(n, SUN), 0.0);
    float fres = pow(1.0 - max(dot(-rd, n), 0.0), 5.0);
    vec3 glow = glowAt(p) * (0.4 + 0.6 * max(dot(n, normalize(BOUND_C - p) * -1.0), 0.2));
    if (m > 4.5 && m < 5.5) {                               // the person: dark, with light along the edges
        float rim = pow(1.0 - max(dot(-rd, n), 0.0), 3.0);
        return vec3(0.025, 0.022, 0.02) * (amb + SUN_COL * dif * sh) + (SUN_COL * 0.5 * sh + glowAt(p)) * rim * 0.6;
    }
    if (m > 3.5 && m < 4.5) return emission(p);
    if (m > 1.5 && m < 2.5) {                               // mirror
        vec3 r = reflect(rd, n);
        vec3 c = envColor(r);
        if (r.y < 0.0) {                                    // the ground it reflects, with shade near the base
            float tg = -p.y / r.y;
            vec3 gp = p + r * tg;
            c = groundAlbedo(gp.xz, tg) * (AMBIENT + SUN_COL * max(SUN.y, 0.0) * softShadow(gp, SUN));
        }
        return c * MIRROR_TINT * (0.8 + 0.2 * fres) + SUN_COL * pow(max(dot(r, SUN), 0.0), 600.0) * 6.0;
    }
    if (m > 5.5) {                                          // metal
        vec3 r = reflect(rd, n);
        vec3 env = envColor(r) * 0.6;
        float spec = pow(max(dot(r, SUN), 0.0), 60.0) * sh;
        return HERO_METAL * (SUN_COL * dif * sh * 0.6 + amb * ao) + env * HERO_METAL * 1.2 + SUN_COL * spec * HERO_METAL * 4.0 + glow * HERO_METAL;
    }
    // Main surface: stone, plaster or concrete, with fine texture and soft light wrapping round edges.
    float tex = fbm(p.xy * 0.9 / S + p.z * 0.7 / S) * 0.55 + fbm(p.xy * 7.0 / S + p.z * 3.0 / S) * 0.3 + fbm(p.xz * 18.0 / S) * 0.15;
    float stain = smoothstep(0.45, 0.8, fbm(vec2(p.x * 0.6 / S, p.y * 2.5 / S) + 11.0));
    vec3 alb = HERO_COL * (0.7 + 0.5 * tex) * (1.0 - 0.25 * stain) * (0.75 + 0.25 * sat(p.y / (2.5 * S)));
#if defined(HERO_ARCH)
    // Board-formed concrete: faint horizontal plank marks, each plank a slightly different tone,
    // and a darker tide line where the water has stained the base.
    float plank = p.y / (0.16 * S);
    alb *= 0.93 + 0.1 * hash12(vec2(floor(plank), 3.0)) - 0.07 * smoothstep(0.42, 0.5, abs(fract(plank) - 0.5));
    alb *= 1.0 - 0.3 * smoothstep(0.9 * S, 0.15 * S, p.y + 0.25 * S * fbm(p.xz * 0.8 / S));
#endif
    if (CLOUDS > 0.0) sh *= 0.55 + 0.45 * smoothstep(0.35, 0.65, driftFbm(p.xz * 0.025 + SUN.xz / max(SUN.y, 0.05) * p.y * 0.025, vec2(0.6, 0.0)));
    float wrap = sat((dot(n, SUN) + 0.25) / 1.25);
    vec3 col = alb * (SUN_COL * mix(dif, wrap, 0.3) * sh + amb * ao) + alb * glow;
    col += SUN_COL * fres * 0.08 * sh + alb * mix(GROUND_A, GROUND_B, 0.5) * max(-n.y, 0.0) * 0.5;
    return col;
}

vec3 shadeGround(vec3 p, vec3 rd, float t) {
    vec3 n = groundNormal(p.xz);
#if defined(ENV_SEA)
    // Far off, the swell is finer than a pixel and breaks into stripes; let it settle into a calm
    // sheet toward the horizon, the way distant water reads in a photograph.
    float footprint = t * t / (max(CAM_POS.y, 0.5) * ZOOM * uRes.y);     // metres of water one pixel covers
    n = normalize(mix(n, vec3(0.0, 1.0, 0.0), smoothstep(0.5, 3.0, footprint)));
#endif
    float sh = softShadow(p + vec3(0.0, 0.01, 0.0), SUN);
    if (CLOUDS > 0.0) sh *= 0.55 + 0.45 * smoothstep(0.35, 0.65, driftFbm(p.xz * 0.025, vec2(0.6, 0.0)));
    float near = heroMap(p, false).x;
    float ao = sat(0.35 + 0.65 * near / (0.9 * S));
    vec3 alb = groundAlbedo(p.xz, t);
    float dif = max(dot(n, SUN), 0.0);
    vec3 col = alb * (SUN_COL * dif * sh * 1.4 + (SKY_TOP + SKY_HOR) * 0.5 * AMBIENT * ao) + alb * glowAt(p) * ao;
#if defined(ENV_SEA) || defined(ENV_SALTFLAT)
    // Water, or a thin film of it on the salt: reflect the sky and the hero.
    vec3 r = reflect(rd, n);
    vec2 hh = traceHero(p + vec3(0.0, 0.01, 0.0), r, true);
    vec3 refl = envColor(r);
    if (hh.x > 0.0) {
        vec3 hp = p + r * hh.x;
        refl = hh.y > 3.5 && hh.y < 4.5 ? emission(hp) : shadeHero(hp, r, hh.y) * 0.9;
    }
    float fr = 0.04 + 0.96 * pow(1.0 - max(dot(-rd, n), 0.0), 5.0);
  #if defined(ENV_SEA)
    col = mix(alb * AMBIENT * 0.5 + alb * glowAt(p), refl, sat(fr * 1.6 + 0.25));
  #else
    col = mix(col, refl, WET * sat(0.35 + fr));
  #endif
#endif
    return col;
}

// ------------------------------------------------------------------ the frame
vec4 renderScene(vec2 uv) {
    vec3 ro = CAM_POS;
    vec3 rd = camRay(uv, ro, CAM_TARGET, ZOOM);
    vec3 col;
    float t = 1e4;
    vec2 hh = traceHero(ro, rd, true);
    float tg = rd.y < 0.0 ? -ro.y / rd.y : 1e5;
    if (hh.x > 0.0 && hh.x < tg) {
        t = hh.x;
        vec3 p = ro + rd * t;
        if (hh.y > 2.5 && hh.y < 3.5) {
            // Glass: reflection on top of whatever is behind and inside it.
            vec3 n = heroNormal(p, true);
            float fr = 0.06 + 0.94 * pow(1.0 - max(dot(-rd, n), 0.0), 4.0);
            vec3 r = reflect(rd, n);
            vec3 refl = envColor(r) + SUN_COL * pow(max(dot(r, SUN), 0.0), 400.0) * 5.0;
            vec2 h2 = traceHero(p + rd * 0.05 * S, rd, false);
            float t2 = rd.y < 0.0 ? -p.y / rd.y : 1e5;
            vec3 behind;
            if (h2.x > 0.0 && h2.x < t2) behind = shadeHero(p + rd * (0.05 * S + h2.x), rd, h2.y);
            else if (t2 < 1e4) behind = shadeGround(p + rd * t2, rd, t + t2);
            else behind = envColor(rd);
            col = mix(behind * vec3(0.92, 0.95, 0.97), refl, fr);
        } else {
            col = shadeHero(p, rd, hh.y);
        }
    } else if (tg < 1e4) {
        t = tg;
        col = shadeGround(ro + rd * t, rd, t);
    } else {
        col = envColor(rd);
    }
    // Atmosphere: distance haze, warmer toward the sun.
    vec3 fogc = FOG_COL + SUN_COL * pow(max(dot(rd, SUN), 0.0), 8.0) * 0.18;
    if (t < 5000.0) col = mix(fogc, col, exp(-t * FOG_DENSITY));
    else col = mix(fogc, col, 1.0 - exp(-max(rd.y, 0.0) * 30.0 / (FOG_DENSITY * 300.0)) * 0.9 - 0.1);   // the sky: haze only low down
#if defined(HERO_BEACON)
    // The beam: a cone of light from the lamp, turning once a loop.
    vec3 lamp = HERO_POS + vec3(0.0, 8.6 * S, 0.0);
    float ang = TAU * uT;
    vec3 axis = normalize(vec3(cos(ang), -0.06, sin(ang)));
    float acc = 0.0;
    for (int i = 0; i < 24; i++) {
        float s = min(t, 400.0) * (float(i) + hash12(gl_FragCoord.xy)) / 24.0;
        vec3 q = ro + rd * s - lamp;
        float along = dot(q, axis);
        if (along > 0.0) {
            float off = length(q - axis * along);
            acc += exp(-pow(off / (0.25 * S + along * 0.07), 2.0)) * exp(-along / (60.0 * S));
        }
    }
    col += GLOW_COL * acc / 24.0 * min(t, 400.0) * 0.05;
#endif
    // Dust in the air, each speck on its own schedule.
    col += (SUN_COL * 0.06 + glowAt(ro + rd * 12.0) * 0.4) * dustField(uv, 46.0, 0.1, vec2(0.2, 0.9), 2.0) * DUST;
    float depth = 1.0 - 0.5 * sat(log(1.0 + t) / log(1.0 + 1500.0));
    return vec4(col, depth);
}
