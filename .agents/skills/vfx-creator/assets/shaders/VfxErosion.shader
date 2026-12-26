// Shader hạt URP Unlit dùng họ Erosion. Chép cả thư mục shaders/ vào Assets.
// Particle System > Renderer > Custom Vertex Streams, đúng thứ tự:
//   Position, Color, UV, UV2, Custom1.xyzw, Custom2.xyzw   (TEXCOORD0.xy|zw, TEXCOORD1, TEXCOORD2)
// Custom1 = dp (x tan, y mép, z cuộn, w méo). Custom2 = màu HDR; bật Custom Data module cho cả hai.
Shader "Vfx/Erosion"
{
    Properties
    {
        _MainTex ("Main: hình dạng", 2D) = "white" {}
        _ErodeTex ("Erode: nhiễu tan", 2D) = "white" {}
        _MaskTex ("Mask: mờ mép", 2D) = "white" {}
        _WarpTex ("Warp: nhiễu méo", 2D) = "gray" {}
        _PanWarpMain ("Pan (xy warp, zw main) vòng/s", Vector) = (0,0,0,0)
        _PanErodeMask ("Pan (xy erode, zw mask) vòng/s", Vector) = (0,0,0,0)
        _Scroll ("Hướng cuộn main theo dp.z", Vector) = (1,0,0,0)
        _Warp ("Warp (x lực, y: 0 lấy dp.w / 1 lấy x, z: 1 đẩy theo v / 0 phóng)", Vector) = (0,1,1,0)
        _Erosion ("Erosion (x số mũ, y trộn)", Vector) = (0,1,0,0)
        _Edge ("Edge (x: 0 sáng đều / 1 tối phía v=0, y gắt, z ẩn mặt trước, w ẩn mặt sau)", Vector) = (0,1,0,0)
        _Glow ("Glow (x số mũ, y cường độ)", Vector) = (1,1,0,0)
        _MaskPower ("Số mũ mask", Float) = 1
        _DepthFade ("Soft particle mỗi mét (0 = tắt)", Float) = 0
        [Enum(UnityEngine.Rendering.BlendMode)] _SrcBlend ("Src", Float) = 5
        [Enum(UnityEngine.Rendering.BlendMode)] _DstBlend ("Dst (10 = alpha, 1 = add-alpha)", Float) = 10
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 0
        [Enum(UnityEngine.Rendering.CompareFunction)] _ZTest ("ZTest", Float) = 4
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Blend [_SrcBlend] [_DstBlend], One OneMinusSrcAlpha
        ZWrite Off
        ZTest [_ZTest]
        Cull [_Cull]
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "vfx_erosion.hlsl"

            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            TEXTURE2D(_ErodeTex); SAMPLER(sampler_ErodeTex);
            TEXTURE2D(_MaskTex); SAMPLER(sampler_MaskTex);
            TEXTURE2D(_WarpTex); SAMPLER(sampler_WarpTex);
            CBUFFER_START(UnityPerMaterial)
                float4 _MainTex_ST, _ErodeTex_ST, _MaskTex_ST, _WarpTex_ST;
                float4 _PanWarpMain, _PanErodeMask, _Scroll, _Warp, _Erosion, _Edge, _Glow;
                float _MaskPower, _DepthFade, _SrcBlend, _DstBlend, _Cull, _ZTest;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float4 color : COLOR; float4 uv : TEXCOORD0; float4 dp : TEXCOORD1; float4 hdr : TEXCOORD2; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; float4 dp : TEXCOORD1; float4 hdr : TEXCOORD2; float eyeDepth : TEXCOORD3; UNITY_VERTEX_OUTPUT_STEREO };

            Varyings vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 ws = TransformObjectToWorld(i.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(ws);
                o.eyeDepth = -TransformWorldToView(ws).z;
                o.uv = i.uv.xy; o.dp = i.dp; o.hdr = i.hdr * i.color;
                return o;
            }

            float4 frag(Varyings i, bool front : SV_IsFrontFace) : SV_Target
            {
                float t = _Time.y;
                float n = SAMPLE_TEXTURE2D(_WarpTex, sampler_WarpTex, PanUV(i.uv, _WarpTex_ST, _PanWarpMain.xy, t)).r;
                float k = lerp(i.dp.w, _Warp.x, _Warp.y);
                float2 mainUV = PanUV(i.uv, _MainTex_ST, _PanWarpMain.zw, t) + i.dp.z * _Scroll.xy;
                mainUV = ErosionWarp(mainUV, n, k, _Warp.z);
                float2 erodeUV = PanUV(i.uv, _ErodeTex_ST, _PanErodeMask.xy, t) - float2(0.0, k * n * _Warp.z);
                float m = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, mainUV).r;
                float e = SAMPLE_TEXTURE2D(_ErodeTex, sampler_ErodeTex, erodeUV).r;
                float a = SAMPLE_TEXTURE2D(_MaskTex, sampler_MaskTex, PanUV(i.uv, _MaskTex_ST, _PanErodeMask.zw, t)).r;
                float soft = 1.0;
                if (_DepthFade > 0.0)
                {
                    float2 suv = GetNormalizedScreenSpaceUV(i.positionCS);
                    soft = SoftFade(LinearEyeDepth(SampleSceneDepth(suv), _ZBufferParams), i.eyeDepth, _DepthFade);
                }
                ErosionParams p;
                p.scrollDir = _Scroll.xy; p.warp = _Warp.xy; p.warpShift = _Warp.z; p.erosion = _Erosion.xy;
                p.edge = _Edge.xy; p.hideFace = _Edge.zw; p.glow = _Glow.xy; p.maskPower = _MaskPower;
                return ErosionCompose(m, e, a, i.uv.y, i.dp, i.hdr, p, front, soft);
            }
            ENDHLSL
        }
    }
}
