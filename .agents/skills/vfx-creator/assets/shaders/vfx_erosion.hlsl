#ifndef VFX_EROSION_INCLUDED
#define VFX_EROSION_INCLUDED
#include "vfx_common.hlsl"
// Họ chính: 4 texture xám + 4 kênh Dynamic Param (dp) theo từng hạt.
//   main  = hình dạng        dp.x = 1 nguyên -> 0 tan hết
//   erode = nhiễu ăn mòn     dp.y = dời dải sáng theo v (chỉ có tác dụng khi edge.y khác 1)
//   mask  = mờ mép (alpha)   dp.z = kéo main chạy theo scrollDir
//   warp  = nhiễu làm méo    dp.w = lực méo theo hạt
struct ErosionParams
{
    float2 scrollDir;    // (1,0): chạy dọc cung; (0,-1): chạy ngang bề rộng
    float2 warp;         // x lực cố định, y trộn: 0 = lấy dp.w, 1 = lấy x
    float  warpShift;    // 1 = đẩy theo v (mặc định), 0 = phóng quanh tâm UV
    float2 erosion;      // x số mũ (0 = cắt cứng, 1 = mềm), y trộn: 0 = trừ thẳng main, 1 = theo nhiễu
    float2 edge;         // x: 0 = sáng đều, 1 = tối ở v = 0 và sáng dần tới v = 1; y độ gắt
    float2 hideFace;     // x = 1 ẩn mặt trước, y = 1 ẩn mặt sau
    float2 glow;         // x số mũ, y cường độ
    float  maskPower;
};

float ErosionShape(float m, float t, float dpx, float2 p)
{
    float e = dpx - 1.0;
    t = max(t, 1e-3);   // nhiễu đen tuyệt đối vẫn phải đặc khi dp.x = 1
    float s = smoothstep(0.0, 1.0, (t + e) / t);
    // số mũ 0: pow(s,0) = 1 khi s > 0 -> mép cắt cứng kiểu cel
    return lerp(saturate(m + e), m * min(1.0, SafePow(s, p.x)), p.y);
}

float ErosionEdge(float v, float dpy, float2 p)
{
    float e = saturate((1.0 + dpy - p.x) * p.y + v - dpy);
    return e * e;
}

float2 ErosionWarp(float2 uv, float n, float k, float shift)
{
    float2 scaled = 0.5 + (uv - 0.5) * (1.0 + k * (n - 0.5));
    return lerp(scaled, uv - float2(0.0, k * n), shift);
}

// Trả rgb HDR chưa nhân alpha, a trong 0..1. uv0 = UV gốc của mesh; main/erode/mask đã lấy mẫu .r
float4 ErosionCompose(float m, float t, float mask, float v, float4 dp, float4 hdr, ErosionParams p, bool front, float softFade)
{
    float shape = ErosionShape(m, t, dp.x, p.erosion);
    float edge = ErosionEdge(v, dp.y, p.edge);
    float face = saturate(1.0 - (front ? p.hideFace.x : p.hideFace.y));
    float3 rgb = hdr.rgb * SafePow(edge * shape, p.glow.x) * p.glow.y * face;
    float a = saturate(SafePow(mask, p.maskPower) * shape * face * hdr.a * softFade);
    return float4(rgb, a);
}
#endif
