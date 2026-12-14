-- Select the rig and a KeyframeSequence together. Run in the Studio Command Bar.
local rig, sequence
for _, object in ipairs(game:GetService("Selection"):Get()) do
    if object:IsA("Model") then rig = object end
    if object:IsA("KeyframeSequence") then sequence = object end
end
assert(rig and sequence,"Select a fighter Model and one KeyframeSequence together")
local animator = assert(rig:FindFirstChildWhichIsA("Animator",true),"Rig needs an Animator")
local preview = Instance.new("Animation")
preview.AnimationId = game:GetService("KeyframeSequenceProvider"):RegisterKeyframeSequence(sequence)
local track = animator:LoadAnimation(preview)
local names = {}
for _,keyframe in ipairs(sequence:GetKeyframes()) do
    for _,marker in ipairs(keyframe:GetMarkers()) do
        local name = marker.Name
        if not names[name] then
            names[name] = true
            track:GetMarkerReachedSignal(name):Connect(function(value)
                print(sequence.Name, name, value)
            end)
        end
    end
end
track.Looped = false
track.Stopped:Once(function()
    task.defer(function()
        track:Destroy()
        preview:Destroy()
    end)
end)
track:Play(0.05)
