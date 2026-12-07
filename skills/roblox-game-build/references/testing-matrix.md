# Roblox testing matrix

Choose only the rows relevant to the request.

| Change | Minimum verification |
|---|---|
| Server gameplay | Start Play mode, exercise the action, inspect server Output/state |
| Client UI | Test at display size, check keyboard/mouse and touch if applicable |
| Replicated state | Use at least two players or a server/client test surface |
| Character movement | Test spawn, movement, jump, reset, and respawn |
| Map/terrain | Inspect collision, floor height, clearance, paths, slopes, and fall-throughs |
| Generated asset | Inspect staging result, scale, pivot, materials, collision, and duplicates |
| Performance-sensitive change | Measure before/after; record the test conditions |
| Save/publish | Report whether the place was saved; publishing requires explicit authorization |

