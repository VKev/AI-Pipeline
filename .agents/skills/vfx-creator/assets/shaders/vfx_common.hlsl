#ifndef VFX_COMMON_INCLUDED
#define VFX_COMMON_INCLUDED
// Khối dùng chung cho mọi họ shader VFX. Không phụ thuộc engine.

// pow an toàn: nền x <= 0 trả 0, tránh NaN đen màn hình trên mobile
float SafePow(float x, float p) { return x <= 0.0 ? 0.0 : pow(max(x, 1e-6), p); }

// Bốn bộ UV của một lớp đều đi qua đây. st = tiling xy, offset zw; pan = vòng mỗi giây
float2 PanUV(float2 uv, float4 st, float2 pan, float time) { return uv * st.xy + st.zw + frac(pan * time); }

// Mềm mép chỗ hạt cắt mặt sàn. perMeter: 2 = mờ trong 0,5 m; 1 = trong 1 m
float SoftFade(float sceneEyeDepth, float pixelEyeDepth, float perMeter) { return saturate((sceneEyeDepth - pixelEyeDepth) * perMeter); }

// 1 ở viền, ~0 ở giữa. invert = 1 đảo lại (đặc ở giữa)
float Rim(float3 n, float3 v, float power, float invert)
{
    float f = pow(max(1e-4, 1.0 - saturate(dot(normalize(n), normalize(v)))), power) * 0.96 + 0.04;
    return lerp(f, 1.0 - f, invert);
}

// Tan có độ mềm: amount 0 = nguyên, 1 = hết; soft 0..0.99
float Dissolve(float shape, float noise, float amount, float soft)
{
    float x = saturate(shape - soft * 0.5 + noise - amount * (2.0 - soft));
    float s = saturate((x - soft * 0.5) / max(1.0 - soft, 1e-3));
    return s * s * (3.0 - 2.0 * s);
}

// Ô flipbook, đánh số từ trái sang phải, trên xuống dưới (UV gốc dưới-trái)
float2 FlipUV(float2 uv, float2 grid, float frame)
{
    float i = clamp(floor(frame + 1e-3), 0.0, grid.x * grid.y - 1.0);
    float2 c = float2(fmod(i, grid.x), floor(i / grid.x));
    return float2((uv.x + c.x) / grid.x, (uv.y + grid.y - 1.0 - c.y) / grid.y);
}

// Dải 3 màu theo độ sáng: tối -> giữa -> lõi
float3 Ramp3(float h, float3 dark, float3 mid, float3 core)
{
    h = saturate(h);
    return h < 0.5 ? lerp(dark, mid, h * 2.0) : lerp(mid, core, h * 2.0 - 1.0);
}
#endif
