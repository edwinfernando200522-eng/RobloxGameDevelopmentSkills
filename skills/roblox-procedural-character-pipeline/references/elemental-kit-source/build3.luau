-- Run in the Studio Command Bar in Edit mode with one imported fighter selected.
-- Makes a separate, anchored preview rig. It never alters the original selection.
local useMotor6D = false
local selection = game:GetService("Selection")
local src = selection:Get()[1]
assert(src and src:IsA("Model"), "Select one imported fighter Model first")
assert(not game:GetService("RunService"):IsRunning(), "Use Edit mode")
local spec = {
SPEC_ROWS
}
local rig = Instance.new("Model")
rig.Name = src.Name .. (useMotor6D and "_Motors" or "_Constraints")
local parts = {}
local targets = 0
for _,row in ipairs(spec) do
    local name = row[2]
    local mesh
    for _,v in ipairs(src:GetDescendants()) do
        if v:IsA("MeshPart") and (v.Name == name or v.Name == name.."_Geo") then
            assert(mesh == nil,"Duplicate part "..name)
            mesh = v
        end
    end
    assert(mesh, "Missing "..name..". Import as separate meshes with original names")
    local p = mesh:Clone()
    assert(p, "Mesh must be archivable")
    for _,v in ipairs(p:GetDescendants()) do
        if v:IsA("JointInstance") or v:IsA("Constraint") or v:IsA("WeldConstraint") or v:IsA("BaseScript") or v:IsA("BasePart") or (v.ClassName=="Attachment" and v.Name:match("RigAttachment$")) then
            v:Destroy()
        end
    end
    p.Name = name
    p.Anchored = false
    p.CanCollide = false
    p.Massless = true
    p.DoubleSided = true
    if p:FindFirstChildWhichIsA("WrapTarget") then targets = targets + 1 end
    p.Parent = rig
    parts[name] = p
end
-- Normalize the rest stance to the animation scale via the two boot centers.
local scale = 1.99958419477166
local span = (parts.RightFoot.Position - parts.LeftFoot.Position).Magnitude
assert(span > 0.0001, "Foot centers coincide. Use separate mesh pivots")
rig:ScaleTo(1.09 * scale / span)
local x = (parts.RightFoot.Position - parts.LeftFoot.Position).Unit
local feet = (parts.RightFoot.Position + parts.LeftFoot.Position) * 0.5
local center = parts.LowerTorso.Position
local up = Vector3.yAxis
assert(math.abs(x:Dot(up)) < 0.04 and parts.Head.Position.Y > center.Y, "Use an upright bind pose")
x = Vector3.new(x.X,0,x.Z).Unit
local z = x:Cross(up)
assert(math.abs((center-feet).Y - 2.59*scale)<0.12*scale,"Unexpected body scale or pivot. Select the original bind pose")
local cf = CFrame.fromMatrix(center - up*(0.075*scale) + z*(0.0152*scale),x,up,z)
local root = Instance.new("Part")
root.Name = "HumanoidRootPart"
root.CFrame = cf
root.Size = Vector3.new(1.45,1.8,.77)*scale
root.Transparency = 1
root.Anchored = true
root.CanCollide = false
root.RootPriority = 127
root.Parent = rig
rig.PrimaryPart = root
parts[root.Name] = root
local function attach(part, name, point)
    local a = Instance.new("Attachment")
    a.Name = name.."RigAttachment"
    a.CFrame = part.CFrame:ToObjectSpace(point)
    a.Parent = part
    return a
end
for _,row in ipairs(spec) do
    local a,b,name = parts[row[1]],parts[row[2]],row[3]
    local pivot = cf*CFrame.new(row[4])
    local left,right = attach(a,name,pivot),attach(b,name,pivot)
    local joint
    if useMotor6D then
        joint = Instance.new("Motor6D")
        joint.C0,joint.C1 = left.CFrame,right.CFrame
        joint.Part0,joint.Part1 = a,b
    else
        joint = Instance.new("AnimationConstraint")
        joint.Attachment0,joint.Attachment1 = left,right
        joint.IsKinematic = true
    end
    joint.Name = name
    joint.Parent = b
end
local h = Instance.new("Humanoid")
h.RigType = Enum.HumanoidRigType.R15
h.AutomaticScalingEnabled = false
h.HipHeight = 1.86*scale
h.Parent = rig
Instance.new("Animator",h)
rig:PivotTo(cf + x*(4.5*scale))
rig.Parent = workspace
selection:Set({rig})
print("Created",rig:GetFullName(),"with 15 joints and",targets,"imported WrapTargets. Root is anchored for animation preview.")

