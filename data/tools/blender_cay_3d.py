"""Chụp một cây từ 8x8 hướng bán cầu (hemi-octahedral): tấm màu (kèm alpha) và tấm pháp tuyến.

blender -b --factory-startup --python data/tools/blender_cay_3d.py -- <tệp .blend | palm> <tên vật> <thư mục ra> 8 256
Mô hình cây: Poly Haven (CC0). Dừa dựng bằng hàm make_palm.
"""
import random
import bpy,sys,math,os
from mathutils import Vector,Matrix

def make_palm():
    """Dừa: thân cong nhẹ có vòng, 26 tàu lá, mỗi tàu 2x34 lá chét rủ, buồng quả. Tự dựng, không lấy mô hình ngoài."""
    R=random.Random(7); vs=[];fs=[];mi=[];uvc=[]
    def q(a,b,c,d,m): 
        k=len(vs); vs.extend([a,b,c,d]); fs.append((k,k+1,k+2,k+3)); mi.append(m)
    H=8.0
    bend=lambda z:Vector((0.55*(z/H)**2,0.15*math.sin(z/H*2),z))
    S=10; Z=46
    for i in range(Z):
        z0=i/Z*H;z1=(i+1)/Z*H
        r=lambda z,k:(0.21-0.10*min(z/H*1.4,1)+0.16*math.exp(-z*2.2))*(1.0 if k else 1.09)
        for s in range(S):
            a0=s/S*math.tau;a1=(s+1)/S*math.tau
            P=lambda a,z,rr:bend(z)+Vector((math.cos(a)*rr,math.sin(a)*rr,0))
            q(P(a0,z0,r(z0,0)),P(a1,z0,r(z0,0)),P(a1,z1,r(z1,1)),P(a0,z1,r(z1,1)),0)
    top=bend(H)
    for f in range(26):
        az=f*2.39996+R.uniform(-.15,.15); el=1.25-1.65*(f/26)+R.uniform(-.08,.08); L=R.uniform(3.1,3.9)
        old=f>22
        pts=[];p=top.copy();e=el;n=30
        for i in range(n+1):
            pts.append((p.copy(),e)); e-=(0.030+0.052*(i/n))*1.15
            p=p+Vector((math.cos(az)*math.cos(e),math.sin(az)*math.cos(e),math.sin(e)))*(L/n)
        side=Vector((-math.sin(az),math.cos(az),0))
        for i in range(n):
            a,b=pts[i][0],pts[i+1][0]; w=0.045*(1-i/n)+0.008
            q(a-side*w,a+side*w,b+side*w,b-side*w,3 if old else 2)
            if i<3: continue
            t=i/n; ll=1.0*math.sin(math.pi*min(t*1.02+0.10,1))**0.7+0.12
            fwd=(b-a).normalized(); up=fwd.cross(side)*-1 if fwd.cross(side).z<0 else fwd.cross(side)
            for sg in(-1,1):
                for sub in(0,.5):
                    o=a.lerp(b,sub); lw=0.034
                    d=(side*sg*0.86+fwd*0.52+up*0.12).normalized()
                    q0=o;q1=o+d*ll*0.5+Vector((0,0,-0.05*ll));q2=q1+(d+Vector((0,0,-0.75+R.uniform(-.2,.2)))).normalized()*ll*0.5
                    wv=fwd*lw
                    m=3 if old else 1
                    q(q0-wv,q0+wv,q1+wv,q1-wv,m); q(q1-wv,q1+wv,q2+wv*.15,q2-wv*.15,m)
    for k in range(9):
        c=top+Vector((math.cos(k*2.4)*.27,math.sin(k*2.4)*.27,-.28-.1*(k%3)))
        for i in range(6):
            for j in range(8):
                P=lambda i,j:c+Vector((math.sin(i/6*math.pi)*math.cos(j/8*math.tau)*.14,math.sin(i/6*math.pi)*math.sin(j/8*math.tau)*.14,math.cos(i/6*math.pi)*.18))
                q(P(i,j),P(i+1,j),P(i+1,j+1),P(i,j+1),4)
    me=bpy.data.meshes.new('palm'); me.from_pydata([tuple(v) for v in vs],[],fs)
    cols=[(.23,.18,.13),(.115,.20,.035),(.24,.27,.08),(.30,.20,.08),(.16,.21,.04)]
    for i,c in enumerate(cols):
        m=bpy.data.materials.new(f'p{i}'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.6
        no=m.node_tree.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=3 if i else 9
        rp=m.node_tree.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color=(*[x*.6 for x in c],1); rp.color_ramp.elements[1].color=(*[min(x*1.5,1) for x in c],1)
        rp.color_ramp.elements[0].position=.3; rp.color_ramp.elements[1].position=.7
        m.node_tree.links.new(no.outputs[0],rp.inputs[0]); m.node_tree.links.new(rp.outputs[0],b.inputs['Base Color']); me.materials.append(m)
    me.polygons.foreach_set('material_index',mi); me.update()
    o=bpy.data.objects.new('palm',me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); return o


a=sys.argv[sys.argv.index('--')+1:]
src,objname,out=a[0],a[1],a[2]; N=int(a[3]) if len(a)>3 else 8; PX=int(a[4]) if len(a)>4 else 256
if src=='palm':
    bpy.ops.wm.read_factory_settings(use_empty=True); ob=make_palm()
else:
    bpy.ops.wm.open_mainfile(filepath=src,use_scripts=False); ob=bpy.data.objects[objname]
sc=bpy.data.scenes.new('b')
cp=ob.copy(); cp.hide_render=False; cp.hide_viewport=False; sc.collection.objects.link(cp)
cp.parent=None; cp.matrix_world=Matrix.Identity(4) if src!='palm' else cp.matrix_world
bb=[Vector(c) for c in ob.bound_box]
lo=Vector([min(c[i] for c in bb) for i in range(3)]); hi=Vector([max(c[i] for c in bb) for i in range(3)])
ctr=(lo+hi)/2; rad=max((hi-lo).length/2*0.93,(hi.z-lo.z)/2*1.02)
sc.render.engine='CYCLES'
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices()
for d in pr.devices: d.use=d.type=='OPTIX'
sc.cycles.device='GPU'; sc.cycles.samples=24; sc.cycles.use_denoising=False; sc.render.use_persistent_data=True
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=PX; sc.render.resolution_percentage=100
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
sc.cycles.transparent_max_bounces=24; sc.cycles.max_bounces=3
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=2*rad; cam.data.clip_end=100
# Màu nền: albedo nhân che khuất môi trường, để tán có chiều sâu mà vẫn chiếu sáng lại được.
bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(1,1,1,1); bg.inputs[1].default_value=1.0
def shots(tag):
    for j in range(N):
        for i in range(N):
            u=i/(N-1)*2-1; v=j/(N-1)*2-1
            x=(u+v)/2; y=(u-v)/2; z=1-abs(x)-abs(y)
            d=Vector((x,y,max(z,0.0))).normalized()
            up=Vector((0,0,1)) if d.z<0.999 else Vector((0,1,0))
            r=up.cross(d).normalized(); t=d.cross(r)
            m=Matrix((r,t,d)).transposed().to_4x4(); m.translation=ctr+d*(rad*3); cam.matrix_world=m
            sc.render.filepath=f'{out}/{tag}_{j}_{i}.png'
            bpy.ops.render.render(write_still=True,scene=sc.name)
os.makedirs(out,exist_ok=True)
shots('c')
# Pháp tuyến thế giới: thay chất liệu bằng phát sáng theo pháp tuyến, giữ alpha của lá.
for m in {s.material for s in cp.material_slots if s.material}:
    m.use_nodes=True; nt=m.node_tree
    o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    g=nt.nodes.new('ShaderNodeNewGeometry'); ma=nt.nodes.new('ShaderNodeVectorMath'); ma.operation='MULTIPLY_ADD'
    ma.inputs[1].default_value=(.5,.5,.5); ma.inputs[2].default_value=(.5,.5,.5)
    e=nt.nodes.new('ShaderNodeEmission'); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(g.outputs['Normal'],ma.inputs[0]); nt.links.new(ma.outputs[0],e.inputs[0])
    nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(e.outputs[0],mx.inputs[2]); mx.inputs[0].default_value=1
    if bs and bs.inputs['Alpha'].is_linked: nt.links.new(bs.inputs['Alpha'].links[0].from_socket,mx.inputs[0])
    nt.links.new(mx.outputs[0],o.inputs['Surface'])
bg.inputs[1].default_value=0
sc.view_settings.view_transform='Raw'; sc.cycles.samples=12
shots('n')
print('DONE',out,'rad',round(rad,3),'ctrz',round(ctr.z,3),'ctr',[round(c,3) for c in ctr],'h',round(hi.z,3))
