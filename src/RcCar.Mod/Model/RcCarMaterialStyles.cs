using UnityEngine;

namespace LouisPaulet.RcCar {
  internal static class RcCarMaterialStyles {
    public static RcCarMaterialStyle Get(string name) => name switch {
      "V4_Forged_iron" => new(64, 62, 65, .68f, .47f),
      "V4_Burnished_corners" => new(139, 120, 104, .69f, .39f),
      "V4_Graphite" => new(35, 33, 35, .50f, .52f),
      "V4_Machined_steel" => new(155, 143, 125, .74f, .36f),
      "V4_Foundry_blue_enamel" => new(50, 113, 120, .42f, .42f),
      "V4_Worn_enamel" => new(83, 125, 122, .53f, .47f),
      "V4_Gunmetal_bronze" => new(207, 123, 58, .76f, .35f),
      "V4_Brass_fittings" => new(235, 184, 96, .72f, .35f),
      "V4_Oxide_red_pipe" => new(178, 53, 26, .40f, .45f),
      "V4_Belt_leather" => new(137, 65, 29, .03f, .61f),
      "V4_Quarter_sawn_oak" => new(193, 124, 66, 0f, .54f),
      "V4_Pale_ash" => new(224, 166, 100, 0f, .57f),
      "V4_Split_ash_tread" => new(216, 159, 93, 0f, .55f),
      "V4_Split_oak_tread" => new(194, 130, 69, 0f, .55f),
      "V4_Mortised_ash" => new(218, 154, 87, 0f, .56f),
      "V4_End_post" => new(166, 89, 46, 0f, .56f),
      "V4_Oiled_walnut" => new(134, 75, 43, 0f, .63f),
      "EXTRACT_liquid_rim" => new(146, 242, 46, .10f, .14f, true, 255, false, .65f),
      "BADWATER_liquid_rim" => new(248, 54, 29, .10f, .14f, true, 255, false, .55f),
      "V3_green_extract" => new(101, 205, 41, .12f, .22f, true, 255, false, .50f),
      "V3_red_badwater" => new(200, 36, 28, .12f, .23f, true, 255, false, .40f),
      "V3_warm_lamp_glass" => new(255, 186, 89, .15f, .19f, true, 255, false, 2f),
      "V3_enamel_lettering" => new(229, 214, 177, .10f, .50f),
      "V3_clear_chemical_vessel" => new(218, 243, 237, .25f, .16f, false, 30, true),
      _ => new(74, 79, 85, .50f, .55f),
    };
  }

  internal readonly struct RcCarMaterialStyle {
    public readonly Color Color;
    public readonly float Metallic, Roughness, EmissionStrength;
    public readonly bool Emissive, Transparent;
    public RcCarMaterialStyle(byte r, byte g, byte b, float metallic, float roughness,
      bool emissive = false, byte alpha = 255, bool transparent = false, float emissionStrength = .35f) {
      Color = new Color32(r, g, b, alpha); Metallic = metallic; Roughness = roughness;
      Emissive = emissive; Transparent = transparent; EmissionStrength = emissionStrength;
    }
  }
}
