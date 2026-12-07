// Generic: a mirror ball resting in a mountain meadow, clouds drifting over it.
// The camera sways a few degrees and back over the loop.

const vec3 SUN_DIR = vec3(-0.6, 0.38, 0.7);
const vec3 SUN_COL = vec3(2.6, 2.15, 1.6);
const vec3 HAZE = vec3(0.36, 0.42, 0.5);

float ridged(vec2 p) {
    float v = 0.0, a = 0.55;
    for (int i = 0; i < 5; i++) { v += a * (1.0 - abs(2.0 * vnoise(p) - 1.0)); p *= 2.1; a *= 0.5; }
    return v;
}

float ridge(float az) { return 0.03 + 0.2 * pow(ridged(vec2(az * 2.2 + 7.0, 3.3)), 2.0); }

vec3 skyCol(vec3 rd) {
    vec3 sun = normalize(SUN_DIR);
    float h = max(rd.y, 0.0);
    vec3 col = mix(vec3(0.5, 0.55, 0.6), vec3(0.06, 0.17, 0.45), pow(h, 0.45));
    if (rd.y > 0.0) {
        vec2 cp = rd.xz / (rd.y + 0.06) * 0.5;
        float c = smoothstep(0.5, 0.78, driftFbm(cp * 1.5 + 2.0, vec2(0.5, 0.15)));
        float lit = 0.7 + 0.5 * driftFbm(cp * 3.0 + vec2(0.4, 0.2), vec2(1.0, 0.3));
        col = mix(col, vec3(1.15, 1.1, 1.05) * lit, c * smoothstep(0.0, 0.1, rd.y));
    }
    col += SUN_COL * pow(max(dot(rd, sun), 0.0), 40.0) * 0.25;
    return col;
}

vec3 grassAt(vec2 p, float dist) {
    float n = fbm(p * 0.7), m = fbm(p * 6.0 + 3.0);
    vec3 alb = mix(vec3(0.07, 0.07, 0.025), vec3(0.22, 0.16, 0.05), n);
    alb = mix(alb, vec3(0.06, 0.08, 0.03), smoothstep(0.55, 0.85, m) * 0.7);
    alb *= mix(0.75 + 0.5 * m, 1.0, sat(dist / 25.0));
    return alb;
}

vec3 light(vec3 alb, float sh) {
    return alb * (SUN_COL * normalize(SUN_DIR).y * sh + vec3(0.3, 0.38, 0.5));
}

vec3 env(vec3 ro, vec3 rd) {
    float az = atan(rd.x, rd.z);
    if (rd.y > 0.0) {
        float r = ridge(az);
        if (rd.y < r) {
            float snow = smoothstep(r - 0.03, r - 0.008, rd.y) * step(0.06, r);
            float face = fbm(vec2(az * 30.0, rd.y * 90.0));
            vec3 rock = mix(vec3(0.07, 0.08, 0.07), vec3(0.16, 0.16, 0.14), face);
            vec3 m = light(mix(rock, vec3(0.75), snow), 0.6 + 0.4 * face);
            return mix(m, HAZE, 0.3 - 0.15 * snow);
        }
        return skyCol(rd);
    }
    float t = -ro.y / rd.y;
    vec3 p = ro + rd * t;
    return mix(light(grassAt(p.xz, t), 1.0), HAZE, sat(t / 90.0));
}

vec3 render(vec2 uv) {
    float a = 0.12;
    vec3 ro = vec3(5.6 * sin(a), 0.8, -5.6 * cos(a));
    vec3 rd = camRay(uv, ro, vec3(0.0, 1.15, 0.0), 1.45);
    vec3 C = vec3(0.0, 1.05, 0.0);
    float R = 1.05;
    vec3 sun = normalize(SUN_DIR);

    float ts = sphereHit(ro, rd, C, R);
    if (ts > 0.0) {
        vec3 p = ro + rd * ts, n = normalize(p - C);
        vec3 r = reflect(rd, n);
        vec3 col = env(p, r) * vec3(0.95, 0.9, 0.82);              // slightly warm chrome
        col *= 0.75 + 0.25 * pow(1.0 - max(dot(-rd, n), 0.0), 2.0);
        col += SUN_COL * pow(max(dot(r, sun), 0.0), 400.0) * 4.0;
        return col;
    }
    if (rd.y < 0.0) {
        float t = -ro.y / rd.y;
        vec3 p = ro + rd * t;
        float sh = sphereHit(p + vec3(0, 0.001, 0), sun, C, R) > 0.0 ? 0.15 : 1.0;
        float d = length((C - p).xz);
        float ao = 1.0 - 0.7 * exp(-max(d - 0.15, 0.0) * 2.5);
        vec3 col = light(grassAt(p.xz, t), sh) * ao;
        return mix(col, HAZE, sat(t / 90.0));
    }
    return env(ro, rd);
}
