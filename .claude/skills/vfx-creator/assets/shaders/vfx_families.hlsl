#ifndef VFX_FAMILIES_INCLUDED
#define VFX_FAMILIES_INCLUDED
#include "vfx_common.hlsl"
// Các họ còn lại. Mỗi hàm nhận giá trị đã lấy mẫu, trả rgb HDR + alpha 0..1.

// SIMPLE: glow, đĩa, tia. bias < 0 cắt bớt viền mờ
float4 SimpleLayer(float r, float4 hdr, float alphaPower, float bias, float softFade)
{
    return float4(hdr.rgb * r, saturate((SafePow(r, alphaPower) + bias) * hdr.a) * softFade);
}

// FLIPBOOK: r lấy ở FlipUV(). Nhiễu làm méo UV *trong ô* trước khi vào FlipUV
float2 FlipbookWarp(float2 uv, float noise, float strength) { return saturate(uv + (noise - 0.5) * strength); }
float4 FlipbookLayer(float r, float4 hdr, float glow, float alphaPower, float softFade)
{
    return float4(hdr.rgb * glow, saturate(SafePow(r, alphaPower) * hdr.a) * softFade);
}

// GRADIENT: một texture xám -> 3 màu; alpha hạt giảm thì dải màu tụt từ lõi về tối rồi mới mất
float4 GradientLayer(float r, float mask, float3 dark, float3 mid, float3 core, float4 hdr, float rim)
{
    float h = r - (1.0 - saturate(hdr.a));
    return float4(Ramp3(h, dark, mid, core) * hdr.rgb, saturate(h * 4.0) * mask * rim);
}

// RAMP: texture RGBA (nhóm real-*, puff-*). Kênh xám là vị trí trên dải màu, alpha là độ phủ.
// rampTexel: mẫu của dải màu nướng bằng "page.py ramp", u = xám, v = tuổi; dải lưu căn bậc hai nên bình phương lại
float3 RampDecode(float3 rampTexel, float rampMax) { return rampTexel * rampTexel * rampMax; }
// dissolve 1 -> 0 tan theo noise; fade 1: alpha hạt làm mờ thật (khói mỏng), 0: alpha hạt là ngưỡng tan (mép cứng)
float4 RampLayer(float coverage, float3 ramp, float noise, float4 hdr, float dissolve, float softness, float fade, float mask, float softFade)
{
    float a = saturate(hdr.a);
    float cut = smoothstep(0.02, 0.04 + softness, lerp(a, 1.0, fade) - (1.0 - dissolve) * noise * 2.0) * lerp(1.0, a, fade);
    return float4(ramp * hdr.rgb, coverage * cut * mask * softFade);
}

// TRAIL: maskA cuộn dọc dải, maskB đứng yên; low/high tách hai tông; tắt dần về đuôi u = 1
float4 TrailLayer(float maskA, float maskB, float u, float power, float threshold, float3 low, float3 high, float4 hdr, float tailBias)
{
    float m = SafePow(maskA * maskB, power);
    float tail = saturate(1.0 - u) + tailBias; tail = saturate(tail * tail * tail * tail * tail);
    return float4(lerp(low, high, saturate(m - threshold)) * hdr.rgb, saturate(m * tail * hdr.a));
}

// TOON BLAST: khối nổ đặc (opaque + clip) trên mesh blob/sphere/torus.
// heat 1 -> 0 theo tuổi: hot -> warm -> khói hai tông. nTS = normal map (-1..1), n = normal thế giới
float3 ToonBlastColour(float3 n, float3 nTS, float noise, float heat, float3 smoke, float3 warm, float3 hot, float bandSharp)
{
    float l = dot(normalize(n * nTS), float3(0.57735, 0.57735, 0.57735));   // đèn giả cố định, không theo scene
    float x = saturate(bandSharp * (noise * l - 0.5 + 1.333 * heat));        // bandSharp 2
    x = x * x * (3.0 - 2.0 * x);
    float3 c = smoke * clamp(floor(10.0 * l), 0.5, 1.0);
    c += warm * step(0.2, x);
    c += hot * step(0.5, x);
    return c;
}
// alpha hạt 1 -> 0; gọi clip() với kết quả để khối vỡ theo nhiễu
float ToonBlastClip(float noise, float alpha) { return noise + 1.333 * alpha - 0.8333; }
#endif
