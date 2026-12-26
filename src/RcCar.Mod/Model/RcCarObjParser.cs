using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace LouisPaulet.RcCar {
  internal static partial class RcCarObjParser {
    public static RcCarObjData[] Parse(Stream stream) {
      using var reader = new StreamReader(stream);
      var sourceVertices = new List<Vector3>(60000);
      var sourceNormals = new List<Vector3>(60000);
      var parts = new RcCarObjData[5];
      var caches = new Dictionary<long, int>[parts.Length];
      for (int i = 0; i < parts.Length; i++) {
        parts[i] = new RcCarObjData();
        caches[i] = new Dictionary<long, int>();
      }
      string material = "V4_Graphite";
      int part = 0;
      string? line;
      while ((line = reader.ReadLine()) != null) {
        if (line.Length == 0 || line[0] == '#') continue;
        if (line.StartsWith("v ", StringComparison.Ordinal)) AddVector(line, sourceVertices, false);
        else if (line.StartsWith("vn ", StringComparison.Ordinal)) AddVector(line, sourceNormals, true);
        else if (line.StartsWith("g ", StringComparison.Ordinal))
          part = PartIndex(line.Substring(2));
        else if (line.StartsWith("usemtl ", StringComparison.Ordinal))
          material = line.Substring(7).Trim();
        else if (line.StartsWith("f ", StringComparison.Ordinal)) {
          RcCarObjData result = parts[part];
          if (!result.GroupsByName.TryGetValue(material, out RcCarMaterialGroup? group)) {
            group = new RcCarMaterialGroup(material);
            result.GroupsByName.Add(material, group);
            result.Groups.Add(group);
          }
          AddFace(line, group, sourceVertices, sourceNormals, result, caches[part]);
        }
      }
      foreach (RcCarObjData mesh in parts)
        if (mesh.Vertices.Count == 0) throw new InvalidDataException("RC car body or wheel mesh is empty.");
      return parts;
    }

    // Each group carries its Blender pivot, including the individual treads and rivets.
    private static int PartIndex(string group) {
      if (group.StartsWith("Body_", StringComparison.Ordinal)) return 0;
      if (group.StartsWith("FrontRight_", StringComparison.Ordinal)) return 1;
      if (group.StartsWith("FrontLeft_", StringComparison.Ordinal)) return 2;
      if (group.StartsWith("RearRight_", StringComparison.Ordinal)) return 3;
      if (group.StartsWith("RearLeft_", StringComparison.Ordinal)) return 4;
      throw new InvalidDataException("Unknown RC car OBJ group: " + group);
    }

    private static void AddVector(string line, List<Vector3> target, bool normalize) {
      string[] fields = SplitFields(line);
      Vector3 vector = new(ParseFloat(fields[1]), ParseFloat(fields[3]), ParseFloat(fields[2]));
      target.Add(normalize ? vector.normalized : vector);
    }

  }
}
