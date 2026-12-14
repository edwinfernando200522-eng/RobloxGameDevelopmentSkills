---
name: roblox-cinematic-cutscenes
description: Direct cinematic in-engine Roblox cutscenes - boss reveals, fight scenes, story intros, transformations, ability showcases - with film grammar and anime impact timing. Use for shot sizes and Roblox FOV numbers, camera angles and moves, cutting rules, 180-degree line, beats with a value change, hit-stop and impact frames, camera ownership hand-off with gameplay, skippable and accessible cutscenes, and cutscene performance.
---

# Roblox Cinematic Cutscenes

A cutscene is **a story with a value change**, not a montage. Write the change first (arrogant -> humbled, beaten -> victorious); the camera then carries it.

## 1. Quality bar

- **Film grammar holds the action together:** one side of the 180-degree line, cut on action, 30-degree rule, readable mediums for exchanges, extreme close-ups for decisions, wides for geography and aftermath.
- **Cuts carry the eye; characters never teleport.** At every cut the subject should open where the viewer's eye already is, then the camera glides to its framing. Hide big angle changes inside a matched whip pan. Failure note to avoid: "it just cuts between angles and the characters look like they teleport". Measure cut jumps if you can (aim for a small mean screen-space jump on non-whip cuts).
- **Pace is contrast.** Fast blocks (0.25-0.7 s cuts) against held beats (a face before the storm, 2 s of slow motion, a 2-3 s physics collapse, the aftermath). Evenly paced 1-2 s shots read slow however much happens. But **every story beat must be readable: ~1.5-3 s each.** Slow beats never mean slow motion: strikes stay 0.08-0.22 s with anticipation; extra time goes into holds.
- **Anime impact is timing and compositing, not smooth motion:** holds then bursts, hit-stop, impact frames, speed lines, flashes, grade shifts. **Ration them** to the hits that matter (three or four a minute) or nothing hits.
- **Connective tissue between hits:** a short beat (next fighter's wind-up, a turn carried by the camera, the environment reacting, a look between partners). Vary the beat; the same one after every hit is monotony.
- **Faces carry beats.** Give key characters several authored expressions; the expression swap at a power-up is the reversal made visible. An action (absorb, cast, consume) reads on the face and in the effect visibly travelling into the body part.
- **Hits land physically.** Measure that a strike touches its target on the impact frame; slams get a crater and dust; bodies ragdoll or tumble from the contact point and never stay upright where the last key left them.
- **Powers have a signature, never a pop.** A teleport opens a flare a beat before the body and leaves a smaller one behind.
- **Every move sounds like itself:** a signature sound per move, rotating variants with pitch jitter on generic hits; repetition is the first thing heard.

## 2. Lenses and framing (Roblox FOV is vertical)

`FOV = 2*atan(20.25 / (2*focal_mm))` degrees for a full-frame lens equivalent. Distance to frame height `h`: `d = h / (2*tan(FOV/2))`. Cinematic shots live between FOV ~6 and ~46; Roblox's default 70 is a gameplay look.

| Shot | Lens (mm) | FOV | Says | Use |
|---|---|---|---|---|
| Extreme wide | 18 | ~59 | place, scale, isolation | opening, aftermath |
| Wide | 24 | ~46 | where everyone is; sets the 180 line | first shot of a fight |
| Full | 35 | ~32 | whole body, whole move | kicks, throws, flight |
| Medium | 50 | ~23 | conversation | dialogue, locks |
| Close-up | 85 | ~14 | what they feel | pain, shock, resolve |
| Extreme close | 85-135 | 9-14 | one detail huge | eyes before the strike, transformations |

Angles: eye level = neutral; **low** (1-2 studs off the ground, pitch up 15-35) = power; **high** (pitch down 20-45) = weak or beaten; overhead for geography; worm's-eye for awe; **Dutch roll** 10-25 degrees for one beat, never a scene; over-the-shoulder with one fighter facing the other.

## 3. Workflow

0. **Intent.** One-paragraph design: who changes, what value flips, the key moments.
1. **Storyboard and approval** before any timeline: panel sketch list with shot size, angle, duration and the beat each panel serves.
2. **Scaffold** the cutscene as data: a timeline of cues (camera keys, character actions, effects, sound, UI) on one clock.
3. **Set** the stage (lighting, props, collision-free path for the camera); **cast** characters (pose, expression, animation clips, hide/replace gameplay rigs cleanly).
4. **Effects, sound, overlays** (flares, speed lines, letterbox, subtitles).
5. **Timeline** authored against markers from animation clips so impacts align.
6. **Preview frames:** render or capture stills at every cut and mid-shot; check framing, continuity and readability.
7. **Playtest and record**; review at real speed on a normal client, not just in Studio.
8. **Deliver** with a skip path and a restore-gameplay guarantee.

## 4. Engine rules (Roblox specifics)

- **One camera owner at a time.** On start, take `CameraType = Scriptable` through the game's camera driver (`roblox-camera-framework`), and on end/skip restore it, the character controls, FOV, lighting changes, hidden UI and any anchored/frozen state - in a `finally`-style path so an error cannot leave the player stuck.
- **Skippable and safe:** hold-to-skip or a clear skip control; respect reduced-motion/flash settings (no strobing); never trap the player if the server state moves on.
- **Server vs client:** the server decides *that* a cutscene plays and applies consequences; clients render it. Fire once per player; replay-guard it. Multi-player scenes need an explicit rule (shared, per-player, or spectator camera).
- **Preload** the animations, sounds, images and meshes the cutscene uses before it starts (`roblox-preload-warmup`), or the first cut stutters.
- **Cosmetics fail inert:** a broken effect must not abort the sequence.
- **Cut continuity:** each cut records the previous subject screen position and starts the new shot from a matching position, then eases to the final framing.
- **Hit-stop and time-scaling** act on animation speed and effect timers together so everything stays in sync.
- **Budget:** keep particle counts, lights and shadow casters within `roblox-performance-engineering` limits; test on a low-end device profile.

## 5. Review checklist

- [ ] The value change is visible in the first and last shot.
- [ ] No cut reads as a teleport; every beat is readable at normal speed.
- [ ] Impacts land on the animation markers; strikes touch targets.
- [ ] Effects are rationed; sound has a signature per move.
- [ ] Skip works at any moment; gameplay camera and controls restore perfectly; no flashing hazards.
- [ ] Plays identically after a respawn and on a fresh join; preload verified.
