"""Run in Blender MCP's background process on IronTeethRcCar_V4.blend.

Use the authored wheel hierarchies to label OBJ groups. Blender coordinates are
preserved for RcCarObjParser. Do not save the export-only steering clearances.
"""
from pathlib import Path
import bpy

source = Path(bpy.data.filepath)
if not bpy.app.background or source.name != 'IronTeethRcCar_V4.blend':
    raise RuntimeError('Export from IronTeethRcCar_V4.blend in background Blender.')

root = bpy.data.objects['Iron Teeth RC Car V4']
parts = {root: 'Body'}
for pivot in root.children:
    if pivot.type != 'EMPTY':
        continue
    x, y, z = pivot.location
    # The mod rotates the visual by 180 degrees about Unity Y.
    axle = 'Front' if y < 0 else 'Rear'
    side = 'Right' if x < 0 else 'Left'
    parts[pivot] = axle + side
    # Allow the larger wheels to swing through +/-28 degrees clear of the
    # bonnet, springs and rails. Keep the tread radius and axle heights.
    pivot.location.x = -.400 if x < 0 else .400
    pivot.scale.x = .80

if set(parts.values()) != {'Body', 'FrontRight', 'FrontLeft', 'RearRight', 'RearLeft'}:
    raise RuntimeError('Expected four distinct wheel pivots under the car root.')

bpy.ops.object.select_all(action='DESELECT')
counts = dict.fromkeys(parts.values(), 0)
for obj in root.children_recursive:
    if obj.type not in {'MESH', 'CURVE'} or obj.hide_render:
        continue
    part = parts[obj.parent]
    if obj.name.startswith('Axle housing'):
        obj.dimensions.z = .800  # Local Z runs along the shaft.
    obj.name = part + '_' + obj.name
    obj.select_set(True)
    counts[part] += 1
    bpy.context.view_layer.objects.active = obj
if not all(counts.values()):
    raise RuntimeError('An exported part has no geometry.')

bpy.context.view_layer.update()
bpy.ops.object.convert(target='MESH')
path = source.with_suffix('.obj')
bpy.ops.wm.obj_export(
    filepath=str(path), check_existing=False, export_selected_objects=True,
    forward_axis='Y', up_axis='Z', apply_modifiers=True,
    export_eval_mode='DAG_EVAL_RENDER', export_normals=True, export_uv=False,
    export_materials=True, export_pbr_extensions=True,
    export_triangulated_mesh=True, export_curves_as_nurbs=False,
    export_object_groups=True,
)
result = {'path': str(path), 'groups': counts, 'bytes': path.stat().st_size}
