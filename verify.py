"""Read-only contract for the original Blender file and a rebaked edit.
Run from Blender 4.5 with --python-exit-code 1 --python verify.py -- source|answer
The verifier has no file-writing or baking path.
"""
import bpy,math,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
import numpy as np
def geometry(obj):
    mesh=obj.data
    v=np.empty(3*len(mesh.vertices),dtype='f')
    mesh.vertices.foreach_get('co',v)
    v=v.astype('d').reshape((-1,3)); M=np.array(obj.matrix_world)
    v=v@M[:3,:3].T+M[:3,3]
    mesh.calc_loop_triangles()
    faces=np.zeros(3*len(mesh.loop_triangles),dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',faces)
    return v,faces.reshape((-1,3))

def flux(points,faces,levels=(-.03,.110,.149)):
    """Integrate max(z-h,0) * n.z dA. Exactly clip mixed-sign faces by similarity."""
    pts=points[faces];a,b,c=(pts[:,i] for i in range(3))
    ab=b-a;ac=c-a
    signed=(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])*.5
    order=np.sort(pts[:,:,2],axis=1).T
    out=[]
    for h in levels:
        p,q,r=order-h
        mean=(p+q+r)/3
        mean[r<=0]=0
        m=(q<=0)&(r>0)
        mean[m]=r[m]**3/((r[m]-q[m])*(r[m]-p[m]))/3
        m=(p<0)&(q>0)
        mean[m]-=p[m]**3/((p[m]-q[m])*(p[m]-r[m]))/3
        out.append(float((signed*mean).sum()*1e6))
    return out
def sample(obj,x=.061):
    points,faces=geometry(obj)
    if len(points)<10:return dict(n=len(points),total=0)
    total,above,high=flux(points,faces)
    lower=points[points[:,2]<.110]
    flight=points[(points[:,2]>=.110)&(points[:,2]<.149)]
    cast=lambda a:round(float(a),2)
    return dict(n=len(points),total=cast(total),low=cast(total-above),mid=cast(above-high),upper=cast(high),
        min_z=cast(points[:,2].min()*1e3),max_z=cast(points[:,2].max()*1e3),
        mid_x=[cast(j*1000)for j in np.quantile(flight[:,0],[0,.5,1])]if len(flight)else [],
        lower_radius=cast(np.max(np.hypot(lower[:,0]-x,lower[:,1]))*1000) if len(lower)else 0)


def require(test,why):
    if not test:raise ValueError(why)
def near(a,b,eps=.00001):return abs(a-b)<eps
def same(x,y):return len(x)==len(y) and all(near(a,b) for a,b in zip(x,y))
def mm(x):return round(float(x)*1000.,4)
def component(obj):
    return (obj.name, obj.parent.name if obj.parent else '', obj.type,
        tuple(mm(x) for row in obj.matrix_basis for x in row),
        [m.name for m in getattr(obj.data,'materials',[])],
        [(m.name,m.type,m.show_viewport,m.show_render) for m in obj.modifiers],
        obj.hide_render,obj.hide_viewport)
def profile(obj):
    verts=obj.data.vertices
    return hashlib.sha256(json.dumps(
        [[round(x*1e6) for x in v.co] for v in verts]+
        [list(f.vertices) for f in obj.data.polygons],
        separators=(',',':')).encode('utf8')).hexdigest()
def domain_files(ds):
    base=Path(bpy.data.filepath).resolve().parent
    require(ds.cache_directory.rstrip('/\\')=='//cache','relative cache')
    folder=Path(bpy.path.abspath(ds.cache_directory)).resolve()
    require(folder==base/'cache' and folder.is_dir(),'cache location')
    for fmt in ('mesh/fluid_mesh_%04d.bobj.gz','data/fluid_data_%04d.vdb','config/config_%04d.uni'):
        for i in range(1,73):
            loc=folder/(fmt%i)
            require(loc.resolve()==loc and loc.is_file() and loc.stat().st_size>80,'cache incomplete '+(fmt%i))
def layout(s):
    rows=sorted(component(o) for o in s.objects)
    return hashlib.sha256(json.dumps(rows,separators=(',',':')).encode('utf8')).hexdigest()
def rim_points(cup):
    # Identify the outer of the two loops at the highest original local Z.
    points=[v.co.copy() for v in cup.data.vertices]
    h=max(v.z for v in points)
    both=[v for v in points if near(v.z,h)]
    r=max(math.hypot(v.x,v.y) for v in both)
    loop=[v for v in both if near(math.hypot(v.x,v.y),r)]
    require(len(loop)==72 and near(h,.064) and near(r,.065),'rim')
    return loop
def eligible(c,deg):
    from mathutils import Matrix
    return min(226+(Matrix.Rotation(math.radians(deg),3,'Y')@point).z*1000 for point in c)>=267.5
def check_structure(s):
    s.frame_set(1)
    bpy.context.view_layer.update()
    require(s.render.fps==24 and near(s.render.fps_base,1.) and s.frame_start==1 and s.frame_end==72 and s.frame_step==1,'timing')
    require(s.use_gravity and same(s.gravity,(0,0,-9.81)) and near(s.unit_settings.scale_length,1),'gravity and scale')
    require(not bpy.data.libraries and not [i for i in bpy.data.images if i.source in ('FILE','MOVIE','SEQUENCE') and i.filepath],'links')
    require(len(s.objects)==194 and len(bpy.data.materials)==12 and len([o for o in s.objects if o.type=='CAMERA'])==5,'assembly')
    pivot,cup,bowl,seed,d=[s.objects[a] for a in ['01  /  Tilt','02  /  Pitcher','03  /  Basin','04  /  Initial fill','DC  /  Liquid']]
    require(cup.parent==pivot and pivot.parent is None and same(pivot.location,(-.038,0,.226)) and same(bowl.location,(.061,0,.003)),'placement')
    for o in (cup,bowl,d):
        require(o.visible_get() and not o.hide_render and o.visible_camera and all(m.show_render and m.show_viewport for m in o.modifiers),'visibility '+o.name)
    for o in (cup,bowl,d,seed):
        require(not o.constraints and not o.animation_data and not o.data.animation_data and not o.data.shape_keys,'extra motion '+o.name)
    require(seed.hide_render,'seed should stay out of render')
    require(all(not o.animation_data for o in s.objects if o!=pivot),'extra animation')
    require(not pivot.animation_data.drivers and not pivot.animation_data.nla_tracks,'pivot drivers')
    require(len(pivot.constraints)==1,'pivot constraint')
    q=pivot.constraints[0]
    require(q.name=='Pour limit' and q.type=='LIMIT_ROTATION' and q.use_limit_y and not q.use_limit_x and not q.use_limit_z and q.owner_space=='WORLD' and near(q.min_y,0.) and near(q.influence,1)and not q.mute,'limit settings')
    drive,=pivot.animation_data.action.fcurves
    require(drive.data_path=='rotation_euler' and drive.array_index==1 and len(drive.keyframe_points)==6 and not drive.modifiers and not drive.mute,'animation')
    for k,(fr,deg) in zip(drive.keyframe_points,[(1,0),(6,0),(41,86),(48,86),(69,0),(72,0)]):
        require(near(k.co.x,fr) and near(math.degrees(k.co.y),deg,.001)and k.interpolation=='BEZIER' and k.handle_left_type==k.handle_right_type=='AUTO_CLAMPED','keys')
    for o,sub in ((cup,3),(bowl,0)):
        m=o.modifiers[0]
        require(m.type=='FLUID' and m.fluid_type=='EFFECTOR','collider')
        z=m.effector_settings
        require(z.use_effector and z.effector_type=='COLLISION' and z.subframes==sub and near(z.surface_distance,.6),'contact settings')
    sm,=seed.modifiers
    require(sm.fluid_type=='FLOW' and sm.show_viewport and sm.show_render,'seed')
    f=sm.flow_settings
    require(f.flow_type=='LIQUID' and f.flow_behavior=='GEOMETRY' and f.flow_source=='MESH' and near(f.surface_distance,0),'finite fill')
    dm,pm=d.modifiers
    require(pm.type=='PARTICLE_SYSTEM','FLIP particles')
    require(dm.fluid_type=='DOMAIN','domain')
    ds=dm.domain_settings
    require(ds.domain_type=='LIQUID' and ds.simulation_method=='FLIP' and ds.use_mesh and ds.resolution_max==82 and ds.mesh_scale==2 and ds.mesh_generator=='IMPROVED','resolution or method')
    require(near(ds.particle_radius,EXPECTED_RADIUS) and ds.particle_number==2 and near(ds.mesh_particle_radius,1.60) and near(ds.time_scale,.67) and near(ds.flip_ratio,.72),'liquid settings')
    require(ds.cache_type=='ALL' and ds.cache_frame_start==1 and ds.cache_frame_end==72 and ds.has_cache_baked_data and ds.has_cache_baked_mesh,'bake missing')
    require([profile(o) for o in (cup,bowl,seed,d)]==EXPECTED_CAGES,'control meshes')
    require(layout(s)==EXPECTED_LAYOUT,'assembly transforms or stacks')
    domain_files(ds)
    return pivot,cup,d,drive,q
EXPECTED_RADIUS=0.7599999904632568
EXPECTED_CAGES=["d0f857a03580f19e92020f950f5d435d62141c5bccba7f8821da434ffdb9745d","591939606c67bf761bded5086880ad6997e127e3f1b0da452e2747b238e56cab","f862df5afbbd1b53708dbb76f8fbd52aa74ed0a15c52aea2e9b3f0bc57742472","58bc6fea855261d5662948468bbc6296a05af2c2fb14e4a0e220d092ac303c61"]
EXPECTED_LAYOUT="cb6df72bd68b0bc98ecf5cf0161f48b7eb8603c6b59309d31c61195fa2df941a"

def evaluate(mode):
    require(mode in ('source','answer'),'Use -- source or -- answer')
    s=bpy.context.scene
    p,cup,d,drive,limit=check_structure(s)
    rim=rim_points(cup)
    allowed=[i for i in range(87) if eligible(rim,i)]
    expected=86 if mode=='source' else max(allowed)
    require(near(math.degrees(limit.max_y),expected,.002),'maximum safe integer' if mode=='answer' else 'original limit')
    g=bpy.context.evaluated_depsgraph_get()
    samples=[];lips=[];angles=[]
    for frame in range(1,73):
        s.frame_set(frame)
        g.update()
        matrix=cup.evaluated_get(g).matrix_world
        axis=matrix.to_3x3() @ Vector((0,0,1))
        a=math.degrees(math.atan2(axis.x,axis.z))
        require(abs(a-min(math.degrees(drive.evaluate(frame)),expected))<.002 and abs(axis.y)<.0001,'evaluated rotation at '+str(frame))
        lip=min((matrix@v).z for v in rim)*1000.
        data=sample(d.evaluated_get(g))
        require(data['n']>=1100 and 68<data['total']<900,'liquid missing or implausible at '+str(frame))
        require(data['min_z']>19 and data['lower_radius']<90,'outside basin at '+str(frame))
        samples.append(data);lips.append(lip);angles.append(a)
    require(near(max(angles),expected,.002),'peak tilt')
    start,end=samples[0],samples[-1]
    require(260<start['total']<390 and start['min_z']>172 and start['max_z']<264,'initial fill')
    require(len(set(v['n'] for v in samples))>=26,'surface is static')
    flowcount=sum(x['mid']>6 and x['low']>3 and x['upper']>6 for x in samples)
    if mode=='source':
        require(min(x['min_z'] for x in samples[:28])>148,'early discharge')
        require(flowcount>=8 and sum(x['mid']>9 for x in samples[38:50])>=5,'no sustained transfer')
        require(end['low']/end['total']>.65 and end['low']>135 and end['mid']<4,'final basin fill')
    else:
        require(min(lips)>=267.49 and min(lips)<269,'lip clearance')
        require(all(x['min_z']>145 and abs(x['low'])<.1 and abs(x['mid'])<.1 for x in samples),'old cache or spill')
        require(end['upper']>78,'empty pitcher')
    print('DECANT PASS',json.dumps(dict(mode=mode,peak_deg=round(max(angles),3),lowest_lip_mm=round(min(lips),3),frames=len(samples),
       min_surface_z_mm=min(x['min_z'] for x in samples),max_basin_radius_mm=max(x['lower_radius']for x in samples),
       sustained_frames=flowcount,first_lower=next((i+1 for i,x in enumerate(samples)if x['low']>1),None),
       start_proxy=start['total'],end_proxy=end['total'],end_below_fraction=round(end['low']/end['total'],5),
       end_upper_proxy=end['upper'],distinct_counts=len(set(v['n'] for v in samples))),sort_keys=True))
    return samples
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    require(len(args)==1,'Specify source or answer')
    evaluate(args[0])
