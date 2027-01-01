"""example_courier: hoodie, slim trousers, ponytail. Shows how little a new figure needs."""

from character import *

C = Character(
    'courier',
    heads=7.0,
    build=dict(shoulders=0.88, chest=0.92, waist=0.92, hips=1.06, bust=0.7, muscle=0.35, bulk=0.92),
    face=dict(
        jaw=0.90,
        nose=0.84,
        lips=1.10,
        brow=0.6,
        cheek=1.6,
        wide=0.96,
        long=0.015,
        eyes_apart=0.006,
        eye_tilt=0.005,
        nose_long=-0.008,
        chin_wide=-0.010,
        cheekbones=0.012,
    ),
)
C.shoes(
    main='#e2ddd0', over='#c65a35', suede='#d9c9a8', strap_='#2f5d62', sole='#efe9dc', rubber='#7a4a2c', lace='#f4f1e8'
)
C.trousers(pockets=('front', 'back'), straps=(), wide=0.002, layers=False, paint=dict(base='#3d4a5a'))
C.top('hoodie', paint=dict(base='#d9a441', rib='#c08a2c', lining='#8a5f1e'))
C.skin(
    tone='#c08262',
    warm='#c2563f',
    deep='#5e3024',
    glow='#e6a983',
    lips_='#a0594e',
    eyes='#3f5a3a',
    hair=1.0,
    fade=0.0,
    brow='#3a2015',
    brows=0.3,
    stubble=0.0,
)
C.brows('#3a2015', thick=0.0165)
C.hair(tied(C.fig, base='#4a2818', light='#96603c'))
C.studs(color='#d2a64a')
C.finish()
