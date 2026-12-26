// Khói, bụi, lửa có dải màu theo tuổi (texture RGBA nhóm real-*, puff-*). URP Unlit. Chép cả thư mục shaders/ vào Assets.
// Particle System > Renderer > Custom Vertex Streams, đúng thứ tự (giống VfxErosion):
//   Position, Color, UV, UV2, Custom1.xyzw, Custom2.xyzw   (TEXCOORD0.xy|zw, TEXCOORD1, TEXCOORD2)
// Custom1: x tan (1 nguyên -> 0 hết), y tuổi 0 -> 1, z ô flipbook (0 -> số ô - 1), w bỏ trống. Custom2 = màu HDR nhân thêm.
// Texture main và dải màu: tắt sRGB. Dải màu: Clamp, không mip, không nén.
Shader "Vfx/Ramp"
{
    Properties
    {
        _MainTex ("Main RGBA: xám = dải màu, alpha = độ phủ", 2D) = "white" {}
        _RampTex ("Dải màu: u = xám, v = tuổi", 2D) = "white" {}
        _RampMax ("Số do page.py ramp in ra", Float) = 1
        _ErodeTex ("Erode: nhiễu tan", 2D) = "white" {}
        _Grid ("Lưới ô (cột, hàng)", Vector) = (1,1,0,0)
        [Toggle] _FrameBlend ("Trộn hai ô liền nhau", Float) = 1
        _Fade ("1 mờ thật, 0 tan mép cứng", Range(0,1)) = 1
        _Softness ("Độ mềm mép tan", Range(0,1)) = 0.22
        _DepthFade ("Soft particle mỗi mét (0 = tắt)", Float) = 2
        [Enum(UnityEngine.Rendering.BlendMode)] _SrcBlend ("Src", Float) = 5
        [Enum(UnityEngine.Rendering.BlendMode)] _DstBlend ("Dst (10 = alpha, 1 = add-alpha)", Float) = 10
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Blend [_SrcBlend] [_DstBlend], One OneMinusSrcAlpha
        ZWrite Off
        Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "vfx_families.hlsl"

            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            TEXTURE2D(_RampTex); SAMPLER(sampler_RampTex);
            TEXTURE2D(_ErodeTex); SAMPLER(sampler_ErodeTex);
            CBUFFER_START(UnityPerMaterial)
                float4 _MainTex_ST, _RampTex_ST, _ErodeTex_ST, _Grid;
                float _RampMax, _FrameBlend, _Fade, _Softness, _DepthFade, _SrcBlend, _DstBlend;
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

            float4 frag(Varyings i) : SV_Target
            {
                float2 cell = clamp(i.uv, 0.004, 0.996);
                float4 px = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, FlipUV(cell, _Grid.xy, i.dp.z));
                float4 next = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, FlipUV(cell, _Grid.xy, i.dp.z + 1.0));
                px = lerp(px, next, _FrameBlend * smoothstep(0.0, 1.0, frac(i.dp.z)));
                float3 ramp = RampDecode(SAMPLE_TEXTURE2D(_RampTex, sampler_RampTex, float2(px.r, clamp(i.dp.y, 0.01, 0.99))).rgb, _RampMax);
                float e = SAMPLE_TEXTURE2D(_ErodeTex, sampler_ErodeTex, i.uv * _ErodeTex_ST.xy + _ErodeTex_ST.zw).r;
                float soft = 1.0;
                if (_DepthFade > 0.0)
                {
                    float2 suv = GetNormalizedScreenSpaceUV(i.positionCS);
                    soft = SoftFade(LinearEyeDepth(SampleSceneDepth(suv), _ZBufferParams), i.eyeDepth, _DepthFade);
                }
                return RampLayer(px.a, ramp, e, i.hdr, i.dp.x, _Softness, _Fade, 1.0, soft);
            }
            ENDHLSL
        }
    }
}
