Includes = {
	"gh_vic3_fog_of_war.fxh"
	"gh_snowfall.fxh"
}

PixelShader = {
	Code [[
		float3 GH_ApplyAtmosphericEffects(float3 Color, float3 WorldSpacePos, PdxTextureSampler2D FogOfWarAlphaMask, float ShadowMultiplier = 1.0)
		{
			float3 OutputColor = Color;

			OutputColor = GH_ApplySnowfall(OutputColor, WorldSpacePos);
			OutputColor = ApplyFogOfWar(OutputColor, WorldSpacePos, FogOfWarAlphaMask, ShadowMultiplier);

			// Project the camera's view axis onto the map, so the whole scene responds together.
            float2 focus = CameraPosition.xz + CameraLookAtDir.xz * ((6.0f - CameraPosition.y) / (abs(CameraLookAtDir.y) < 0.05f ? -0.05f : CameraLookAtDir.y));
            float2 edge = abs(focus - float2(1889.0f,5238.0f)) - float2(294.0f,135.0f);
            float influence = (1.0f-smoothstep(0.0f,55.0f,length(max(edge,float2(0.0f,0.0f))))) * (1.0f-FlatMapLerp);
            return lerp(OutputColor, OutputColor * float3(0.55f,0.47f,0.47f), influence);
		}
	]]
}
