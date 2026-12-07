// KPI Variance Explainer: five stone bars stand in a dry meadow like a bar chart,
// backlit by a low sun. One bar is a mirror (the number that was checked).
// Light shafts fall between the bars; the camera slides slowly side to side.

const vec3 SUN_DIR = vec3(-0.28, 0.07, 1.0);
const vec3 SUN_COL = vec3(3.2, 1.85, 0.9);
const int NB = 5;

vec3 barMin(int i) {
    float hs[5] = float[5](1.25, 2.0, 1.55, 2.75, 3.55);
    float x = -2.3 + float(i) * 1.15;
    return vec3(x - 0.32, 0.0, -0.32 + 0.25 * float(i % 2)) + vec3(0.0, 0.0, 0.0) * hs[i];
}
vec3 barMax(int i) {
    float hs[5] = float[5](1.25, 2.0, 1.55, 2.75, 3.55);
    float x = -2.3 + float(i) * 1.15;
    return vec3(x + 0.32, hs[i], 0.32 + 0.25 * float(i % 2));
}

float hitBars(vec3 ro, vec3 rd, out vec3 n, out int id) {
    float best = 1e9;
    id = -1;
    for (int i = 0; i < NB; i++) {
        vec3 nn;
        float t = boxHit(ro, rd, barMin(i), barMax(i), nn);
        if (t > 0.0 && t < best) { best = t; n = nn; id = i; }
    }
    return id >= 0 ? best : -1.0;
}

bool blocked(vec3 p, vec3 d) {
    vec3 n; int id;
    return hitBars(p, d, n, id) > 0.0;
}

vec3 sky(vec3 rd) {
    vec3 sun = normalize(SUN_DIR);
    float h = max(rd.y, 0.0);
    float s = max(dot(rd, sun), 0.0);
    // Dusk: dark teal overhead, warm only around the sun and along the horizon.
    vec3 col = mix(vec3(0.16, 0.1, 0.075), vec3(0.012, 0.022, 0.04), pow(h, 0.3));
    col += vec3(1.0, 0.5, 0.2) * (pow(s, 8.0) * 0.28 + pow(s, 30.0) * 0.5) * exp(-h * 4.0);
    vec2 cp = rd.xz / (rd.y + 0.12) * 0.4;
    float c = smoothstep(0.55, 0.85, driftFbm(cp * vec2(0.6, 2.4) + 3.0, vec2(0.35, 0.0)));
    col = mix(col, col * vec3(1.6, 1.1, 0.85) + vec3(0.03, 0.015, 0.0), c * 0.7 * smoothstep(0.02, 0.2, rd.y));
    col += SUN_COL * (pow(s, 1200.0) * 8.0 + pow(s, 60.0) * 0.25);
    return col;
}

vec3 ground(vec3 p, vec3 rd, float t) {
    vec3 sun = normalize(SUN_DIR);
    float n = fbm(p.xz * 0.8), m = fbm(p.xz * 9.0 + 1.0);
    vec3 alb = mix(vec3(0.05, 0.035, 0.015), vec3(0.16, 0.1, 0.04), n) * (0.6 + 0.8 * m);
    float sh = blocked(p + vec3(0, 0.002, 0), sun) ? 0.08 : 1.0;
    // Backlit grass: tips glow when the sun is behind them.
    float back = pow(max(dot(rd, sun), 0.0), 3.0) * m;
    vec3 col = alb * (SUN_COL * sun.y * sh * 2.5 + vec3(0.1, 0.12, 0.16)) + SUN_COL * back * 0.09 * sh;
    return mix(col, vec3(0.5, 0.26, 0.12), sat(t / 50.0) * 0.85);
}

vec3 bar(vec3 p, vec3 n, vec3 rd, int id) {
    vec3 sun = normalize(SUN_DIR);
    if (id == 3) {                                         // the mirror bar
        vec3 r = reflect(rd, n);
        vec3 col = r.y > 0.0 ? sky(r) : ground(p + r * (-p.y / min(r.y, -0.01)), r, 8.0);
        float glint = exp(-pow((p.y + 0.3 * p.x - (4.7 - 5.0 * uT)) / 0.18, 2.0));   // off the bar at both ends of the loop
        return col * vec3(0.85, 0.8, 0.72) + vec3(1.2, 0.8, 0.5) * glint * 0.35;
    }
    float tex = fbm(p.xy * vec2(3.0, 9.0) + p.z * 4.0);
    vec3 alb = vec3(0.13, 0.11, 0.1) * (0.75 + 0.5 * tex);
    float dif = max(dot(n, sun), 0.0) * (blocked(p + n * 0.003, sun) ? 0.0 : 1.0);
    float sky = 0.5 + 0.5 * n.y;
    float rim = pow(1.0 - max(dot(-rd, n), 0.0), 4.0) * max(dot(rd, sun), 0.0);
    return alb * (SUN_COL * dif + vec3(0.08, 0.1, 0.14) * sky + vec3(0.06, 0.035, 0.02)) + SUN_COL * rim * 0.35;
}

vec3 render(vec2 uv) {
    vec3 ro = vec3(0.35, 1.05, -8.0);
    vec3 rd = camRay(uv, ro, vec3(0.1, 1.55, 0.0), 1.6);
    vec3 sun = normalize(SUN_DIR);

    vec3 n; int id;
    float tb = hitBars(ro, rd, n, id);
    float tg = rd.y < 0.0 ? -ro.y / rd.y : 1e9;
    float t = 60.0;
    vec3 col;
    if (tb > 0.0 && tb < tg) { t = tb; col = bar(ro + rd * tb, n, rd, id); }
    else if (tg < 1e8) { t = tg; col = ground(ro + rd * tg, rd, tg); }
    else col = sky(rd);

    // Light shafts: march through the haze and add light wherever the sun reaches.
    float steps = 18.0, end = min(t, 26.0), acc = 0.0;
    float j = hash12(gl_FragCoord.xy);
    for (float k = 0.0; k < 18.0; k++) {
        float d = end * (k + j) / steps;
        vec3 p = ro + rd * d;
        if (!blocked(p, sun)) acc += 1.0;
    }
    float cs = max(dot(rd, sun), 0.0);
    float phase = 0.01 + pow(cs, 12.0) * 0.06 + pow(cs, 90.0) * 0.5;
    col = col * exp(-0.008 * t) + SUN_COL * vec3(1.0, 0.85, 0.7) * (acc / steps) * phase * (1.0 - exp(-0.03 * end)) * 0.6;
    // Dust rising slowly through the light, each speck on its own schedule.
    float speck = dustField(uv, 34.0, 0.16, vec2(0.15, 1.0), 2.0);
    col += SUN_COL * speck * (acc / steps) * 0.14 * (0.3 + pow(cs, 6.0));
    return col;
}
