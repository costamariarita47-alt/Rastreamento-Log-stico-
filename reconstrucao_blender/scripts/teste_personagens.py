import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from core import Ctx, Painter
from personagem import Personagem
import movimentos as mv
ctx = Ctx('TESTE', 1, bg='#2b2320')
p = Painter(ctx, 'Cenarios')
p.rect('chao', -4.5, -8, 4.5, -4, '#3a2f2a', 5)
avo = Personagem(ctx, 'avo', x=-3.2, ground=-4, scale=0.55, top='#d9c9a8', pants='#5a4030', hair='branco', hair_color='#f2f2f2',
                 glasses=True, mustache='#f4f4f4', extras=('botoes',))
lia = Personagem(ctx, 'lia', x=-1.6, ground=-4, scale=0.5, top='#e8798a', pants='#2f3a55', shoe='#e8e2d8', hair='rabo', hair_color='#6b3f26')
sold = Personagem(ctx, 'sold', x=0.0, ground=-4, scale=0.55, top='#5d6040', pants='#4f5236', hat='capacete', hat_color='#5a5c3e', extras=('cinto','mochila'), coat=True)
min_ = Personagem(ctx, 'min', x=1.6, ground=-4, scale=0.55, top='#6c7480', pants='#5a626e', hat='mineiro', hat_color='#8a7a3a', extras=('listras',))
pol = Personagem(ctx, 'pol', x=3.1, ground=-4, scale=0.55, flip=True, top='#23283a', pants='#1c2030', hat='policia', hat_color='#1d2232', coat=True, extras=('botoes','cinto'))
hel = Personagem(ctx, 'hel', x=-2.4, ground=1.5, scale=0.5, top='#6a4a3a', dress=True, hat='lenco', hat_color='#7a2e3a')
jov = Personagem(ctx, 'jov', x=0.0, ground=1.5, scale=0.55, top='#6b4a2e', coat=True, hat='boina', hat_color='#3d3f44', hair_color='#5a3b25')
cha = Personagem(ctx, 'cha', x=2.4, ground=1.5, scale=0.55, top='#4a3f35', coat=True, hat='chapeu', hat_color='#2e2a28')
avo.pose(1, mv.add(mv.sit(), dict(z=mv.seat_z(0.9))))
avo.expr([(1,'triste')])
lia.pose(1, mv.walk(0.2)); lia.expr([(1,'alegre')])
sold.pose(1, mv.run(0.25)); sold.expr([(1,'preocupado')])
min_.pose(1, mv.walk(0.6)); min_.expr([(1,'cansado')])
pol.pose(1, mv.walk(0.1)); pol.expr([(1,'bravo')])
hel.pose(1, mv.stand()); hel.expr([(1,'reflexivo')])
jov.pose(1, mv.kneel()); jov.expr([(1,'dor')])
cha.pose(1, mv.walk(0.85)); cha.expr([(1,'surpreso')])
for c in (avo,lia,sold,min_,pol,hel,jov,cha): c.bake_expr(1,1,blinks=False)
ctx.finish()
sc = ctx.scene
bpy.context.window.scene = sc if bpy.context.window else None
sc.render.resolution_percentage = 100
sc.render.filepath = sys.argv[-1]
t=time.time(); bpy.ops.render.render(write_still=True, scene=sc.name); print('TEMPO', time.time()-t)
