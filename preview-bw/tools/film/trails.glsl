// Banking Transaction Platform: long-exposure light trails sweep round in lanes, like
// transactions in a stream. One orange trail (the flagged one) leaves its lane and
// breaks away. A dark horizon with a warm rim sits underneath.
// Each lane carries evenly spaced lights; over a loop each light moves to where the
// next one started, so the loop is seamless and the movement stays slow.

const vec2 CEN = vec2(0.62, -0.95);

vec3 lane(vec2 uv, float i) {
    float r0 = 0.55 + 0.055 * i + 0.03 * hash12(vec2(i, 2.0));
    float squash = 0.62 + 0.05 * hash12(vec2(i, 5.0));
    vec2 p = (uv - CEN) * vec2(1.0, 1.0 / squash);
    float r = length(p);
    float th = atan(p.y, -p.x);                            // 0 on the left, rising anticlockwise
    float w = mix(0.0016, 0.007, hash12(vec2(i, 7.0)));
    float m = 2.0 + floor(hash12(vec2(i, 9.0)) * 3.0);    // lights on this lane
    float gap = TAU / m;
    float head = hash12(vec2(i, 11.0)) * TAU + gap * uT;
    float d = mod(head - th, gap);                         // how far behind the nearest head
    float tail = exp(-d / mix(0.5, 1.6, hash12(vec2(i, 13.0)))) + 1.5 * exp(-pow(min(d, gap - d) / 0.02, 2.0));
    float across = exp(-pow((r - r0) / w, 2.0)) + 0.25 * exp(-pow((r - r0) / (w * 6.0), 2.0));
    float pick = hash12(vec2(i, 17.0));
    vec3 c = pick < 0.45 ? vec3(0.45, 0.62, 1.0) : (pick < 0.75 ? vec3(0.5, 0.95, 0.72) : vec3(1.0, 0.97, 0.92));
    return c * across * tail * mix(0.7, 2.2, hash12(vec2(i, 19.0)));
}

vec3 render(vec2 uv) {
    // Deep background with soft, out-of-focus light.
    vec3 col = vec3(0.004, 0.008, 0.012);
    col += vec3(0.05, 0.12, 0.2) * exp(-length(uv - vec2(-0.35, 0.25)) * 2.6);
    col += vec3(0.04, 0.12, 0.07) * exp(-length(uv - vec2(-0.6, -0.1)) * 3.5);
    float f = driftFbm(uv * 2.0, vec2(-0.3, 0.0));
    col *= 0.6 + 0.8 * f;

    for (float i = 0.0; i < 22.0; i++) col += lane(uv, i);

    // The flagged trail: an orange light on its own tilted path, once round per loop.
    vec2 pf = uv - vec2(0.15, -0.55);
    pf = mat2(0.94, -0.34, 0.34, 0.94) * pf;
    pf.y /= 0.42;
    float rf = length(pf), thf = atan(pf.y, -pf.x);
    float headf = -0.4 + TAU * uT;
    float df = mod(headf - thf, TAU);
    float tailf = exp(-df / 0.9) + 2.0 * exp(-pow(min(df, TAU - df) / 0.025, 2.0));
    float acrossf = exp(-pow((rf - 0.82) / 0.006, 2.0)) + 0.35 * exp(-pow((rf - 0.82) / 0.04, 2.0));
    col += vec3(1.6, 0.62, 0.18) * acrossf * tailf * 2.2;

    // The horizon: a dark curve with a warm rim and a cool glow above it.
    vec2 hc = uv - vec2(-0.1, -2.25);
    float hd = length(hc * vec2(0.55, 1.0)) - 1.98;
    if (hd < 0.0) col = mix(col, vec3(0.004, 0.006, 0.008), smoothstep(0.0, 0.01, -hd));
    float rim = exp(-abs(hd) * 60.0) * smoothstep(-0.6, 0.6, uv.x);
    col += vec3(1.4, 0.7, 0.3) * rim * 0.9 + vec3(0.1, 0.25, 0.4) * exp(-max(hd, 0.0) * 9.0) * 0.25;
    return col;
}
