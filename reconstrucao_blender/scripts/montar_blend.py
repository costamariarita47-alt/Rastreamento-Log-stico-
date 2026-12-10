"""Gera projeto_reconstrucao.blend com TODOS os planos (uma cena Blender por plano) e uma cena
"MONTAGEM_FINAL" com o Video Sequencer: faixas de cena na ordem do roteiro + clarões e fades.

Uso: blender -b --factory-startup -P montar_blend.py -- <saida.blend>
"""
import sys
import os
import importlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from roteiro import SHOTS, TOTAL  # noqa: E402
from roteiro import white, black  # noqa: E402  (mesmas curvas da montagem por imagens)
import cenarios  # noqa: E402
cenarios.POST_VIGNETTE = False   # no .blend a vinheta fica dentro de cada cena

out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(HERE, '..', 'projeto_reconstrucao.blend')
scenes = {}
for sid, g0, g1, mod, fn in SHOTS:
    m = importlib.import_module(mod)
    ctx = getattr(m, fn)(sid, g1 - g0 + 1)
    ctx.finish()
    scenes[sid] = (ctx.scene, g0, g1)
    print('cena pronta', sid, flush=True)

master = bpy.data.scenes.new('MONTAGEM_FINAL')
master.frame_start, master.frame_end = 1, TOTAL
master.render.fps = 30
master.render.resolution_x, master.render.resolution_y = 1080, 1920
master.render.image_settings.file_format = 'FFMPEG'
master.render.ffmpeg.format = 'MPEG4'
master.render.ffmpeg.codec = 'H264'
master.render.ffmpeg.audio_codec = 'AAC'
master.render.ffmpeg.audio_bitrate = 192
master.render.ffmpeg.audio_channels = 'STEREO'
master.render.ffmpeg.audio_mixrate = 48000
master.render.ffmpeg.constant_rate_factor = 'HIGH'
master.render.filepath = '//saida/video_reconstruido_ptbr.mp4'
se = master.sequence_editor_create()
for sid, (sc, g0, g1) in scenes.items():
    st = se.sequences.new_scene(sid, sc, channel=1, frame_start=g0 + 1)
    st.frame_final_end = g1 + 2
s_white = se.sequences.new_effect('CLAROES', 'COLOR', channel=3, frame_start=1, frame_end=TOTAL + 1)
s_white.color = (1.0, 0.97, 0.91)
s_white.blend_type = 'ALPHA_OVER'
s_black = se.sequences.new_effect('FADES', 'COLOR', channel=4, frame_start=1, frame_end=TOTAL + 1)
s_black.color = (0, 0, 0)
s_black.blend_type = 'ALPHA_OVER'
for g in range(TOTAL):
    f = g + 1
    s_white.blend_alpha = white(g)
    s_white.keyframe_insert('blend_alpha', frame=f)
    s_black.blend_alpha = black(g)
    s_black.keyframe_insert('blend_alpha', frame=f)
# trilha de efeitos sonoros (gerada por sons.py)
wav = os.path.join(HERE, '..', 'saida', 'efeitos_sonoros.wav')
if os.path.exists(wav):
    snd = se.sequences.new_sound('EFEITOS_SONOROS', bpy.path.relpath(os.path.abspath(wav), start=os.path.dirname(os.path.abspath(out))), channel=6, frame_start=1)
    snd.frame_final_end = TOTAL + 1
# cena padrão vazia da inicialização não é necessária
if 'Scene' in bpy.data.scenes and len(bpy.data.scenes['Scene'].objects) <= 3:
    bpy.context.window.scene = master
    bpy.data.scenes.remove(bpy.data.scenes['Scene'])
bpy.context.window.scene = master
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)
print('salvo', out)
