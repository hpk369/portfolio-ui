// Northlake Deal Pricing Agent: a warm orange wall with a round gate cut through it.
// A person stands in the gate (the human approver); beyond is a calm sea at dusk.
// Shrubs sway in the foreground and the camera drifts in a little and back.

const vec3 SUN_DIR = vec3(-0.75, 0.42, -0.5);   // from the front left
const vec3 SUN_COL = vec3(2.4, 1.6, 1.0);
const vec3 GATE = vec3(0.0, 1.7, 0.0);          // centre of the opening
const float RAD = 1.25;
const float DEPTH = 0.8;                         // wall thickness

vec3 beyond(vec3 ro, vec3 rd) {
    // Sky and sea beyond the wall.
    float h = rd.y;
    vec3 sky = mix(vec3(1.0, 0.6, 0.36), vec3(0.1, 0.26, 0.52), sat(pow(max(h, 0.0) * 5.0, 0.7)));
    vec2 cp = rd.xz / (max(h, 0.0) + 0.1) * 0.3;
    float c = smoothstep(0.5, 0.8, driftFbm(cp * vec2(0.5, 3.0), vec2(0.3, 0.0)));
    sky = mix(sky, vec3(1.2, 0.95, 0.85), c * 0.5 * sat(h * 8.0));
    float isl = 0.025 + 0.05 * fbm(vec2(rd.x * 3.0 + 2.0, 0.5));
    if (h > 0.0 && h < isl && rd.x > -0.4 && rd.x < 0.5) {
        return mix(vec3(0.36, 0.2, 0.14), vec3(0.62, 0.42, 0.34), 0.5 + 0.5 * fbm(vec2(rd.x * 40.0, h * 90.0)));
    }
    if (h < 0.0) {
        float t = -(ro.y + 2.6) / h;                     // the sea, well below the gate
        vec3 p = ro + rd * t;
        float w = driftFbm(p.xz * vec2(0.6, 3.0), vec2(0.25, -1.2));
        vec3 sea = mix(vec3(0.05, 0.14, 0.2), vec3(0.2, 0.36, 0.45), w);
        sea += vec3(1.2, 0.8, 0.5) * pow(sat(1.0 - abs(rd.x * 4.0)), 4.0) * smoothstep(0.55, 0.85, w) * 0.6;
        return mix(sea, vec3(0.95, 0.7, 0.5), exp(-t * 0.05) * 0.0 + sat(1.0 - abs(h) * 12.0) * 0.6);
    }
    return sky;
}

vec3 render(vec2 uv) {
    vec3 ro = vec3(-0.6, 1.45, -6.9);
    vec3 rd = camRay(uv, ro, vec3(0.0, 1.75, 0.0), 1.45);
    vec3 sun = normalize(SUN_DIR);

    // Foreground shrubs, drawn in screen space and kept soft (out of focus).
    float sway = 0.006 * sin(TAU * uT + uv.x * 3.0);
    float top = -0.33 + 0.12 * fbm(vec2(uv.x * 3.2 + 1.0, 0.0)) + 0.05 * fbm(vec2(uv.x * 14.0, 3.0)) + sway;
    top += 0.18 * smoothstep(0.35, 0.85, abs(uv.x + 0.1));
    float bush = smoothstep(top + 0.012, top - 0.012, uv.y + 0.02 * vnoise(uv * 40.0));
    vec3 bushCol = mix(vec3(0.02, 0.035, 0.015), vec3(0.16, 0.18, 0.06), fbm(uv * 22.0 + loopv(0.15)) * smoothstep(top - 0.1, top, uv.y));

    vec3 col;
    float tw = -ro.z / rd.z;                              // front face of the wall, z = 0
    vec3 p = ro + rd * tw;
    vec2 q = p.xy - GATE.xy;
    if (tw > 0.0 && length(q) > RAD) {
        // The wall: plaster texture, warm light from the left, darker low down.
        float tex = fbm(p.xy * 2.0) * 0.6 + fbm(p.xy * 12.0) * 0.4;
        vec3 alb = vec3(0.62, 0.2, 0.06) * (0.8 + 0.35 * tex);
        float grad = 0.25 + 0.75 * sat(1.0 - length(p.xy - vec2(-3.2, 3.2)) / 6.5);
        grad *= 0.75 + 0.25 * smoothstep(-0.5, 0.5, driftFbm(p.xy * 0.4, vec2(0.5, 0.0)));   // soft cloud shadows passing
        col = alb * (SUN_COL * 0.6 * grad + vec3(0.07, 0.06, 0.07));
        col *= 0.7 + 0.3 * smoothstep(-0.2, 1.5, p.y);
        // The edge of the opening catches the light.
        col += vec3(0.6, 0.3, 0.15) * exp(-(length(q) - RAD) * 6.0) * 0.25;
    } else {
        // Inside the opening: the curved inner wall, the person, and what lies beyond.
        float zc = 1e9;
        vec2 oc = ro.xy - GATE.xy;
        float a = dot(rd.xy, rd.xy), b = dot(oc, rd.xy), c = dot(oc, oc) - RAD * RAD;
        float hh = b * b - a * c;
        if (hh > 0.0) {
            float t2 = (-b + sqrt(hh)) / a;               // exit through the tube wall
            vec3 pc = ro + rd * t2;
            if (pc.z > 0.0 && pc.z < DEPTH) zc = t2;
        }
        float tf = (DEPTH * 0.45 - ro.z) / rd.z;           // the person stands halfway through
        vec3 pf = ro + rd * tf;
        float floorY = GATE.y - RAD;
        float fig = sdFigure((pf.xy - vec2(0.15, floorY + 0.06 * 0.0)) / 0.95);
        if (fig < 0.0 && tf < zc) {
            float rim = smoothstep(-0.02, 0.0, fig) * smoothstep(0.1, 0.2, pf.x);
            col = vec3(0.018, 0.014, 0.014) + vec3(1.3, 0.85, 0.55) * rim * 0.35;
        } else if (zc < 1e8) {
            vec3 pc = ro + rd * zc;
            vec3 n = normalize(vec3(GATE.xy - pc.xy, 0.0));
            float lit = max(dot(n, sun), 0.0);
            float tex = fbm(vec2(atan(pc.y - GATE.y, pc.x) * 6.0, pc.z * 6.0));
            vec3 alb = vec3(0.66, 0.26, 0.09) * (0.85 + 0.3 * tex);
            col = alb * (SUN_COL * lit * 0.9 + vec3(0.35, 0.22, 0.2));
            col = mix(col, beyond(pc, rd) * 0.6, smoothstep(DEPTH * 0.6, DEPTH, pc.z) * 0.3);
        } else {
            col = beyond(ro, rd);
        }
        if (fig < 0.0 && tf < zc) {}
    }
    col = mix(col, bushCol * (SUN_COL * 0.35 + 0.15), bush);
    return col;
}
