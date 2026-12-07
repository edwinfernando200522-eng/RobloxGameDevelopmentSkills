# Mesh quality and generation notes

## Reference-image checks

- Prefer a clear, well-lit image with a simple background and useful spatial information.
- Use multiple viewpoints in one reference when the object cannot be inferred from one angle.
- Treat generated geometry as a draft until unseen sides and collision are inspected.

## Roblox checks

- A selected Part can act as an approximate bounding box for generated content.
- Apply or verify the intended maximum triangle count and texture resolution.
- Segmentation is useful when different parts need different materials, scripts, or movement.
- Set the final pivot, parent, orientation, scale, collision fidelity, and anchoring for the object's actual use.

