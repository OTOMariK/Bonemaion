import bpy
from . import data
from typing import Callable

def edit_object_in_mode(obj: bpy.types.Object, mode: str, operation: Callable[[bpy.types.Object], None]) -> bool:
    if bpy.ops.object.mode_set.poll():
        selected_objects = bpy.context.selected_objects
        current_active_obj = bpy.context.active_object
        current_mode = current_active_obj.mode

        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode=mode)
        operation(obj)
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active = current_active_obj
        for obj in selected_objects:
            obj.select_set(True)
        bpy.ops.object.mode_set(mode=current_mode)
        return True
    return False

def check_obj_in_scene(obj: bpy.types.Object, scene: bpy.types.Scene) -> bool:
    return obj is not None and obj.name in scene.objects

def get_logic_bone(base_bone: bpy.types.EditBone | bpy.types.Bone) -> bpy.types.EditBone | bpy.types.Bone | None:
    if base_bone is None:
        return None
    
    # 逻辑骨骼是基础骨骼的子骨骼中属于逻辑骨骼组的第一个骨骼
    for bone in base_bone.children:
        if data.LOGIC_BONE_COLLECTION in bone.collections:
            return bone
    return None

def get_object_logic_bone(obj: bpy.types.Object, base_bone_name: str) -> bpy.types.EditBone | bpy.types.Bone | None:
    assert(obj.type == 'ARMATURE')
    dat: data.BonemationData = obj.bonemation_data
    logic_object: bpy.types.Object = dat.logic_direction
    if logic_object is None:
        return None
    assert(logic_object.type == 'ARMATURE')
    arm: bpy.types.Armature = logic_object.data

    base_bone = None
    if len(arm.edit_bones) != 0:
        base_bone = arm.edit_bones.get(base_bone_name)
    else:
        base_bone = arm.bones.get(base_bone_name)
    
    return get_logic_bone(base_bone)

def get_selected_bone_names(bones: bpy.types.ArmatureBones):
    return [bone.name for bone in bones if bone.select]

def add_copy_rotation_constraint(
        pose_bone: bpy.types.PoseBone,
        constraint_name: str,
        target_object: bpy.types.Object,
        target_bone_name: str,
        custom_space_object: bpy.types.Object = None,
        custom_space_bone_name: str = "",
        ):
    constraint: bpy.types.CopyRotationConstraint = pose_bone.constraints.get(constraint_name)
    if constraint is None:
        constraint = pose_bone.constraints.new('COPY_ROTATION')
    constraint.name = constraint_name
    constraint.target = target_object
    constraint.subtarget = target_bone_name
    if custom_space_object is None:
        constraint.target_space = 'POSE'
        constraint.mix_mode = 'REPLACE'
    else:
        constraint.target_space = 'CUSTOM'
        constraint.space_object = custom_space_object
        constraint.space_subtarget = custom_space_bone_name
        constraint.mix_mode = 'AFTER'
    constraint.owner_space = 'POSE'