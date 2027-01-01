# What you see, why, and what to change

Find the row that matches what looks wrong. Fix causes in the order of the sections: an error higher up makes everything below it look wrong too.

**Contents:** [Whole figure](#whole-figure) · [Body](#body) · [Head and face](#head-and-face) · [Skin and paint](#skin-and-paint) · [Clothes](#clothes) · [Hair and gear](#hair-and-gear) · [File and rig](#file-and-rig) · [Blender and Studio](#blender-and-studio)

## Whole figure

| You see | Cause | Change |
| --- | --- | --- |
| "a toy", "pieces thrown together" | parts were built one by one and never compared as a whole | overlay or compare the whole figure first; fix posture and proportions before any part |
| stiff, like a pole | joints in one vertical line | use the measured posture: shoulders behind the trunk's middle, forearm forward, thigh in front of the calf |
| everything looks slightly too low or too high against a reference | wrong scale in the comparison | align both models by the same two landmarks (soles and chin), not by their total height: hair and soles differ |
| head too big or small | `heads` | 7.5 hero, 7.0 slim, 6.5 cartoon |
| arms hang like tubes | no deltoid, no armpit crease, hand in line with the forearm | keep the shoulder ball and the armpit fold; the hand hangs down from the wrist |

## Body

| You see | Cause | Change |
| --- | --- | --- |
| lumpy muscles | many small pushes | few wide soft pushes on clean base forms; lower `muscle` |
| a ridge down the trunk or limb | outline power below 2 | powers of 2 or more in the outline tables |
| limbs look inflated at joints | smooth unions add volume | smaller melt value `k` where a width must hold |
| a push changed nothing | it was placed before the form it should change | pushes come after the forms |
| fingers like sausages | fingers do not melt into the palm | let them start inside the palm |
| flat back, round seat | reference bodies have a deep upper back and a flat seat | keep shoulder blades and the broad back push |

## Head and face

| You see | Cause | Change |
| --- | --- | --- |
| face looks wrong but you cannot say where | several small errors | overlay with level lines, read depth along lines, fix the largest number first |
| neck as wide as the jaw | neck-to-shoulder muscle reaches above the chin; neck is a cylinder | end the muscle below the chin; make the neck a wedge, narrow at the throat |
| swollen nose | wing fades into the cheek | steep outer wall at half width 0.078 |
| nose wing looks stuck on | blend too small | blend about 0.019 for the wing ball |
| lips look drawn | outline painted or modelled hard | flat lip colour, soft weak rim above the upper lip |
| mouth line breaks up | normal map and too few triangles at the line | keep the normal map out, add reduction weight there |
| staring eyes | eyeball too large or too far forward, white too white | radius 0.054, deeper, greyish matt white, shadow under the upper lid |
| eyeliner look | broad dark band on the lids | thin dark edge above, less below |
| chin disappears | too much melt between head and neck | small melt only |
| the face seems wider in a comparison sheet | pictures of non-square windows were squashed into squares | keep the aspect ratio when composing sheets |

## Skin and paint

| You see | Cause | Change |
| --- | --- | --- |
| blotches beside the nose, under the eyes, a dark stroke in the mouth | automatic groove darkening on fine forms | switch it off on the face; paint the few shadows by hand |
| dirty skin | noise where a gradient should be; coarse stubble dots | broad clean gradients; very fine dots for stubble |
| face flat although the form is right | under-eye area and stubble zones too light | under the eye 0.78 of the cheek, chin 0.70 |
| skin too dark next to a reference in a lit render | the reference carries a metal value and renders darker than painted | compare with `--nometal` and match the paint with `--albedo` |
| grey shadows | shade mixed toward black | shade = darker skin tone |
| moustache as a dark rectangle | band with straight edges up to the nose | band follows the lip's arch and fades toward the nose |
| scalp like a football | wide bright partings | thin partings |
| texture slides after a change | mesh was scaled after painting | scale first, paint after |
| a mirrored part shows the same wear on both sides | the copy shares the texture | accept it for small parts, or paint both sides |

## Clothes

| You see | Cause | Change |
| --- | --- | --- |
| crumpled paper | too many small folds | calm cloth: fewer steps of wind, more settling; folds only where cloth is pulled |
| pockets like glued boxes | pocket built as its own box | press pockets onto the cloth with `garment.Pocket` |
| cloth cuts into the body in a pose | weights of cloth and body differ at a joint | garments take the weights of the body below; check with `--pose run`, `reach`, `sit` |
| ragged hems | open edges not tidied | `tidy_edges`, then a rim with thickness |
| painted pattern looks noisy | pattern noise on cloth | one base colour, soft seams, a little wear |

## Hair and gear

| You see | Cause | Change |
| --- | --- | --- |
| skin shows between locks | scalp not painted | `C.skin(hair=1.0)` in the hair colour |
| helmet of hair | locks too thick, too many | thinner `r`, fewer roots, more `wild` |
| braids grow out of the forehead | roots in front of the hairline | `skip=` with `looks.HAIRLINE` |
| necklace floats or sinks | placed by coordinates | let it fall with `C.necklace(...)`; hang pendants with `C.hang_at` |
| jewellery looks like plastic | roughness too high | metal: roughness 0.3, metalness 1, a darker tone in the grooves |

## File and rig

| You see | Cause | Change |
| --- | --- | --- |
| gaps open at joints when it moves | weights jump at a cut, or normals were computed after the cut | one smooth field per joint; normals before the cuts |
| a seam of light at the neck | normals differ on both sides of the cut | same as above |
| `check_glb.py` reports over 20,000 triangles | one mesh too heavy | lower `tris=` of that piece or split it |
| overlapping UV charts | `unwrap` did not split a folded chart | unwrap again; one atlas per mesh |
| holes reported | open edges at a cut | caps, or `tidy_edges` |

## Blender and Studio

| You see | Cause | Change |
| --- | --- | --- |
| model 100 times too big or small in Studio | metres in the scene or wrong FBX scale | Unit System None; Apply Scalings = FBX Unit Scale |
| extra joints at the ends of the rig | leaf bones | Armature > Add Leaf Bones off |
| animation broken, parts fly apart | armature scaled or rotated, transforms not applied | Apply All Transforms; `bl_roblox_check.py --fix` |
| a stray ball or shape arrives in Studio | bone shape or helper object exported | import glTF without bone shape; delete helpers |
| dull or plastic surface after FBX import | FBX lost roughness and metalness | set the PNG maps on the SurfaceAppearance, or export `.glb` |
| dented look | normal map in DirectX format | OpenGL format; flip the green channel |
| the figure looks backwards | forward axis | figure faces -Y in Blender, export -Z Forward, Y Up |
| only part of the model is textured | several materials or UV maps on one mesh | one material and one UV map per mesh object |
