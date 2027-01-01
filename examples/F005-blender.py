import bpy, math, random
from mathutils import Vector

def build():
    random.seed(17)
    s=bpy.context.scene
    w=bpy.data.worlds.new('Factory daylight')
    s.world=w
    w.use_nodes=True
    w.node_tree.nodes.get('Background').inputs[0].default_value=(.32,.41,.54,1)
    w.node_tree.nodes.get('Background').inputs[1].default_value=.32

    def mat(name,c,r=.4,m=0,grain=0):
        a=bpy.data.materials.new(name)
        a.use_nodes=True
        n=a.node_tree.nodes
        p=n.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(*c,1)
        p.inputs['Roughness'].default_value=r
        p.inputs['Metallic'].default_value=m
        if grain:
            l=a.node_tree.links.new
            t=n.new('ShaderNodeTexNoise')
            t.inputs['Scale'].default_value=grain
            t.inputs['Detail'].default_value=3
            l(n.new('ShaderNodeTexCoord').outputs['Object'],t.inputs['Vector'])
            ramp=n.new('ShaderNodeValToRGB')
            for e,k in zip(ramp.color_ramp.elements,(.66,1.24)):
                e.color=(*(v*k for v in c),1)
            l(t.outputs['Fac'],ramp.inputs[0])
            l(ramp.outputs[0],p.inputs['Base Color'])
            b=n.new('ShaderNodeBump')
            b.inputs['Strength'].default_value=.23
            b.inputs['Distance'].default_value=.0012
            l(t.outputs['Fac'],b.inputs['Height'])
            l(b.outputs[0],p.inputs['Normal'])
        return a

    steel=mat('Brushed stainless',(.44,.51,.57),.27,.83)
    chrome=mat('Piston chrome',(.61,.68,.74),.16,.95)
    dark=mat('Anodized graphite',(.038,.056,.075),.32,.63)
    paint=mat('Powder coated enamel',(.14,.225,.285),.33,.42)
    yellow=mat('Safety ochre',(.95,.38,.024),.29,.32)
    rubber=mat('Nitrile',(.012,.019,.023),.52)
    belt=mat('Woven conveyor',(.035,.067,.076),.63,0,390)
    kraft=mat('Kraft liner',(.56,.295,.122),.74,0,175)
    tape=mat('Packing tape',(.48,.246,.086),.29)
    ink=mat('Flexographic ink',(.049,.032,.021),.73)
    blue=mat('Pneumatic tubing',(.012,.29,.55),.26)
    brass=mat('Brass',(.62,.36,.105),.27,.78)
    floor=mat('Concrete',(.19,.215,.23),.81,0,13)

    def group(name,loc=(0,0,0)):
        o=bpy.data.objects.new(name,None)
        s.collection.objects.link(o)
        o.location=loc
        return o

    def finish(o,a,parent,b):
        o.parent=parent
        o.data.materials.append(a)
        if b:
            v=o.modifiers.new('Edge radius','BEVEL')
            v.width=b
            v.segments=3
            v.harden_normals=True
            o.modifiers.new('Face normals','WEIGHTED_NORMAL')
        return o

    def box(x,y,z,X,Y,Z,a,parent=None,b=.004):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
        o=bpy.context.object
        o.dimensions=(X,Y,Z)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        return finish(o,a,parent,b)

    def cyl(x,y,z,r,h,a,parent=None,axis='Z',b=.002,N=48):
        rot={'Z':(0,0,0),'Y':(math.pi/2,0,0),'X':(0,math.pi/2,0)}[axis]
        bpy.ops.mesh.primitive_cylinder_add(vertices=N,radius=r,depth=h,location=(x,y,z),rotation=rot)
        o=bpy.context.object
        for p in o.data.polygons:
            p.use_smooth=len(p.vertices)==4
        return finish(o,a,parent,b)

    def hose(points,parent):
        c=bpy.data.curves.new('Air line','CURVE')
        c.dimensions='3D'
        c.bevel_depth=.009
        c.bevel_resolution=4
        sp=c.splines.new('BEZIER')
        sp.bezier_points.add(len(points)-1)
        for p,co in zip(sp.bezier_points,points):
            p.co=co
            p.handle_left_type=p.handle_right_type='AUTO'
        o=bpy.data.objects.new('Vacuum hose',c)
        s.collection.objects.link(o)
        o.parent=parent
        c.materials.append(blue)

    box(0,0,-.065,30,30,.13,floor)
    box(0,4,2.5,18,.2,5,paint)
    for i in range(-6,7):
        box(i,3.84,2.4,.085,.15,4.8,dark)
        for z in (1.1,2.65):
            box(i+.5,3.87,z,.91,.035,1.44,steel)
    for x in (-.69,.69):
        for u in (-1,1):
            for v in (-1,1):
                y=v*(.46 if x<0 else 1.65)
                box(x+u*.43,y,.31,.095,.095,.57,paint)
                cyl(x+u*.43,y,.025,.078,.05,dark)
        box(x,0,.55,.97,1.05 if x<0 else 3.7,.12,dark)
    for i in range(12):
        cyl(-.69+(i-5.5)*.085,0,.68,.04,.98,steel,None,'Y')
    for j in (-1,1):
        box(-.69,j*.52,.636,1.065,.055,.145,paint)
        for i in range(12):
            cyl(-.69+(i-5.5)*.085,j*.551,.68,.013,.009,chrome,None,'Y',.001,6)
        box(.69+j*.495,0,.625,.075,4.8,.16,steel)
        box(.69+j*.495,0,.692,.078,4.8,.014,dark)
        for i in range(-6,7):
            cyl(.69+j*.535,i*.36,.632,.014,.01,dark,None,'X',.001,6)
    box(.69,0,.675,.91,4.8,.09,belt,b=.009)
    run=group('Belt travel')
    for i in range(-4,6):
        box(.69,i*.48,.72015,.9,.004,.0003,rubber,run,0)

    parcel=group('Sealed carton')
    box(0,0,.257,.78,.60,.514,kraft,parcel,.006)
    for j in (-1,1):
        box(0,j*.1505,.517,.778,.298,.006,kraft,parcel,.0014)
        box(j*.3899,0,.464,.001,.077,.109,tape,parcel,.0004)
    box(0,0,.52045,.779,.077,.0009,tape,parcel,.0003)
    box(0,0,.521,.778,.0016,.0002,ink,parcel,0)
    def printmark(x,z,X,Z):
        return box(x,-.30025,z,X,.0005,Z,ink,parcel,0)
    for x in (-.308,-.247):
        printmark(x,.159,.011,.085)
        for i in range(12):
            printmark(x,.2+i*.0025,.046-i*.0036,.0025)
    printmark(-.2775,.109,.119,.006)
    x=.145
    for i in range(43):
        d=random.choice((.001,.002,.0035))
        printmark(x+d/2,.137,d,.078 if i%7 else .089)
        x+=d+random.choice((.0015,.003))
    for j in (-1,1):
        box(j*1.46,.395,1.19,.14,.18,2.38,paint)
        box(j*1.46,.395,.035,.27,.31,.07,dark)
    box(0,.395,2.405,3.1,.27,.255,paint)
    for z in (2.33,2.48):
        box(0,.244,z,3,.032,.04,chrome)
    carriage=group('Linear carriage')
    box(0,.021,2.403,.47,.413,.548,yellow,carriage,.025)
    box(0,-.19,2.41,.36,.017,.393,dark,carriage,.012)
    for j in (-1,1):
        for z in (2.25,2.57):
            cyl(j*.145,-.205,z,.016,.014,steel,carriage,'Y',.002,6)
    head=group('Vacuum tooling')
    box(0,0,.163,.61,.415,.044,steel,head,.009)
    box(0,0,.194,.35,.19,.018,dark,head)
    cyl(0,0,.598,.057,.79,chrome,head)
    cyl(0,0,2.104,.086,.05,dark,carriage)
    for j in (-1,1):
        cyl(j*.16,0,.586,.019,.766,steel,head)
        cyl(j*.16,0,2.11,.036,.038,steel,carriage)
        for k in (-1,1):
            x,y=j*.222,k*.139
            cyl(x,y,.105,.026,.072,chrome,head)
            cyl(x,y,.132,.041,.018,dark,head)
            for i in range(3):
                for q in range(2):
                    r=.071-i*.006
                    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=r if not q else r-.018,radius2=r-.018 if not q else r,depth=.012,location=(x,y,.006+.024*i+.012*q))
                    o=bpy.context.object
                    for p in o.data.polygons:
                        p.use_smooth=len(p.vertices)==4
                    finish(o,rubber,head,.001)
            cyl(x,y,.196,.024,.022,brass,head,'Z',.001,6)
            cyl(x,y,.217,.015,.02,dark,head)
            hose([(x,y,.227),(x,y,.29),(j*.135,y,.32),(j*.063,k*.07,.265),(j*.063,k*.07,.203)],head)
            cyl(j*.278,k*.18,.19,.01,.01,dark,head,'Z',.001,6)

    def key(o,f,x,y,z):
        o.location=(x,y,z)
        o.keyframe_insert(data_path='location',frame=f)
    for f,x,h in [(1,-.69,.31),(22,-.69,0),(28,-.69,0),(43,-.69,.41),(71,.69,.41),(87,.69,0),(93,.69,0),(110,.69,.33),(120,.69,.33)]:
        key(carriage,f,x,0,0)
        key(head,f,x,0,1.24+h)
        key(parcel,f,x,0,.72+(h if 28<=f<=87 else 0))
    for f,y in [(93,0),(110,-.39),(120,-.68)]:
        key(parcel,f,.69,y,.72)
        key(run,f,0,y,0)

    def aim(o,target):
        o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    for loc,power,size,color in [((-3,-3,5),680,3.4,(1,.84,.68)),((2,2,4),850,2.8,(.74,.87,1)),((3,-3,2.8),260,2.5,(.85,.93,1))]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        a=bpy.context.object
        a.data.energy=power
        a.data.shape='DISK'
        a.data.size=size
        a.data.color=color
        aim(a,(0,0,1))
    bpy.ops.object.camera_add(location=(2.35,-6.3,3.42))
    cam=bpy.context.object
    s.camera=cam
    cam.data.lens=49
    aim(cam,(0,0,1.29))
    s.frame_set(1)
