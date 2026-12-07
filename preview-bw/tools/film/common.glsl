// Shared helpers for the film scenes. Each scene file defines
//     vec3 render(vec2 uv)
// where uv is centred, y runs -0.5..0.5 up the frame, and returns linear light.
// uT runs 0..1 over the loop; anything that moves must come back to where it
// started at uT = 1, so the GIF loops without a jump.

#define PI 3.14159265
#define TAU 6.28318531

uniform vec2 uRes;
uniform float uT;
uniform float uSeed;

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031 + uSeed * 0.013);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), u.x),
               mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), u.x), u.y);
}

float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    mat2 r = mat2(0.8, -0.6, 0.6, 0.8);
    for (int i = 0; i < 6; i++) { v += a * vnoise(p); p = r * p * 2.02; a *= 0.5; }
    return v;
}

// LOOP RULE: whatever moves must be exactly where it started when uT comes back to 0,
// so the loop reads as endless motion and never as a reset. The helpers below keep to it.

// A point that goes round a circle once a loop (for things that sway or shimmer).
vec2 loopv(float r) { return r * vec2(cos(TAU * uT), sin(TAU * uT)); }

// Noise that slides one way for ever. Two copies of the pattern slide together, half a
// loop apart, and each fades out before it jumps back to its start, so there is never
// a visible jump. v is how far the pattern moves in one loop.
float driftFbm(vec2 p, vec2 v) {
    float a = fract(uT), b = fract(uT + 0.5);
    float wa = 1.0 - abs(2.0 * a - 1.0);
    float fa = fbm(p - v * (a - 0.5));
    float fb = fbm(p - v * (b - 0.5) + vec2(31.7, 17.3));
    float m = mix(fb, fa, wa);
    return 0.5 + (m - 0.5) / sqrt(wa * wa + (1.0 - wa) * (1.0 - wa));   // keep the contrast
}

// The same slide for broad, smooth shapes (water swells): fewer octaves, less fine detail.
float fbm3(vec2 p) {
    float v = 0.0, a = 0.5;
    mat2 r = mat2(0.8, -0.6, 0.6, 0.8);
    for (int i = 0; i < 3; i++) { v += a * vnoise(p); p = r * p * 2.02; a *= 0.5; }
    return v / 0.875;
}
float driftFbm3(vec2 p, vec2 v) {
    float a = fract(uT), b = fract(uT + 0.5);
    float wa = 1.0 - abs(2.0 * a - 1.0);
    float m = mix(fbm3(p - v * (b - 0.5) + vec2(31.7, 17.3)), fbm3(p - v * (a - 0.5)), wa);
    return 0.5 + (m - 0.5) / sqrt(wa * wa + (1.0 - wa) * (1.0 - wa));
}

// Specks of dust that drift by `rise` (in cells) over each life and fade in and out on
// their own schedule, `lives` times a loop. No two share a schedule, so they never reset together.
float dustField(vec2 uv, float scale, float density, vec2 rise, float lives) {
    vec2 g = uv * scale, c0 = floor(g);
    float acc = 0.0;
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 c = c0 + vec2(i, j);
            if (hash12(c) > density) continue;
            float ph = hash12(c + 7.1);
            float life = fract(uT * lives + ph);
            vec2 pos = c + vec2(hash12(c + 3.3), hash12(c + 5.9)) + rise * (life - 0.5)
                     + vec2(0.12 * sin(TAU * (uT * lives + ph)), 0.0);
            float size = mix(0.06, 0.14, hash12(c + 9.4));
            acc += sin(PI * life) * smoothstep(size, 0.0, length(g - pos));
        }
    }
    return acc;
}

// 1D noise that repeats every `per` units: sliding it by exactly `per` over a loop is seamless.
float hash11(float n) { return fract(sin(n * 127.1 + uSeed * 3.7) * 43758.5453); }
float pnoise1(float x, float per) {
    float i = floor(x), f = fract(x), u = f * f * (3.0 - 2.0 * f);
    return mix(hash11(mod(i, per)), hash11(mod(i + 1.0, per)), u);
}
float pfbm1(float x, float per) {
    float v = 0.0, a = 0.5;
    for (int k = 0; k < 5; k++) { v += a * pnoise1(x, per); x *= 2.0; per *= 2.0; a *= 0.5; }
    return v;
}

float sat(float x) { return clamp(x, 0.0, 1.0); }

// Camera ray for a camera at ro looking at ta, with a lens of the given zoom.
vec3 camRay(vec2 uv, vec3 ro, vec3 ta, float zoom) {
    vec3 f = normalize(ta - ro);
    vec3 r = normalize(cross(vec3(0, 1, 0), f));
    vec3 u = cross(f, r);
    return normalize(uv.x * r + uv.y * u + zoom * f);
}

// Slab test against an axis-aligned box. Returns distance (or -1) and the normal.
float boxHit(vec3 ro, vec3 rd, vec3 bmin, vec3 bmax, out vec3 n) {
    vec3 inv = 1.0 / rd;
    vec3 t0 = (bmin - ro) * inv, t1 = (bmax - ro) * inv;
    vec3 tn = min(t0, t1), tf = max(t0, t1);
    float a = max(max(tn.x, tn.y), tn.z), b = min(min(tf.x, tf.y), tf.z);
    if (b < max(a, 0.0)) return -1.0;
    n = -sign(rd) * step(tn.yzx, tn.xyz) * step(tn.zxy, tn.xyz);
    return a;
}

float sphereHit(vec3 ro, vec3 rd, vec3 c, float r) {
    vec3 oc = ro - c;
    float b = dot(oc, rd), h = b * b - dot(oc, oc) + r * r;
    if (h < 0.0) return -1.0;
    return -b - sqrt(h);
}

float sdBox2(vec2 p, vec2 b) { vec2 d = abs(p) - b; return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); }
float sdCapsule2(vec2 p, vec2 a, vec2 b, float r) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / dot(ba, ba));
    return length(pa - ba * h) - r;
}

float smin(float a, float b, float k) {
    float h = sat(0.5 + 0.5 * (b - a) / k);
    return mix(b, a, h) - k * h * (1.0 - h);
}

// A standing figure seen from behind, about 1 unit tall, feet at the origin.
float sdFigure(vec2 p) {
    float d = length((p - vec2(0.0, 0.905)) * vec2(1.0, 0.9)) - 0.068;
    float body = sdCapsule2(p, vec2(0.0, 0.5), vec2(0.0, 0.74), 0.095);
    body = smin(body, sdCapsule2(p, vec2(-0.085, 0.765), vec2(0.085, 0.765), 0.045), 0.04);
    body = smin(body, sdCapsule2(p, vec2(-0.12, 0.74), vec2(-0.125, 0.46), 0.033), 0.03);
    body = smin(body, sdCapsule2(p, vec2(0.12, 0.74), vec2(0.125, 0.46), 0.033), 0.03);
    body = smin(body, sdCapsule2(p, vec2(-0.045, 0.5), vec2(-0.055, 0.03), 0.045), 0.03);
    body = smin(body, sdCapsule2(p, vec2(0.045, 0.5), vec2(0.06, 0.03), 0.045), 0.03);
    d = smin(d, body, 0.03);
    return min(d, sdCapsule2(p, vec2(-0.075, 0.01), vec2(0.085, 0.01), 0.025));
}
