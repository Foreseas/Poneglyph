"""example_baker: short, round, fair, short grey hair, sweater, wide trousers, low shoes.

Third example on purpose: nothing of it is taken from the other two. Build, proportions, face, skin, hair and clothes
all come from its own brief. That is how every new figure starts."""

from character import *

C = Character(
    'baker',
    H=5.3,
    heads=6.3,
    build=dict(shoulders=0.90, chest=1.12, waist=1.20, hips=1.18, bust=0.6, muscle=0.0, bulk=1.2),
    face=dict(
        jaw=1.04,
        nose=1.05,
        lips=1.0,
        brow=0.6,
        cheek=1.5,
        eye=1.05,
        wide=1.06,
        long=-0.02,
        eyes_apart=0.008,
        nose_long=-0.010,
        nose_out=-0.012,
        mouth_wide=0.008,
        chin_out=-0.012,
        chin_wide=0.012,
        cheekbones=0.012,
        forehead=0.012,
    ),
)
C.shoes(
    height=0.30,
    main='#6b4a33',
    over='#4f3524',
    suede='#7a573c',
    strap_='#3a2a1e',
    sole='#d9cfbd',
    rubber='#2a211b',
    lace='#3a2a1e',
)
C.trousers(pockets=('front',), straps=(), wide=0.004, layers=False, paint=dict(base='#e9e4d6'))
C.top('sweater', loose=0.014, paint=dict(base='#2f7f86', rib='#25666c'))
C.skin(
    tone='#e3b091',
    warm='#d98a72',
    deep='#8a5a48',
    glow='#f3cdb3',
    lips_='#b96f66',
    lip_low='#c98379',
    eyes='#5b7fa3',
    hair=1.0,
    fade=0.0,
    brow='#8f8a84',
    brows=0.2,
    stubble=0.0,
)
C.brows('#8f8a84', thick=0.015, arch=0.7)
C.hair(strands(C.fig, swept(side=0.7, length=0.19), base='#8f8a84', light='#bdb8b0'))
C.finish()
