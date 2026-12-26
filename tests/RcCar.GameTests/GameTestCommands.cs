// Compiled only with -p:RcCarGameTests=true. Commands execute on Unity's main thread,
// through the real movement/support/collision code; normal mod builds have no test bridge.
using System;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace LouisPaulet.RcCar {
  public partial class RcCarController {
    private readonly System.Collections.Generic.List<GameObject> _gameTestWalls = new System.Collections.Generic.List<GameObject>();
    private bool _holdGameTestPose;
    private void ProcessGameTestCommand() {
      string directory = Environment.GetEnvironmentVariable("RC_CAR_GAME_TEST_DIR")
        ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
          "Documents", "Timberborn", "Mods", "RcCar", "generated", "game-tests");
      if (_car == null) return;
      string request = Path.Combine(directory, "request.txt");
      if (!File.Exists(request)) return;
      string[] args = File.ReadAllText(request).Trim().Split(' ');
      File.Delete(request);
      try {
        float Number(int i) => float.Parse(args[i], CultureInfo.InvariantCulture);
        switch (args[0]) {
          case "drive-frame":
            // Advance real driving once. Hold the resulting pose between requests
            // so keyboard polling cannot recenter the wheels before measurement.
            _holdGameTestPose = true;
            _movement.Drive(Number(1), Number(2));
            _cameraService.MoveTargetTo(_car.transform.position);
            goto case "wheels";
          case "wheels":
            WriteGameTestResponse(directory, _movement.GameTestWheels());
            return;
          case "resume":
            _holdGameTestPose = false;
            _movement.Stop();
            break;
          case "view":
            _cameraService.HorizontalAngle = Number(1);
            _cameraService.VerticalAngle = Number(2);
            _cameraService.ZoomLevel = Number(3);
            _cameraService.FieldOfView = Number(4);
            _cameraService.NearClipPlane = .05f;
            _cameraService.MoveTargetTo(_car.transform.position + Vector3.up * Number(5));
            WriteGameTestResponse(directory, _cameraService.OffsetFromTarget.ToString("F3"));
            return;
          case "position":
            _movement.Stop();
            _car.transform.SetPositionAndRotation(new Vector3(Number(1), Number(2), Number(3)),
              Quaternion.Euler(0f, Number(4), 0f));
            Physics.SyncTransforms();
            break;
          case "move":
            _car.transform.position = _movement.GameTestMove(_car.transform.position,
              _car.transform.rotation, new Vector3(Number(1), 0f, Number(2)),
              args.Length > 3 ? Number(3) : 0f);
            Physics.SyncTransforms();
            break;
          case "wall":
            var wall = new GameObject("RC Car game test wall");
            wall.transform.position = new Vector3(Number(1), Number(2), Number(3));
            wall.AddComponent<BoxCollider>().size = new Vector3(Number(4), Number(5), Number(6));
            _gameTestWalls.Add(wall);
            Physics.SyncTransforms();
            break;
          case "clear-walls":
            foreach (GameObject testWall in _gameTestWalls) {
              testWall.SetActive(false);
              UnityEngine.Object.Destroy(testWall);
            }
            _gameTestWalls.Clear();
            Physics.SyncTransforms();
            break;
          case "status": break;
          case "probe":
            WriteGameTestResponse(directory,
              _movement.GameTestProbe(_car.transform.position, _car.transform.rotation,
                new Vector3(Number(1), 0f, Number(2))));
            return;
          default: throw new ArgumentException("Unknown game test command.");
        }
        _cameraService.MoveTargetTo(_car.transform.position);
        Vector3 p = _car.transform.position;
        WriteGameTestResponse(directory,
          string.Format(CultureInfo.InvariantCulture, "{0:R} {1:R} {2:R}", p.x, p.y, p.z));
      } catch (Exception e) {
        WriteGameTestResponse(directory, "ERROR " + e.Message);
      }
    }

    private static void WriteGameTestResponse(string directory, string contents) {
      string pending = Path.Combine(directory, "response.pending");
      string response = Path.Combine(directory, "response.txt");
      File.WriteAllText(pending, contents);
      if (File.Exists(response)) File.Delete(response);
      File.Move(pending, response);
    }
  }

  internal sealed partial class RcCarMovement {
    internal string GameTestWheels() {
      var state = new System.Collections.Generic.List<string>();
      Vector3 p = _car!.transform.position;
      state.Add(FormattableString.Invariant($"{p.x:R} {p.y:R} {p.z:R} {_car.transform.eulerAngles.y:R}"));
      foreach (Transform wheel in _wheels!) {
        Quaternion rotation = wheel.localRotation;
        Vector3 axle = rotation * Vector3.right;
        float steer = Vector3.SignedAngle(Vector3.right, axle, Vector3.up);
        float roll = Vector3.SignedAngle(Vector3.up, rotation * Vector3.up, -axle);
        Mesh mesh = wheel.GetComponent<MeshFilter>().sharedMesh;
        state.Add(FormattableString.Invariant($"{steer:R} {roll:R} {mesh.vertexCount} {mesh.subMeshCount}"));
      }
      return string.Join(" ", state);
    }

    internal Vector3 GameTestMove(Vector3 position, Quaternion rotation, Vector3 displacement, float steering) {
      _steering = steering;
      return Move(position, rotation, displacement, FloorHeight(position), _mapSize.TerrainSize2D);
    }

    internal string GameTestProbe(Vector3 p, Quaternion r, Vector3 d) {
      float h = FloorHeight(p);
      bool supported = TryGetSupportedPosition(p + d, r, h, _mapSize.TerrainSize2D, true, out Vector3 target);
      float step = target.y - p.y;
      var overlaps = Physics.OverlapBox(target + Vector3.up * RcCarMovementSettings.CollisionSkinWidth,
        RcCarMovementSettings.CarHalfExtents, r, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
      string blockers = "";
      foreach (Collider c in overlaps) {
        if (!IsPartOfCar(c.transform) && !_worldQuery.IsDrivableSurfaceCollider(c)) blockers += c.name + c.bounds + ";";
      }
      return $"supported={supported} target={target} step={step} aligned={_worldQuery.IsAlignedStairTraversal(p, p+d,h,r)} "
        + $"stairs={_worldQuery.CanTraverseByStairs(p,p+d,h,h+step)} vertical={HasVerticalStepClearance(p,r,step)} "
        + $"clear={HasClearanceAt(target,r)} blockers={blockers}";
    }
  }
}
