# Timberborn AI Harness Mod

A small source-first Timberborn mod that exposes a localhost command harness for Codex, pi.dev, shell scripts, or a future MCP wrapper.

This project follows the official Timberborn 1.0 modding pipeline. It builds a C# DLL and installs it into Timberborn's local mods directory instead of using BepInEx.

## Requirements

- macOS with Timberborn installed through Steam.
- Timberborn app path:
  `/Users/louispaulet/Library/Application Support/Steam/steamapps/common/Timberborn/Timberborn.app`
- Local mods path:
  `/Users/louispaulet/Documents/Timberborn/Mods`
- .NET SDK. If `dotnet` is not installed globally, `make bootstrap` installs a local SDK under `.tools/dotnet`.

## Useful Commands

```sh
make verify-env
make bootstrap
make test-fast
make smoke-fake
make verify-fast
make smoke-live
make build
make package
make install
make build-rc-car
make package-rc-car
make install-rc-car
make launch
make up
make down
make logs
make clean
scripts/timberborn-ai status
scripts/timberborn-ai place-water-tank
scripts/timberborn-ai interaction-request --topic "current situation"
scripts/timberborn-ai interaction-refresh
scripts/timberborn-ai interaction
scripts/timberborn-ai water-readiness
scripts/timberborn-pi-companion
scripts/fake-timberborn-harness
```

## Fast Test Loop

Use the layered loop for feature work:

```sh
make test-fast
make smoke-fake
make build
```

`make test-fast` runs Unity-free xUnit tests for the harness and RC car core logic, including terrain-height transitions, stair validation, path speed, JSON/response shape, interaction state, deterministic water math, and building aliases.

`make smoke-fake` starts `scripts/fake-timberborn-harness` on `http://127.0.0.1:18080`, drives the checked-in CLI and companion once, verifies deterministic water/building endpoints, and confirms an invalid placement returns controlled JSON failure. It does not launch Timberborn.

`make verify-fast` runs `test-fast`, `smoke-fake`, and `build` together. This should be the default check before installing or relaunching the game.

When Timberborn is already running with the mod loaded, use:

```sh
make smoke-live
```

`make smoke-live` refuses to launch the game. It checks the live localhost harness, creates a disposable settlement only if the harness reports it is still at the main menu, exercises the four-button interaction endpoints, verifies deterministic water readiness, and checks that a bad placement request fails without breaking follow-up status.

## Build And Install

```sh
make bootstrap
make build
make package
make install
```

`make package` creates `dist/AiHarness` with the mod manifest, `Code.dll`, and `AiHarness.Core.dll`. `make install` copies that folder to `/Users/louispaulet/Documents/Timberborn/Mods/AiHarness`.

## RC Car Prototype

The RC car mod groups its source into `Input`, `Movement`, `World`, and `Model`. The controller translates keyboard input into throttle and steering, while the support checker and shared footprint helper handle ground checks used by movement and spawning. Game-independent traversal rules live in `src/RcCar.Core`.

`make install-rc-car` builds and installs the independent `RC Car Prototype` mod to `/Users/louispaulet/Documents/Timberborn/Mods/RcCar`. Its package includes `Code.dll` and the game-independent `RcCar.Core.dll`. The vehicle uses the V4 Iron Teeth rover, with timber wheels, an armored wooden bonnet, green extract and red badwater cells, antenna, exposed belt drives and gears, reinforced roll frame, and rear gauges. It supports terrain movement, collision checks, and path speed boosts.

The runtime embeds `src/RcCar.Mod/Assets/IronTeethRcCar_V4.obj`; `RcCarMaterialStyles.cs` supplies Unity colors, metallicity, transparency, and emission. The layered wood grain, patinated metal, and bevels from Blender become solid runtime colors and evaluated mesh geometry. To re-export after editing V4, run `scripts/export_rc_car_v4.py` through Blender MCP with `IronTeethRcCar_V4.blend` open. The exporter places each wheel assembly into its own OBJ group and widens the stance, narrows the treads, and extends the axle shafts to the wheel hubs. OBJ axis conversion stays in the runtime parser.

The four assemblies contain tyres, tread blocks, iron rims, hubs, and rivets. Each is parented to a wheel pivot, so the two front pivots can steer and all four can roll. The driving radius matches the 0.24-unit tread. The chassis collider encloses the wider stance, and the visual offset places the tread on the ground.

Chemical glass uses the game's alpha-blended sprite shader (with a UI shader fallback) rather than relying on a runtime transparency switch in URP/Lit. In-game verification in disposable `RcCarV3GlassProof-20261102` confirmed visible green extract and red badwater through the glass, along with the seated hood, antenna, gears, and recovery winch.

- **WASD** accelerates, reverses, and steers.
- **Escape** exits driving mode; **V** resumes it. A status indicator above the bottom bar shows green **RC driving: ON** while driving and amber **RC driving: OFF** when stopped, along with the key to switch modes. If the car cannot spawn, it reports **RC car unavailable**.
- The camera follows the car while driving.
- Flat terrain and platforms at the car's current height are drivable. Any height change blocks movement unless a completed, aligned stair connects the two levels; this applies uphill and downhill.
- Paths keep their 1.5× forward speed multiplier over raw ground. Path speed does not allow a height change.
- Pushing against a wall or a blocked terrain/platform edge produces a gentle sideways slip (18% of blocked movement), with A/D steering influencing the escape side. Every sideways move requires collision clearance and support at the same height. Glancing contact keeps its natural slide direction; a stationary car does not drift. Stair transitions take priority over wall slip.

Run `make test-fast` and `make build-rc-car` for non-game checks. Stair continuation checks the car's longitudinal footprint, so the rear can clear the stair after the center reaches the landing. Height changes still require a completed, aligned stair under the center; nearby stairs cannot authorize climbing another block.

In-game V4 verification on 2026-12-26 used disposable Diorama / IronTeeth settlements in Timberborn 1.1.2.9. The normal release build spawned the rover and enabled RC driving in a fresh settlement. The optional test bridge created four wheel meshes with 18,119 vertices and 10 material groups apiece. All four rolled 375.89 degrees over 1.3383 world units forward and -382.88 degrees over -1.3632 units backward. The front axle reached both steering locks at +28 and -28 degrees, returned to center, and stayed centered while all rear wheels remained unsteered. Driven turns changed chassis yaw by +5.58 and -5.51 degrees. The green extract and red badwater were visible through the glass in both cameras.

The repeatable live wheel check is `tests/RcCar.GameTests/check_wheels.py`. The shared file-command client lives in `tests/RcCar.GameTests/game_test_client.py`. Build the optional bridge with `.tools/dotnet/dotnet build src/RcCar.Mod/RcCar.Mod.csproj -c Release -p:RcCarGameTests=true`, copy its DLL into the local RC Car mod, then relaunch Timberborn in a throwaway settlement. Run `python3 tests/RcCar.GameTests/check_wheels.py` to measure the Unity wheel transforms while the test bridge holds a stable pose. Use `make install-rc-car` to restore the normal release build.

In-game verification on 2026-11-01 passed ascent onto the landing, continuation from the previously stuck position, descent, blocked ascent/descent at neighboring edges without stairs, and rejection of unfinished platforms. WASD ascent was also checked visually in the disposable `RcCarStairFix-20261101` settlement.

The same scene also passed five wall-slip checks: head-on right slip, left steering, no stationary drift, natural glancing motion, and blocked corner movement without penetration. The test bridge creates temporary Unity wall colliders for these checks and removes them afterward. `MinimumWallSlipRatio` in `RcCarMovementSettings.cs` controls the slip strength.

Support-blocked edges are checked separately because they do not necessarily produce a Unity collider hit. In the normal release build, holding W at the platform edge in disposable `RcCarSlipControls-20261101` moved the car from x=55.450 to x=55.020 while z=50.730 and height=5.360 stayed constant. Before the support-slip fix, an additional two seconds holding W at that edge left the position unchanged. This check uses actual keyboard input through `Drive`, without the optional movement-command bridge.

The repeatable Unity traversal regression script is `tests/RcCar.GameTests/check_stair_scene.py`; its docstring describes the required disposable scene. Build the optional test bridge with `.tools/dotnet/dotnet build src/RcCar.Mod/RcCar.Mod.csproj -c Release -p:RcCarGameTests=true`, copy its DLL into the local RC Car mod as `Code.dll`, and restart in that test scene. Run `python3 tests/RcCar.GameTests/check_stair_scene.py` while the game is running. The bridge processes file commands on Unity's main thread through the actual movement and physics code. Set `RC_CAR_GAME_TEST_DIR` at launch and pass the same directory with `--directory` to override its default generated-files directory. `make install-rc-car` restores the normal release build, which excludes the bridge.

## Harness Commands

The mod starts a localhost HTTP server from the main menu and game contexts. The default base URL is:

```text
http://localhost:8080
```

Every response uses this shape:

```json
{
  "ok": true,
  "command": "status",
  "commandId": "status-...",
  "data": {},
  "error": null
}
```

Available endpoints:

```text
GET /api/ai-harness/status
GET /api/ai-harness/commands
GET|POST /api/ai-harness/new-game?settlement=...&map=...&faction=...
GET|POST /api/ai-harness/log?message=...
GET|POST /api/ai-harness/popup?message=...
GET|POST /api/ai-harness/screenshot?name=...
GET|POST /api/ai-harness/speed?value=0|1|2|3
GET|POST /api/ai-harness/camera?x=...&y=...&z=...&zoom=...
GET /api/ai-harness/buildings?query=...
GET|POST /api/ai-harness/place-building?template=water_tank&x=...&y=...&z=...&orientation=Cw0&flipped=false
GET /api/ai-harness/interaction
GET|POST /api/ai-harness/interaction/request?topic=...
GET|POST /api/ai-harness/interaction/show?interactionId=...&menuId=...&question=...&label1=...&kind1=...&payload1=... through label4/kind4/payload4
GET|POST /api/ai-harness/interaction/refresh
GET|POST /api/ai-harness/interaction/answer?button=1|2|3|4
GET|POST /api/ai-harness/interaction/tool-result?tool=...&ok=true|false&summary=...
GET|POST /api/ai-harness/interaction/clear
GET /api/ai-harness/game-context
GET /api/ai-harness/resource-summary?good=water
GET /api/ai-harness/water-readiness
```

`place-building` uses Timberborn block coordinates: `x` and `y` are map-plane coordinates, and `z` is elevation. If `x`, `y`, and `z` are omitted, the harness searches for a valid nearby placement around the current camera target.

The template aliases `water_tank`, `path`, `stairs`, and `platform` are intended for Pi and CLI use when exact runtime template names are not known.

The checked-in CLI wraps those endpoints with Python stdlib only:

```sh
scripts/timberborn-ai status
scripts/timberborn-ai commands
scripts/timberborn-ai new-game --settlement AiHarnessTest
scripts/timberborn-ai buildings tank
scripts/timberborn-ai log "bridge check"
scripts/timberborn-ai popup "Hello from Codex"
scripts/timberborn-ai screenshot bridge-check
scripts/timberborn-ai speed 1
scripts/timberborn-ai camera --x 32 --y 0 --z 29 --zoom 0.4
scripts/timberborn-ai place-water-tank
scripts/timberborn-ai place-path
scripts/timberborn-ai place-stairs
scripts/timberborn-ai place-platform
scripts/timberborn-ai place-building SmallTank.Folktails --x 32 --y 29 --z 3
scripts/timberborn-ai interaction-request --topic "current situation"
scripts/timberborn-ai interaction-refresh
scripts/timberborn-ai interaction-show --question "What should Pi do?" \
  --label "Water check" --kind tool --payload timberborn_water_readiness \
  --label "Build tips" --kind menu --payload building.pathing \
  --label "Game context" --kind tool --payload timberborn_game_context \
  --label "No" --kind no
scripts/timberborn-ai interaction-answer 1
scripts/timberborn-ai interaction-tool-result timberborn_water_readiness --ok --summary "Water readiness checked."
scripts/timberborn-ai game-context
scripts/timberborn-ai resource-summary water
scripts/timberborn-ai water-readiness
```

Set `TIMBERBORN_AI_URL` or pass `--base-url` if the AI Harness server is not on `http://localhost:8080`.

## Pi Adapter

The project-local Pi extension lives at `.pi/extensions/timberborn-ai-harness/index.ts`. It registers:

```text
timberborn_status
timberborn_list_buildings
timberborn_place_building
timberborn_interaction_state
timberborn_show_menu
timberborn_wait_for_choice
timberborn_record_tool_result
timberborn_game_context
timberborn_resource_summary
timberborn_water_readiness
```

Quick one-shot test:

```sh
pi -p --no-session --approve \
  -e .pi/extensions/timberborn-ai-harness/index.ts \
  --no-builtin-tools \
  --tools timberborn_place_building \
  "Use the timberborn_place_building tool to place one simple water tank in the current Timberborn game. Use template water_tank and omit coordinates so the harness searches near the camera."
```

## Four-Button Pi Loop

When the mod is active in a settlement, it adds an `Ask AI` HUD module with four numbered answer buttons and a recycle-icon refresh button. The current Pi text wraps inside a capped scroll area so verbose responses remain readable without pushing the buttons off-screen. Timberborn never sends freeform text to Pi. The game records a request, refresh request, or one of the four answers; a local Pi companion session polls the harness, chooses deterministic tools when needed, and posts the next four-option menu.

Interaction states are:

```text
idle -> requested -> menuShown -> answerSubmitted
idle -> requested -> menuShown -> toolRequested -> toolCompleted
menuShown -> refreshRequested -> menuShown
```

Menus posted by Pi must have exactly four options. Non-confirmation menus must include at least one deterministic tool option, one navigation/menu option, and one back/cancel/no option. Confirmation menus must include yes and no before any mutating action such as placing a building.

Generated/replayable menus are stored as JSON under:

```text
/Users/louispaulet/Documents/Timberborn/Mods/AiHarness/generated/interactions
```

Replay keys are based on `modVersion + skillId + menuPath + contextHash`. Pi should reuse a matching local menu before asking the model to generate another equivalent question.

The first bundled Pi skill snippets live under `.pi/extensions/timberborn-ai-harness/skills`:

```text
building.pathing
building.vertical-stacking
water.storage-readiness
construction.triage
```

Deterministic context tools intentionally do simple arithmetic in the mod. For example, `water-readiness` returns `waterPerBeaver`, `waterCapacityPerBeaver`, and `daysOfWater = availableWater / max(1, beavers * 2)` so Pi can advise without recomputing those values from prose.

For local manual testing without starting a full Pi session, run:

```sh
make up
```

The companion keeps Timberborn foregrounded, watches the interaction state, posts a four-button menu when `Ask AI` is pressed, rotates to alternate four-choice menus when refresh is requested, runs deterministic tool choices such as water readiness or game context, records the tool result, and posts the next menu.

Stop it with:

```sh
make down
```

## Verify In Timberborn

Use this only for final integration, DLL reload, Mod Manager, HUD rendering, screenshots, or behavior that needs real Timberborn services.

1. Run `make install`.
2. Run `make launch`, or open Steam and start Timberborn manually without save-loading launch parameters.
3. Press Escape to skip the intro video if it appears.
4. In the Timberborn Mod Manager, enable `AI Harness` and press OK.
5. From the main menu, run `scripts/timberborn-ai new-game --settlement AiHarnessTest --map Diorama --faction Folktails` to create a throwaway test settlement.
6. Run `scripts/timberborn-ai status` and confirm a JSON response with `"ok": true`.
7. Run `scripts/timberborn-ai popup "Hello from Codex"` and confirm the in-game popup.
8. Run `scripts/timberborn-ai speed 1`, then `scripts/timberborn-ai status`, and confirm the reported speed is `1`.
9. Run `scripts/timberborn-ai place-water-tank` and confirm it places `SmallTank.Folktails` as a construction site.
10. Run `scripts/timberborn-ai interaction-request --topic "current situation"` and confirm the HUD shows a requested Pi interaction.
11. Run `scripts/timberborn-ai interaction-show` with four labels/kinds, then answer using one of the four in-game HUD buttons or `scripts/timberborn-ai interaction-answer 1`.
12. Run `scripts/timberborn-ai interaction-refresh` or click the recycle-icon HUD button, then confirm the companion posts a refreshed four-choice menu.
13. Run `scripts/timberborn-ai water-readiness` and confirm deterministic water metrics are returned.
14. Run the Pi one-shot command above and confirm Pi reports a placed water tank.
15. For final proof, capture screenshots showing the four-button HUD, a Pi-posted four-option menu, a submitted answer, and a tool-result state.
16. Check logs with `make logs`; the mod should log its startup, interaction, and command messages in `Player.log`.

## References

- [Mechanistry timberborn-modding repository](https://github.com/mechanistry/timberborn-modding)
- [Official Timberborn modding wiki](https://github.com/mechanistry/timberborn-modding/wiki)
- [Quick start](https://github.com/mechanistry/timberborn-modding/wiki/Quick-start)
- [Coding basics](https://github.com/mechanistry/timberborn-modding/wiki/Coding-basics)
- [User interface](https://github.com/mechanistry/timberborn-modding/wiki/User-interface)
- [Mod directory structure](https://github.com/mechanistry/timberborn-modding/wiki/Mod-directory-structure)
- [Mod management](https://github.com/mechanistry/timberborn-modding/wiki/Mod-management)
- [Timberborn HTTP API guide](https://timberborn.io/)
