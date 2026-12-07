// CineMatch: a lone figure on the crest of a dune at night, watching a giant
// glowing screen above the horizon. A beam of light crosses the haze, dust drifts
// through it, and the picture on the screen slowly changes colour.

vec3 film(vec2 p) {
    // What's playing: a slow pan across a landscape at sunset, its grade drifting
    // from warm to cool and back over the loop. p is -1.8..1.8 across, -1..1 up.
    float w = 0.5 + 0.5 * sin(TAU * uT);
    vec3 top = mix(vec3(0.08, 0.16, 0.34), vec3(0.3, 0.12, 0.2), w);
    vec3 low = mix(vec3(0.9, 0.62, 0.4), vec3(1.2, 0.5, 0.18), w);
    vec3 c = mix(low, top, smoothstep(-0.3, 0.9, p.y));
    vec2 sunP = vec2(0.35 + 0.2 * cos(TAU * uT), -0.05);
    c += vec3(1.4, 1.0, 0.6) * (smoothstep(0.17, 0.15, length(p - sunP)) + 0.25 * exp(-length(p - sunP) * 3.0));
    // The hills repeat every 4 units and the camera pans exactly 4 units a loop,
    // so the pan never jumps. (The screen shows 3.6 units, so no repeat is in view.)
    float pan = p.x + 4.0 * uT;
    float far = -0.2 + 0.25 * pfbm1(pan * 1.5, 6.0);
    float near = -0.55 + 0.3 * pfbm1(pan * 3.0 + 1.0, 12.0);
    c = mix(c, mix(low, top, 0.55) * 0.45, step(p.y, far));
    c = mix(c, vec3(0.04, 0.03, 0.04), step(p.y, near));
    return c * 0.7;
}

vec3 render(vec2 uv) {
    vec2 sc = vec2(0.17, 0.1), ss = vec2(0.27, 0.15);
    // Night sky.
    vec3 col = mix(vec3(0.012, 0.022, 0.03), vec3(0.025, 0.05, 0.065), sat(uv.y + 0.5));
    float st = step(0.996, hash12(floor((uv + 1.0) * 260.0))) * 0.5 * sat(uv.y * 3.0);
    col += st * vec3(0.7, 0.8, 1.0);

    // The screen, its picture, and the light it throws into the haze.
    float d = sdBox2(uv - sc, ss);
    vec3 avg = mix(vec3(0.42, 0.4, 0.38), film(vec2(0.0)) * 0.6 + film(vec2(0.3, -0.2)) * 0.4, 0.3);
    col += avg * (exp(-max(d, 0.0) * 7.0) * 0.18 + exp(-max(d, 0.0) * 30.0) * 0.3);
    if (d < 0.0) col = film((uv - sc) / ss.y) * (0.85 + 0.15 * smoothstep(0.0, -0.01, d));

    // A beam crossing from the top left, with dust drifting in it.
    vec2 bo = vec2(-0.95, 0.55);
    vec2 bd = normalize(sc - bo);
    vec2 rel = uv - bo;
    float along = dot(rel, bd), off = abs(rel.x * bd.y - rel.y * bd.x);
    float beam = exp(-pow(off / (0.02 + along * 0.08), 2.0)) * smoothstep(0.0, 0.3, along) * step(along, length(sc - bo));
    float speck = dustField(uv, 70.0, 0.12, bd * 1.2, 2.0);
    float dust = speck * 1.5 + driftFbm(uv * 6.0, bd * 0.6) * 0.5;
    col += avg * 0.22 * beam * (0.5 + dust);

    // The dune: a curved crest, sand catching the screen's light along the top.
    float crest = -0.16 - 0.2 * uv.x * uv.x + 0.04 * uv.x + 0.012 * fbm(vec2(uv.x * 4.0, 1.0));
    if (uv.y < crest) {
        float depth = crest - uv.y;
        float ripple = fbm(vec2(uv.x * 9.0 + uv.y * 3.0, uv.y * 40.0));
        vec3 sand = vec3(0.08, 0.05, 0.035) * (0.7 + 0.6 * ripple);
        col = sand * exp(-depth * 4.0) + avg * 0.22 * exp(-depth * 18.0) * (0.6 + 0.4 * ripple);
        col += vec3(0.002, 0.003, 0.004);
    }
    // The figure on the crest, facing the screen, with light along its edge.
    vec2 fp = vec2(-0.3, -0.16 - 0.2 * 0.09 + 0.04 * -0.3);
    float fig = sdFigure((uv - fp) / 0.16);
    if (fig < 0.0) {
        float rim = smoothstep(-0.03, 0.0, fig) * smoothstep(0.0, 0.03, uv.x - fp.x);
        col = vec3(0.006, 0.005, 0.005) + avg * rim * 0.5;
    }
    return col;
}
