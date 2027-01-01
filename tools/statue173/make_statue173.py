# Builds models/statue173.glb from SCP – Containment Breach's GFX/npcs/173_2.b3d (CC BY-SA 3.0).
# Run in Blender's Python (bpy), not on the work laptop:
#   python3 make_statue173.py <path>/173_2.b3d <path>/173texture.jpg statue173.glb 1.0
# b3d.py (same folder) only reads the model data; it runs nothing from the SCP files.
import bpy,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import b3d
src,tex,out,H=sys.argv[-4],sys.argv[-3],sys.argv[-2],float(sys.argv[-1])
d=b3d.parse(src)
def find(n):
    if n['mesh']: return n
    for k in n['kids']:
        r=find(k)
        if r: return r
m=find(d['root'])['mesh']
bpy.ops.wm.read_factory_settings(use_empty=True)
ys=[v[1] for v in m['v']]; y0=min(ys); s=H/(max(ys)-y0)
verts=[(v[0]*s, v[2]*s, (v[1]-y0)*s) for v in m['v']]   # b3d LH Y-up -> Blender RH Z-up
faces=[(t[0],t[2],t[1]) for _,ts in m['tris'] for t in ts]  # flip winding for handedness
me=bpy.data.meshes.new('Statue'); me.from_pydata(verts,[],faces); me.update()
uvl=me.uv_layers.new(name='UV')
for p in me.polygons:
    for li in p.loop_indices:
        u,v=m['uv'][me.loops[li].vertex_index][:2]; uvl.data[li].uv=(u,1-v)
if m['n']:
    me.normals_split_custom_set_from_vertices([(n[0],n[2],n[1]) for n in m['n']])
for p in me.polygons: p.use_smooth=True
ob=bpy.data.objects.new('Statue',me); bpy.context.scene.collection.objects.link(ob)
mat=bpy.data.materials.new('StatueMat'); mat.use_nodes=True; nt=mat.node_tree; bs=nt.nodes['Principled BSDF']
img=bpy.data.images.load(tex); img.scale(512,512)
ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=img; nt.links.new(ti.outputs['Color'],bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value=0.9
me.materials.append(mat)
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_image_format='JPEG',export_jpeg_quality=78)
print('RESULT tris',len(faces),'bytes',os.path.getsize(out),'scale',s)
