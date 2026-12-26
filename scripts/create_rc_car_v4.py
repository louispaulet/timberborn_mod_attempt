"""Build IronTeethRcCar_V4.blend in a background Blender session opened on V3.

Run through Blender MCP execute_blender_code_for_cli with:
    import runpy
    result = runpy.run_path('/absolute/path/to/create_rc_car_v4.py')['result']
Dimensions are in millimetres. The source file and the mod's active OBJ stay intact.
"""
from pathlib import Path
from math import atan2, cos, sin, tau, pi, tan
import bpy
from mathutils import Vector, Quaternion, Matrix

source = Path(bpy.data.filepath)
if source.name != 'IronTeethRcCar_V3.blend' or not bpy.app.background:
    raise RuntimeError('Run in background Blender on IronTeethRcCar_V3.blend.')

scene = bpy.context.scene
original = list(scene.objects)
root = bpy.data.objects['Iron Teeth RC Car V3']
root.name = 'Iron Teeth RC Car V4'
car = bpy.data.collections.new(root.name)
scene.collection.children.link(car)
car.objects.link(root)
# Keep the V3 studio. Only link the parts reused below into the new car.
for old in list(scene.collection.children):
    if old != car and old.name != 'Studio Presentation':
        scene.collection.children.unlink(old)

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
across = Matrix((Y, Z, X)).transposed().to_quaternion()
front = Quaternion(X, pi/2)
rear = Quaternion(X, -pi/2)


def color(code):
    return (*[((int(code[i:i+2], 16)/255 + .055)/1.055)**2.4 for i in (0, 2, 4)], 1)


def finish(name, base, light, metal, rough, grain=None, worn=False):
    """Object-space grain follows a part when it rotates, including each wheel stave."""
    mat = bpy.data.materials.new('V4 ' + name)
    mat.diffuse_color = color(base)
    mat.metallic, mat.roughness = metal, rough
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = rough

    def node(kind, x, y):
        n = nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        return n

    coord = node('TexCoord', -1280, 220)
    scale = node('VectorMath', -1080, 220)
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = grain or (80, 80, 80)
    link(coord.outputs['Object'], scale.inputs[0])
    offset = node('VectorMath', -870, 220)
    offset.operation = 'ADD'
    link(scale.outputs[0], offset.inputs[0])
    link(node('ObjectInfo', -1070, -70).outputs['Random'], offset.inputs[1])
    noise = node('TexNoise', -660, 220)
    noise.inputs['Scale'].default_value = 1
    noise.inputs['Detail'].default_value = 3.5
    noise.inputs['Distortion'].default_value = .38 if grain else .12
    link(offset.outputs[0], noise.inputs['Vector'])
    ramp = node('ValToRGB', -410, 220)
    lo, hi = ramp.color_ramp.elements
    lo.position, hi.position = (.36, .51) if worn else (.26, .76)
    lo.color, hi.color = color(base), color(light)
    if grain:
        ramp.color_ramp.elements.new(.38).color = color(base)
        ramp.color_ramp.elements.new(.47).color = color(light)
        ramp.color_ramp.elements.new(.54).color = color(base)
    link(noise.outputs['Fac'], ramp.inputs[0])
    link(ramp.outputs[0], shader.inputs['Base Color'])
    bump = node('Bump', -340, -80)
    bump.inputs['Strength'].default_value = .28 if grain else .21
    bump.inputs['Distance'].default_value = .00055 if grain else .00025
    link(noise.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], shader.inputs['Normal'])
    return mat


iron = finish('Forged iron', '302D31', '514F51', .68, .47)
edge = finish('Burnished corners', '564340', '928477', .69, .39, worn=True)
black = finish('Graphite', '17161B', '312D2C', .5, .52)
steel = finish('Machined steel', '6D6256', 'B5A892', .74, .36)
teal = finish('Foundry blue enamel', '244E55', '49868C', .42, .42)
chip = finish('Worn enamel', 'A06A42', '44777A', .53, .47, worn=True)
brass = finish('Gunmetal bronze', 'AD5C2B', 'EFA65D', .76, .35)
gold = finish('Brass fittings', 'C18A43', 'FFDB8F', .72, .35)
red = finish('Oxide red pipe', '782517', 'D44623', .4, .45)
leather = finish('Belt leather', '652F19', 'A35325', .03, .61)
oak = finish('Quarter sawn oak', 'AE6734', 'DE9C5C', 0, .54, (132, 7, 103))
ash = finish('Pale ash', 'CB8C52', 'F4BD7D', 0, .57, (114, 7, 98))
tread = finish('Split ash tread', 'BC8145', 'F9BD73', 0, .55, (116, 102, 7))
tread_dark = finish('Split oak tread', 'AD6C38', 'E8A95D', 0, .55, (105, 121, 7))
cross = finish('Mortised ash', 'C58041', 'F5B977', 0, .56, (6, 116, 87))
post = finish('End post', '824021', 'C77537', 0, .56, (91, 126, 5))
walnut = finish('Oiled walnut', '64351E', 'A86438', 0, .63, (6, 128, 84))
cream = bpy.data.materials['V3 enamel lettering']
wear = {iron: edge, teal: chip, brass: gold, red: brass}
frame, group = root, None


def section(name, pivot=None):
    global frame, group
    group = bpy.data.collections.new(name)
    car.children.link(group)
    frame = root
    if pivot is not None:
        frame = bpy.data.objects.new(name + ' pivot', None)
        group.objects.link(frame)
        frame.empty_display_size = .035
        frame.parent = root
        frame.location = Vector(pivot) / 1000


def place(obj, pos, rotation=None):
    obj.parent = frame
    obj.location = Vector(pos)/1000 - frame.location
    if rotation is not None:
        obj.rotation_euler = rotation.to_euler()
    return obj


def reuse(obj, pos=None, size=None, mat=None, rot=None):
    group.objects.link(obj)
    if pos is None:
        pos = obj.location * 1000
    place(obj, pos, rot)
    if size:
        obj.dimensions = Vector(size) / 1000
    if mat:
        obj.active_material = mat
    return obj


def mesh(name, pos, verts, faces, mat, bevel=0, rot=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata([Vector(p)/1000 for p in verts], [], faces)
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    place(obj, pos, rot)
    data.materials.append(mat)
    if smooth:
        for poly in data.polygons:
            poly.use_smooth = len(poly.vertices) == 4
    if bevel:
        mod = obj.modifiers.new('Eased edges', 'BEVEL')
        mod.width, mod.segments = bevel/1000, 2 if bevel >= 2 else 1
        mod.angle_limit = .36
        if mat in wear:
            data.materials.append(wear[mat])
            mod.material = 1
        mod.harden_normals = True
        obj.modifiers.new('Flat faces', 'WEIGHTED_NORMAL')
    return obj


def slab(name, pos, outline, depth, mat, bevel=0, rot=None, smooth=False):
    n = len(outline)
    verts = [(x, y, z) for z in (-depth/2, depth/2) for x, y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    return mesh(name, pos, verts, faces, mat, bevel, rot, smooth)


def box(name, pos, size, mat, bevel=3, rot=None):
    x, y, z = Vector(size)/2
    return slab(name, pos, [(-x, -y), (x, -y), (x, y), (-x, y)], 2*z, mat, bevel, rot)


def radial(r, n, start=0):
    return [(r*cos(a*tau/n + start), r*sin(a*tau/n + start)) for a in range(n)]


def cylinder(name, pos, radius, depth, mat, rot=None, bevel=1.5, n=24):
    return slab(name, pos, radial(radius, n), depth, mat, bevel, rot, n >= 20)


def ring(name, pos, outside, inside, depth, mat, rot=None, bevel=2, n=32):
    # Square-section annulus with continuous bevels and a real through-hole.
    verts, faces = [], []
    for r, z in [(outside, -depth/2), (outside, depth/2), (inside, depth/2), (inside, -depth/2)]:
        verts.extend((x, y, z) for x, y in radial(r, n, pi/n))
    for k in range(4):
        a, b = k*n, ((k+1) % 4)*n
        for i in range(n):
            j = (i+1) % n
            faces.append((a+i, a+j, b+j, b+i))
    obj = mesh(name, pos, verts, faces, mat, bevel, rot)
    if n >= 20:
        for face in obj.data.polygons:
            face.use_smooth = (face.index // n) % 2 == 0
    return obj


def pipe(name, points, radius, mat, rounded=False, closed=False):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius/1000
    data.bevel_resolution = 2
    data.resolution_u = 5
    data.use_fill_caps = True
    path = data.splines.new('BEZIER' if rounded else 'POLY')
    nodes = path.bezier_points if rounded else path.points
    nodes.add(len(points)-1)
    for p, v in zip(nodes, points):
        co = Vector(v)/1000
        if rounded:
            p.co = co
            p.handle_left_type = p.handle_right_type = 'AUTO'
        else:
            p.co = (*co, 1)
    path.use_cyclic_u = closed
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(mat)
    obj.parent = frame
    return obj


def beam(name, a, b, width, height, mat, bevel=3):
    a, b = Vector(a), Vector(b)
    v = b-a
    return box(name, (a+b)/2, (width, v.length, height), mat, bevel,
               Quaternion(X, atan2(v.z, v.y)))


def bolt(pos, rot=None, radius=9, mat=steel, name='Rivet'):
    # A shallow domed head, with the flat end embedded in the panel.
    if rot == across and pos[0] < 0:
        rot = across @ Quaternion(Y, pi)
    verts, faces = [], []
    n = 10
    for level, scale in [(-.42, 1), (.12, 1), (.41, .83), (.53, .47)]:
        verts.extend((x, y, level*radius) for x, y in radial(scale*radius, n))
    for k in range(3):
        for i in range(n):
            a, b = k*n+i, k*n+(i+1) % n
            faces.append((a, b, b+n, a+n))
    faces.extend((tuple(reversed(range(n))), tuple(range(3*n, 4*n))))
    return mesh(name, pos, verts, faces, mat, rot=rot, smooth=True)


def cog(name, pos, count, radius, tooth, depth, mat, rot, phase=0):
    outline = []
    base, tip = (.27, .14) if tooth > 15 else (.32, .21)
    for i in range(count):
        for f, r in [(-base, radius-tooth), (-tip, radius), (tip, radius), (base, radius-tooth)]:
            a = (i+f) * tau/count + phase
            outline.append((r*cos(a), r*sin(a)))
    return slab(name, pos, outline, depth, mat, min(2, tooth/7), rot)


section('01  •  Ladder frame')
for obj in original:
    if obj.name in {'Axle housing.002', 'Axle housing.003'}:
        continue  # Coincident copies of the original full-width axles.
    if obj.name.startswith(('Ladder chassis', 'Frame side rail', 'Axle housing',
                            'Suspension link', 'Suspension pivot')):
        reuse(obj, mat=black if 'chassis' in obj.name else iron)
        if 'chassis' in obj.name:
            obj.dimensions.x = .383
        elif 'rail' in obj.name:
            obj.location.x *= .72
reuse(bpy.data.objects['Armored body tub'], (0, 38, 40), (314, 874, 225), black)
for s in (-1, 1):
    box('Stringer', (197*s, 0, -110), (53, 1170, 64), oak, 6)
    box('Gear sill', (262*s, 0, -101), (88, 352, 67), oak, 5)
    for y in (-141, 141):
        box('Sill shoe', (271*s, y, -103), (86, 74, 81), iron, 6)
        bolt((315*s, y, -103), across, 12)


def wheel(axle, s, y):
    x, z = s*325, -75
    section(axle + (' L' if s < 0 else ' R') + '  •  Wheel', (x, y, z))
    name = axle + ' wheel rim '
    cylinder(axle + ' tyre core', (x, y, z), 211, 165, black, across, 3, 32)
    # A segmented timber tread is captured between two faceted iron tyres.
    sides = 16
    for i in range(sides):
        a = i*tau/sides
        inner, outer = 194, 237
        u, v = (r*tan(pi/sides) - 1.6 for r in (inner, outer))
        slab(axle + ' tread lug', (x, y, z), [(-u, inner), (-v, outer), (v, outer), (u, inner)][::-1],
             124, (tread, tread_dark, tread, tread, tread_dark)[i % 5], 3.8, Quaternion(X, a) @ across)
    ring(name + 'inboard', (x-75*s, y, z), 240, 177, 30, iron, across, 4, sides)
    ring(name + 'outer iron tyre', (x+77*s, y, z), 241, 175, 36, iron, across, 4.8, sides)
    ring(name + 'lip', (x+91*s, y, z), 179, 171, 7, edge, across, 1, 32)
    for i in range(12):
        # Radial planks form a recessed, dished wheel face.
        wedge = [(r*sin(a), r*cos(a)) for r, a in
                 [(39, -.24), (39, .24), (178, .254), (183, 0), (178, -.254)]]
        slab(name + 'felloe', (x+80*s, y, z), wedge, 17,
             (ash, oak, oak)[i % 3], 1.8, Quaternion(X, i*tau/12) @ across)
    for i in range(8):
        a = i*tau/8
        bolt((x+96*s, y+204*cos(a), z+204*sin(a)), across, 12, steel, 'Brass wheel lug')
    for part, dx, r, depth, mat in [('hub plate', 92, 82, 17, black),
                                    ('brass hub', 105, 70, 25, brass),
                                    ('axle cap', 115, 44, 9, black)]:
        cylinder(axle + ' ' + part, (x+s*dx, y, z), r, depth, mat, across, 3, 32)
    ring(axle + ' brass hub collar', (x+119*s, y, z), 61, 43, 14, brass, across, 3)
    cylinder(axle + ' axle cap nut', (x+121*s, y, z), 30, 13, iron, across, 2, 6)


for side in (-1, 1):
    wheel('Front', side, -425)
    wheel('Rear', side, 425)


section('02  •  Belt drive and springs')
for s in (-1, 1):
    box('Gearbox foundation', (205*s, 0, 60), (53, 360, 260), black, 14)
    box('Bearing block', (222*s, -32, 54), (40, 260, 212), iron, 9)
    # Pitch circles of 105 and 60 mm. Turn half a tooth for the mating pinion.
    phi = atan2(31, 162)
    for count, y, z, r, angle, metal in [(14, -43, 69, 115, phi, steel),
                                         (8, 119, 100, 70, phi + pi/8, brass)]:
        cylinder('Driveshaft', (254*s, y, z), 33, 82, black, across)
        cog('Final drive' if count == 14 else 'Pinion', (270*s, y, z),
            count, r, 22, 38, metal, across, angle)
        cylinder('Recess', (289*s, y, z), r*.62, 4, iron, across)
        ring('Gear flange', (292*s, y, z), r*.65, r*.56, 6, metal, across, 1.5)
        cylinder('Keyed bronze bush', (299*s, y, z), r*.35, 18, brass, across, 3)
        cylinder('Spindle', (310*s, y, z), 17, 15, black, across, 1.5, 6)
    for i in range(6):
        a = i*tau/6 + phi
        bolt((293*s, -43+53*cos(a), 69+53*sin(a)), across, 6, gold)
    # Two equal-radius pulleys so that the belt is tangent to both sheaves.
    for y, z in [(-125, -64), (119, 100)]:
        cylinder('Pulley stand', (306*s, y, z), 28, 48, iron, across, 2)
        cylinder('Sheave', (331*s, y, z), 44, 27, brass, across, 3)
        cylinder('Sheave recess', (344*s, y, z), 27, 8, black, across)
        bolt((351*s, y, z), across, 14, steel)
    angle = atan2(164, 244)
    for sign in (-1, 1):
        dy, dz = -47*sin(angle)*sign, 47*cos(angle)*sign
        beam('Drive belt', (330*s, -125+dy, -64+dz), (330*s, 119+dy, 100+dz),
             19, 9, leather, 1)
        arc = [(330*s, -125+dy, -64+dz), (330*s, 119+dy, 100+dz)]
        pipe('Belt piping', [(339*s, y, z) for x, y, z in arc], 2.5, gold)
    for y, z, start in [(-125, -64, pi/2), (119, 100, -pi/2)]:
        arc = [(330*s, y+47*cos(a), z+47*sin(a))
               for a in (angle+start+i*pi/18 for i in range(19))]
        pipe('Belt return', arc, 5, leather)
    box('Lower wishbone', (190*s, -285, 58), (78, 201, 47), iron, 5)
    for y, x, r, bottom, top in [(-220, 198, 25, 79, 236), (-326, 198, 22, 67, 185)]:
        cylinder('Damper', (x*s, y, (bottom+top)/2), r*.58, top-bottom, edge)
        for z in (bottom, top):
            cylinder('Spring seat', (x*s, y, z), r+9, 21, iron, bevel=3)
        coil = [(x*s+r*cos(t*tau/14), y+r*sin(t*tau/14),
                 bottom+14+(top-bottom-28)*t/56) for t in range(57)]
        pipe('Load spring', coil, 9, brass)

section('03  •  Timber bonnet and crossmembers')
# Re-seat V3's five planks on a rising bonnet, including its two headlight assemblies.
pitch = atan2(152, 356)
slope = Quaternion(X, pitch)


def hood(x, y, h):
    return Vector((x, -390, 212)) + slope @ Vector((0, y, h))


box('Bonnet cradle', hood(0, 0, -25), (407, 404, 45), black, 6, slope)
planks = [o for o in original if o.name.startswith('V3 bonnet oak plank')]
for i, obj in enumerate(sorted(planks, key=lambda o: o.location.x)):
    reuse(obj, hood((i-2)*78, 0, 5), (76, 399, 38), (oak, ash)[i % 2], slope)
    # Bake plank resizing so the grain and bevel do not stretch.
    obj.data.transform(Matrix.Diagonal((*obj.scale, 1)))
    obj.scale = (1, 1, 1)
    obj.modifiers[0].width = .004
box('Enamel spine', hood(0, -2, 31), (126, 397, 19), teal, 4, slope)
for s in (-1, 1):
    box('Strap iron', hood(185*s, 0, 16), (66, 399, 43), iron, 6, slope)
    box('Cheek', hood(211*s, 0, -7), (22, 390, 63), iron, 5, slope)
    for y in (-149, 0, 149):
        bolt(hood(185*s, y, 39), slope, 11)
        bolt(hood(223*s, y, -10), across, 9, edge)
    for y in (-163, 159):
        bolt(hood(43*s, y, 41), slope, 7, edge)
# Two incisors suspended from the central cog.
cog('Works badge', hood(0, -10, 45), 10, 50, 11, 9, gold, slope)
cylinder('Badge inset', hood(0, -10, 50), 27, 5, black, slope, 1)
for s in (-1, 1):
    box('Iron tooth', hood(s*9, -11, 54), (15, 29, 6), cream, 1.5, slope)
box('Cowl', (0, -155, 285), (489, 111, 76), cross, 8)
box('Spine return', (0, -155, 323), (124, 114, 18), teal, 4)
for s in (-1, 1):
    box('Top rail', (217*s, 194, 258), (73, 690, 90), oak, 7)
    box('Cowl bracket', (202*s, -152, 287), (110, 109, 84), iron, 6)
    bolt((s*259, -155, 285), across, 12)
    bolt((s*192, -152, 330), radius=10)
    bolt((s*40, -146, 333), radius=7, mat=brass)
    box('Nose gusset', (199*s, -570, 122), (55, 94, 116), iron, 6)
    bolt((227*s, -584, 124), across, 12)
    beam('Radiator brace', (91*s, -662, -59), (91*s, -574, 112), 51, 35, teal, 5)
    box('Bumper mount', (180*s, -593, -91), (55, 165, 68), walnut, 5)
box('Header', (0, -580, 121), (378, 83, 106), cross, 7)
box('Radiator', (0, -520, 17), (365, 141, 181), black, 9)
for i in range(4):
    box('Cooling fin', (0, -596, 51-i*24), (297, 18, 11), iron, 2)
for obj in original:
    if obj.name.startswith(('Headlamp brass bezel', 'Teal headlamp')):
        s = 1 if obj.location.x > 0 else -1
        if obj.name.startswith('Headlamp'):
            reuse(obj, (132*s, -630, 117), mat=brass)
            cylinder('Lamp bucket', (132*s, -618, 117), 56, 28, black, front, 4)
            ring('Lamp rim', (132*s, -643, 117), 45, 34, 12, brass, front, 2)
        else:
            reuse(obj, (132*s, -644, 117))
            for dx in (-12, 12):
                pipe('Lens cage', [(132*s+dx, -646, 81), (132*s+dx, -654, 104),
                                   (132*s+dx, -654, 130), (132*s+dx, -646, 153)], 3, iron)
for x in (-56, 56):
    bolt((x, -623, 124), front, 11, iron)
box('Bumper baulk', (0, -661, -69), (424, 95, 98), cross, 8)
box('Forged striking plate', (0, -716, -68), (274, 39, 101), iron, 6)
for s in (-1, 1):
    box('Bumper shoe', (181*s, -663, -70), (74, 102, 109), iron, 6)
    bolt((s*181, -716, -70), front, 15)
    bolt((s*96, -739, -66), front, 19, edge)
    bolt((s*219, -666, -69), across, 14, edge)
box('Recovery clevis', (0, -737, -68), (63, 35, 47), edge, 6)
ring('Tow eye', (0, -756, -103), 34, 22, 16, brass, front, 3, 16)


section('04  •  Chemical battery')
reuse(bpy.data.objects['Rear gearbox housing'], (0, 211, 200), (392, 630, 133), iron)
box('Cell platform', (0, 128, 269), (442, 280, 46), black, 8)
for i in range(3):
    box('Deck slat', (0, -81+i*41, 280), (365, 39, 43), (cross, walnut, cross)[i], 4)
for s in (-1, 1):
    box('Platform shoe', (221*s, 98, 212), (90, 92, 63), iron, 6)
    bolt((268*s, 98, 219), across, 11)
    cylinder('Feed gland', (135*s, -58, 308), 31, 24, iron, bevel=3, n=8)
    cylinder('Feed collar', (135*s, -58, 326), 21, 17, brass, bevel=2)

glass = bpy.data.materials['V3 clear chemical vessel']
glass.diffuse_color = (.63, .89, .91, .16)
gn = glass.node_tree.nodes
gloss = next(n for n in gn if n.type == 'BSDF_PRINCIPLED')
gloss.inputs['Roughness'].default_value = .065
gloss.inputs['Metallic'].default_value = .95
# Clear face with reflective edges. Keep the two original fluid meshes distinct.
facing = gn.new('ShaderNodeLayerWeight')
facing.location = (-600, -360)
mix = next(n for n in gn if n.type == 'MIX_SHADER')
ramp = gn.new('ShaderNodeValToRGB')
ramp.location = (-320, -370)
ramp.color_ramp.elements[0].color = (.026, .026, .026, 1)
ramp.color_ramp.elements[1].color = (.42, .42, .42, 1)
glass.node_tree.links.new(facing.outputs['Facing'], ramp.inputs[0])
glass.node_tree.links.new(ramp.outputs[0], mix.inputs[0])


def cell(s, label, fill, low, high):
    x, y = s*110, 125

    def part(key, z, diameter, height, mat=None):
        obj = bpy.data.objects['V3 ' + label + ' ' + key]
        return reuse(obj, (x, y, z), (diameter, diameter, height), mat)

    part('cast mount', 294, 209, 34, iron)
    part('lower cap', 324, 196, 33, brass)
    part('glass', 436, 171, 209)
    fluid = part('liquid', 332+fill/2, 157, fill)
    fluid.modifiers[0].width = .003
    mat = fluid.active_material
    mat.diffuse_color = color(high)
    nodes = mat.node_tree.nodes
    shader = nodes['Principled BSDF']
    shade = nodes.new('ShaderNodeValToRGB')
    shade.location = (-345, 160)
    a, b = shade.color_ramp.elements
    a.color, b.color = color(low), color(high)
    shade.color_ramp.elements.new(.94).color = color(high)
    vec = nodes.new('ShaderNodeTexCoord')
    vec.location = (-810, 160)
    axes = nodes.new('ShaderNodeSeparateXYZ')
    axes.location = (-567, 160)
    link = mat.node_tree.links.new
    link(vec.outputs['Generated'], axes.inputs[0])
    link(axes.outputs['Z'], shade.inputs[0])
    link(shade.outputs[0], shader.inputs['Base Color'])
    link(shade.outputs[0], shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value = .22
    shader.inputs['Roughness'].default_value = .14
    shader.inputs['Metallic'].default_value = .31
    line = mat.copy()
    line.name = label + ' liquid rim'
    line.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.15
    ring(label + ' meniscus', (x, y, 332+fill), 80, 72, 5, line, bevel=2)
    for z in (344, 529):
        ring(label + ' gasket', (x, y, z), 91, 82, 11, black, bevel=2)
        ring(label + ' compression band', (x, y, z), 93, 87, 7, gold, bevel=1.5)
    part('sealed lid', 548, 202, 32, iron)
    cylinder('Lid boss', (x, y, 565), 80, 16, brass, bevel=3)
    part('terminal insulator', 583, 59, 27, black)
    part('brass terminal', 599, 43, 19, gold)
    for i in range(4):
        angle = pi/4+i*pi/2
        px, py = x+90*cos(angle), y+90*sin(angle)
        cylinder('Tie rod', (px, py, 438), 5, 216, edge, bevel=1, n=10)
        cylinder('Cap nut', (px, py, 568), 9, 12, gold, bevel=1.5, n=6)
    for side in (-1, 1):
        for i in range(5):
            box('Volume graduation', (x, y+86*side, 377+i*29),
                (26 if i % 2 == 0 else 14, 3, 5), cream, .7)
    pipe(label + ' supply lead', [(x, y, 603), (x, 113, 631), (x, 74, 637),
                                  (125*s, -31, 505), (135*s, -57, 407),
                                  (135*s, -58, 330)], 11, black, True)
    cylinder('Cable ferrule', (135*s, -58, 348), 14, 29, brass, bevel=2)
    pipe('Cell outlet', [(x, y+70, 316), (x, 267, 316), (x, 319, 301), (x, 342, 255)],
         16, red, True)
    cylinder('Line union', (x, 259, 316), 23, 24, brass, rear, 2, 8)


cell(-1, 'EXTRACT', 157, '16580A', '88EE11')
cell(1, 'BADWATER', 130, '670605', 'F30F04')

section('05  •  Roll frame and cooling jackets')
# Mortised carry rail. The upper knees pass behind the glass, clear of the leads.
box('Carry rail', (0, 348, 637), (416, 74, 64), cross, 8)
for s in (-1, 1):
    x = s*212
    beam('Roll frame leg', (x, 240, 296), (x, 348, 637), 66, 66, post, 7)
    beam('Knee brace', (x, 247, 308), (x, 284, 412), 79, 81, iron, 6)
    bolt((254*s, 278, 381), across, 12)
    box('Reinforcing strap', (x, 226, 290), (86, 107, 78), iron, 6)
    bolt((258*s, 223, 283), across, 13)
    beam('Shoulder', (x, 312, 523), (x, 347, 636), 80, 80, iron, 6)
    box('Corner socket', (196*s, 348, 637), (121, 93, 82), iron, 7)
    for y in (300, 396):
        bolt((181*s, y, 634), front if y < 348 else rear, 12)
    bolt((259*s, 341, 633), across, 13)
    bolt((254*s, 323, 555), across, 9)
    box('Receiver body', (206*s, 468, 248), (131, 264, 158), iron, 11)
    # Machine three round-ended slots through each cheek. A recessed liner catches shadows.
    panel = box('Vented cheek', (273*s, 465, 252), (41, 242, 165), teal, 0)
    for off in (-54, 0, 54):
        slot = [(14*cos(i*pi/10), 31+14*sin(i*pi/10)) for i in range(11)]
        slot += [(-u, -v) for u, v in slot]
        bore = slab('Vent cutter', (273*s, 465+off, 252), slot, 65, black, rot=across)
        boolean = panel.modifiers.new('Slotted vent', 'BOOLEAN')
        boolean.object, boolean.operation = bore, 'DIFFERENCE'
        bpy.context.view_layer.update()
        with bpy.context.temp_override(object=panel, active_object=panel):
            bpy.ops.object.modifier_apply(modifier=boolean.name)
        bpy.data.objects.remove(bore, do_unlink=True)
    panel.data.materials.append(chip)
    bevel = panel.modifiers.new('Cast fillets', 'BEVEL')
    bevel.width, bevel.segments, bevel.material = .004, 2, 1
    panel.modifiers.new('Panel normals', 'WEIGHTED_NORMAL')
    box('Louver backing', (272*s, 465, 252), (4, 176, 113), black, 1)
    for y in (369, 561):
        for z in (196, 308):
            bolt((295*s, y, z), across, 8, brass)
    box('Rear corner upright', (188*s, 583, 88), (76, 80, 300), post, 6)
    box('Rear shoe', (190*s, 589, -33), (84, 95, 116), iron, 6)


section('06  •  Pressure manifold and tailgate')
box('Instrument coaming', (0, 495, 208), (357, 188, 198), teal, 14)
box('Rear apron', (0, 537, 56), (396, 93, 226), black, 8)
for i in range(3):
    box('Tailgate plank', (0, 595, 22+i*53), (404, 45, 50), (cross, walnut, cross)[i], 4)
for s in (-1, 1):
    x = s*101
    pipe('Delivery line', [(s*110, 340, 255), (s*110, 389, 288), (x, 428, 329),
                           (x, 536, 329), (x, 565, 301), (x, 575, 175)], 16, red, True)
    cylinder('Pipe flange', (x, 470, 329), 24, 19, iron, rear, 2)
    cylinder('Flange clamp', (x, 485, 329), 22, 12, brass, rear, 2)
    cylinder('Gauge body', (x, 591, 262), 61, 43, black, rear, 4)
    for part, y, d, length, mat in [('casing', 615, 107, 24, brass), ('enamel', 628, 87, 5, cream)]:
        obj = next(o for o in original if o.name.startswith('V3 pressure gauge ' + part)
                   and o.location.x*s > 0)
        reuse(obj, (x, y, 262), (d, d, length), mat)
    ring('Gauge bezel', (x, 629, 262), 51, 43, 13, gold, rear)
    for i in range(11):
        a = -pi/4 + i*.15*pi
        pipe('Gauge scale', [(x+r*cos(a), 632, 262+r*sin(a))
                             for r in (27 if i % 2 == 0 else 31, 37)],
             2, red if i < 2 else iron)
    pipe('Gauge needle', [(x-6*s, 635, 257), (x+24*s, 635, 282)], 3, black)
    bolt((x, 636, 262), rear, 6, brass)
    box('Tailgate wrap', (185*s, 624, 107), (64, 32, 262), iron, 5)
    for z in (44, 153):
        bolt((185*s, 642, z), rear, 10)
    cylinder('Marker housing', (207*s, 610, 245), 37, 45, black, rear, 3)
    ring('Marker bezel', (207*s, 635, 245), 33, 25, 16, brass, rear, 2)
    lens = next(o for o in original if o.name.startswith('V3 red rear lamp') and o.location.x*s > 0)
    reuse(lens, (207*s, 643, 245), (48, 48, 18))
    lens.modifiers[0].width = .003
    pipe('Manifold elbow', [(x, 595, 232), (x, 613, 190),
                            (x*.78, 637, 166), (0, 637, 166)], 14, red, True)
    cylinder('Pipe coupling', (s*61, 637, 166), 21, 21, brass, across, 1.5, 8)
    box('Hinge', (124*s, 625, 41), (63, 18, 54), edge)
    cylinder('Hinge pin', (124*s, 642, 27), 10, 78, brass, across)
cylinder('Valve gland', (0, 631, 166), 39, 90, iron, rear, 3, 10)
cylinder('Valve stem', (0, 672, 166), 22, 58, brass, rear)
pipe('Shutoff handwheel', [(67*cos(a*tau/32), 692, 166+67*sin(a*tau/32))
                            for a in range(32)], 11, red, closed=True)
for i in range(5):
    a = tau*i/5
    pipe('Valve spoke', [(0, 692, 166), (67*cos(a), 692, 166+67*sin(a))], 6, red)
bolt((0, 705, 166), rear, 16, gold)
box('Rear timber buffer', (0, 628, -61), (408, 91, 87), cross, 8)
for s in (-1, 1):
    box('Buffer shoe', (177*s, 631, -61), (86, 99, 99), iron, 6)
    bolt((177*s, 683, -61), rear, 16)
    bolt((221*s, 626, -61), across, 13)
box('Hitch', (0, 679, -60), (154, 38, 89), iron, 6)
for s in (-1, 1):
    bolt((s*55, 699, -60), rear, 11)
box('D pin', (0, 707, -53), (53, 38, 31), edge, 5)
ring('Tow shackle', (0, 725, -89), 41, 28, 19, brass, rear, 3, 16)

section('07  •  Radio')
foot = Vector((202, 517, 328))
rake = Quaternion(X, -.22)
axis = rake @ Z
box('Receiver plate', foot, (96, 106, 27), teal, 5)
cylinder('Porcelain foot', foot + 28*Z, 40, 37, black, bevel=4, n=8)
cylinder('Aerial socket', foot + 55*Z, 31, 28, brass, bevel=3)
origin = foot + 62*Z
length = 472
mast = reuse(bpy.data.objects['V2 RC radio antenna mast'], origin + axis*(length/2),
             (19, 19, length), iron, rake)
coil = [origin + rake @ Vector((17*cos(i*tau/14), 17*sin(i*tau/14), 11+i*1.1))
        for i in range(71)]
pipe('Receiver spring', coil, 4.5, brass)
for h in (97, 283, length-30):
    cylinder('Ferrule', origin + axis*h, 13, 14, brass, rake)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.033)
tip = bpy.context.object
tip.name = 'Copper aerial ball'
for collection in list(tip.users_collection):
    collection.objects.unlink(tip)
group.objects.link(tip)
place(tip, origin + axis*length)
tip.data.materials.append(brass)
for poly in tip.data.polygons:
    poly.use_smooth = True


# Use the same light rig, scale and opposite corners for the comparison.
floor = bpy.data.objects['Studio ground']
floor_shader = floor.active_material.node_tree.nodes['Principled BSDF']
floor_shader.inputs['Base Color'].default_value = (.61, .545, .445, 1)
floor_shader.inputs['Roughness'].default_value = .88
floor.location.z = -.007
sky = scene.world.node_tree.nodes['Background']
sky.inputs[0].default_value = (.58, .66, .8, 1)
sky.inputs[1].default_value = .38
studio = bpy.data.collections['Studio Presentation']


def aim(obj, pos, center):
    obj.location = pos
    obj.rotation_euler = (Vector(center) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def softbox(name, pos, power, size, tint, strip=False):
    light = bpy.data.objects.get(name)
    if light is None:
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA'))
        studio.objects.link(light)
    aim(light, pos, (0, 0, .1))
    lamp = light.data
    lamp.energy, lamp.color, lamp.size = power, tint, size
    if strip:
        lamp.shape, lamp.size_y = 'RECTANGLE', 2.2


softbox('Key softbox', (2.1, -3.1, 4.1), 385, 2.5, (1, .84, .68))
softbox('Cool fill', (-3.5, -.6, 2.8), 285, 3.2, (.68, .84, 1))
softbox('Warm rim', (-.2, 2.8, 3.7), 425, 2.2, (1, .76, .52))
softbox('Right strip', (2, 1, .8), 24, .24, (.78, .92, 1), True)
softbox('Left strip', (-1, -1.6, 1.1), 23, .23, (1, .91, .79), True)
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = -.32

front_camera = scene.camera
back_camera = front_camera.copy()
back_camera.data = front_camera.data.copy()
studio.objects.link(back_camera)
scene.frame_start, scene.frame_end = 1, 2
for i, (camera, name, pos, center) in enumerate([
        (front_camera, 'Front', (3.45, -3.64, 2.54), (0, -.014, .21)),
        (back_camera, 'Rear', (-3.38, 3.95, 2.32), (0, -.014, .067))], 1):
    camera.name = name + ' three-quarter'
    aim(camera, pos, center)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 2.005
    scene.timeline_markers.new(name, frame=i).camera = camera
scene.frame_set(1)
scene.camera = front_camera
scene.render.engine = 'CYCLES'
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x = 1800
scene.render.resolution_y = 1500
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = '//../../../verification/rc-car-v4/v4-'

scene['design_version'] = 'V4 — Iron Teeth chemical rover'
scene['source_model'] = source.name
scene['design_notes'] = ('Select frame 1 for the front or frame 2 for the rear. '
                         'The four wheel pivots roll about local X. '
                         'Green extract is on the left and red badwater on the right.')
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = root
root.select_set(True)
bpy.context.view_layer.update()
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        space = area.spaces.active
        space.region_3d.view_perspective = 'CAMERA'
        space.region_3d.view_camera_zoom = 7
        space.overlay.show_overlays = False
        space.shading.type = 'MATERIAL'
        space.shading.use_scene_lights = True
        space.shading.use_scene_world = True

# Leave unused V3 collections out of the new file, including their orphaned meshes.
bpy.data.orphans_purge(do_recursive=True)
target = source.with_name('IronTeethRcCar_V4.blend')
if not globals().get('PREVIEW'):
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
result = {'blend': str(target), 'objects': len(scene.objects), 'parts': len(car.all_objects)}
