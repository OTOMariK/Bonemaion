import bpy
from . import utils

BASE_BONE_COLLECTION = "Bonemation.BaseBone"
LOGIC_BONE_COLLECTION = "Bonemation.LogicBone"
CONSTRAINT_MAIN = "Bonemation Main Copy Rotation"
CONSTRAINT_TARGET_LOGIC = "Bonemation Target Logic Bone Rotation"
CONSTRAINT_OWNER_LOGIC = "Bonemation Owener Logic Bone Inverse Rotation"

def non_logic_bones(self, context: bpy.types.Context, edit_text):
    assert(context.object.type == 'ARMATURE')
    dat: BonemationData = context.object.bonemation_data
    maps = [item.owner for item in dat.mappings]
    arm = context.object.data
    return [bone.name for bone in arm.bones if bone.name not in maps]

def non_logic_bones_target(self, context: bpy.types.Context, edit_text):
    assert(context.object.type == 'ARMATURE')
    dat: BonemationData = context.object.bonemation_data
    if dat.target is None:
        return []
    assert(dat.target.type == 'ARMATURE')
    return [bone.name for bone in dat.target.data.bones]

class MappingItem(bpy.types.PropertyGroup):
    owner: bpy.props.StringProperty(
        name="Bone name", 
        description="The bone which will be added constraints to, names which are duplicate or do not exist in current armature will be marked as red",
        override={'LIBRARY_OVERRIDABLE'},
        search=non_logic_bones,
    )
    target: bpy.props.StringProperty(
        name="Target Bone name", 
        description="The bone whoes orientation will be read, names which do not exist in target armature will be marked as red",
        override={'LIBRARY_OVERRIDABLE'},
        search=non_logic_bones_target,
    )

def armature_without_self(self, obj: bpy.types.Object):
    return (obj.type == 'ARMATURE') and (obj.name in bpy.context.scene.objects) and obj != bpy.context.object

class BonemationData(bpy.types.PropertyGroup):
    
    target: bpy.props.PointerProperty(
        type=bpy.types.Object,
        name="Target to read",
        description="The armature to read orientation from",
        poll=armature_without_self,
        override={'LIBRARY_OVERRIDABLE'}
    )
    
    logic_direction: bpy.props.PointerProperty(
        type=bpy.types.Object,
        name="Logic direction reference",
        description="The logic direction reference armature, logic direction bones will be generated to this object",
        poll=armature_without_self,
        override={'LIBRARY_OVERRIDABLE'}
    )

    # 映射列表中当前活动项的索引
    active_index: bpy.props.IntProperty(default=-1, override={'LIBRARY_OVERRIDABLE'})
    mappings: bpy.props.CollectionProperty(type=MappingItem, options={'LIBRARY_EDITABLE'}, override={'LIBRARY_OVERRIDABLE', 'USE_INSERTION'})
