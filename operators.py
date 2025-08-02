import bpy
import mathutils
from . import utils
from . import data

class CreateEmptyArmatureObject(bpy.types.Operator):
    bl_label = "Create empty armature object"
    bl_description = "Create an empty armature object, as the logic direction reference"
    bl_idname = "bonemation.create_empty_armature_object"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        obj = context.object
        assert(obj.type == 'ARMATURE')
        logic_direction_obj = bpy.data.objects.new(
            obj.name + ".logic",
            bpy.data.armatures.new(obj.data.name + ".logic")
        )
        context.collection.objects.link(logic_direction_obj)
        logic_direction_obj.data.show_axes = True
        logic_direction_obj.display_type = 'WIRE'
        logic_direction_obj.show_in_front = True
        logic_direction_obj.parent = obj
        obj.bonemation_data.logic_direction = logic_direction_obj

        return {'FINISHED'}

class ModifyLogicDirectionBones(bpy.types.Operator):
    bl_label = "Edit logic direction bones"
    bl_description = "Edit the corresponding logic direction bones of the selected bones"
    bl_idname = "bonemation.modify_logic_direction_bone"
    bl_options = {'REGISTER', 'UNDO'}
    
    action_items = [('ORIGINAL', "Keep original", "The orientation of logic direction bone will be same as corresponding bone", 'EMPTY_ARROWS', 1),
                    ('TO_CHILD', "Point to child", "The orientation of logic direction bone will point to first child of corresponding bone, fall back to 'Keep original' when there is no child", 'ORIENTATION_PARENT', 2),
                    ('Z_UP', "No transform", "The orientation of logic direction bone will point to Z up", 'EMPTY_SINGLE_ARROW', 3),
                    ('DELETE', "Delete logic direction bone", "Delete the corresponding logic direction bones of the selected bones", 'REMOVE', 4),]
    action: bpy.props.EnumProperty(
        items=action_items,
        name="options",
        default='ORIGINAL'
    )

    @classmethod
    def description(cls, context, properties):
        for item in cls.action_items:
            if item[0] == properties.action:
                return bpy.app.translations.pgettext(cls.bl_description)+ "\n" + bpy.app.translations.pgettext(item[2])

    def execute(self, context):
        # 获取或创建逻辑方向参考骨架
        current_object = context.object
        assert(current_object.type == 'ARMATURE')

        logic_object: bpy.types.Object = current_object.bonemation_data.logic_direction

        if logic_object is None:
            self.report({'WARNING'}, "Logic direction reference armature did not set")
            return {'CANCELLED'}
        assert(logic_object.type == 'ARMATURE')

        # 收集选中的骨骼名称
        bone_names = []
        if len(current_object.data.edit_bones) != 0:
            bone_names = [bone.name for bone in current_object.data.edit_bones if bone.select and data.LOGIC_BONE_COLLECTION not in bone.collections]
        else:
            bone_names = [bone.name for bone in current_object.data.bones if bone.select and data.LOGIC_BONE_COLLECTION not in bone.collections]
        if len(bone_names) == 0:
            self.report({'WARNING'}, "Please select the bones")
        
        # 获取或创建骨骼组
        base_collection = logic_object.data.collections.get(data.BASE_BONE_COLLECTION)
        if base_collection is None:
            base_collection = logic_object.data.collections.new(data.BASE_BONE_COLLECTION)
            base_collection.is_visible = False
        
        logic_collection = logic_object.data.collections.get(data.LOGIC_BONE_COLLECTION)
        if logic_collection is None:
            logic_collection = logic_object.data.collections.new(data.LOGIC_BONE_COLLECTION)
        # 创建或更新逻辑方向参考骨骼
        def edit_logic_direction_bones(obj: bpy.types.Object):
            # 修改骨骼数据必须进入编辑模式, 进入编辑模式后用代码对骨骼的修改居然还会受到镜像编辑的影响, 所以临时禁止镜像编辑
            mirror_x = obj.data.use_mirror_x
            obj.data.use_mirror_x = False
            for name in bone_names:
                target_bone = current_object.data.bones.get(name)

                # 基础骨骼, 骨骼的原始位置
                base_bone = obj.data.edit_bones.get(name)
                if base_bone is None:
                    base_bone = obj.data.edit_bones.new(name)
                    base_bone.length = target_bone.length
                    base_bone.matrix = target_bone.matrix_local
                # 将基础骨骼加入基础骨骼组
                base_collection.assign(base_bone)

                # 逻辑骨骼, 骨骼的逻辑方向
                logic_bone = utils.get_logic_bone(base_bone)
                # 没有则生成新的骨骼
                if logic_bone is None:
                    PREFIX = "logic-"
                    logic_bone = obj.data.edit_bones.new(PREFIX + name)
                    logic_bone.parent = base_bone # 逻辑骨骼的父级骨骼是基础骨骼
                    logic_bone.color.palette = 'THEME04'
                # 将逻辑骨骼加入逻辑骨骼组
                logic_collection.assign(logic_bone)

                # 根据 action 决定如何编辑逻辑方向骨骼
                logic_bone.length = target_bone.length
                logic_bone.matrix = target_bone.matrix_local
                match self.action:
                    case 'ORIGINAL':
                        pass
                    case 'TO_CHILD':
                        # 逻辑方向骨骼不是有效子骨骼
                        valid_child = None
                        for child in target_bone.children:
                            if data.LOGIC_BONE_COLLECTION not in child.collections:
                                valid_child = child
                                break
                        if valid_child is not None:
                            logic_bone.tail = target_bone.children[0].head_local
                            # logic_bone.align_roll(target_bone.z_axis)
                    case 'Z_UP':
                        logic_bone.tail = logic_bone.head + mathutils.Vector((0, 0, logic_bone.length))
                        logic_bone.roll = 0
                    case 'DELETE':
                        # 编辑模式下骨骼长度置0便会自动删除
                        base_bone.length = 0
                        logic_bone.length = 0
                
            obj.data.use_mirror_x = mirror_x

        if not utils.edit_object_in_mode(logic_object, 'EDIT', edit_logic_direction_bones):
            self.report({'ERROR_INVALID_CONTEXT'}, "Can not change mode")
        # 骨骼组为空则删除
        def del_empty_bone_collection(object: bpy.types.Object):
            if len(logic_collection.bones) == 0:
                object.data.collections.remove(base_collection)
                object.data.collections.remove(logic_collection)
        if not utils.edit_object_in_mode(logic_object, 'OBJECT', del_empty_bone_collection):
            self.report({'ERROR_INVALID_CONTEXT'}, "Can not change mode")
        return {'FINISHED'}


class AddNewMapping(bpy.types.Operator):
    bl_label = "Add mapping"
    bl_description = "Add mappings based on the selected bones, create empty mapping when no bone selected"
    bl_idname = "bonemation.add_new_mapping"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        assert(context.object.type == 'ARMATURE')
        current_object = context.object
        
        dat: data.BonemationData = current_object.bonemation_data
        target_object: bpy.types.Object = dat.target

        # 收集选中的骨骼名称
        owner_bone_names = []
        if current_object.mode == 'EDIT':
            owner_bone_names = utils.get_selected_bone_names(current_object.data.edit_bones)
        else:
            owner_bone_names = utils.get_selected_bone_names(current_object.data.bones)
        owner_len = len(owner_bone_names)

        target_bone_names = []
        if target_object is not None:
            # 当前对象处于编辑模式下时, 目标对象没有处于编辑模式就无视其骨骼选择状态
            if current_object.mode == 'EDIT':
                if target_object.mode == 'EDIT':
                    target_bone_names = utils.get_selected_bone_names(target_object.data.edit_bones)
            else:
                target_bone_names = utils.get_selected_bone_names(target_object.data.bones)
        target_len = len(target_bone_names)
        # 根据选中的骨骼更新映射列表, 选中的骨骼中属于当前对象的骨骼已经在映射列表中存在时, 在其目标骨骼名称为空时更新
        for i in range(max(owner_len, target_len)):
            owner_name = "" if i >= owner_len else owner_bone_names[i]
            target_name = "" if i >= target_len else target_bone_names[i]
            override = False
            for item in dat.mappings:
                if owner_name != "" and owner_name == item.owner:
                    if item.target == "":
                        item.target = target_name
                    override = True
            if override:
                continue
            item: data.MappingItem = dat.mappings.add()
            item.owner = owner_name
            item.target = target_name
        if owner_len == 0 and target_len == 0:
            item: data.MappingItem = dat.mappings.add()
        return {'FINISHED'}


class DeleteActiveMapping(bpy.types.Operator):
    bl_label = "Delete mapping"
    bl_description = "Delete the selected mapping"
    bl_idname = "bonemation.delete_active_mapping"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        assert(context.object.type == 'ARMATURE')
        dat: data.BonemationData = context.object.bonemation_data
        dat.mappings.remove(dat.active_index)
        return {'FINISHED'}

class DeleteAllMapping(bpy.types.Operator):
    bl_label = "Clear mapping"
    bl_description = "Delete all the mappings"
    bl_idname = "bonemation.delete_all_mapping"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        assert(context.object.type == 'ARMATURE')
        dat: data.BonemationData = context.object.bonemation_data
        dat.mappings.clear()
        return {'FINISHED'}

class AddConstraint(bpy.types.Operator):
    bl_label = "Create constraints"
    bl_description = "Create/Update constraints for current bones based on the mapping and the corresponding logic bones"
    bl_idname = "bonemation.add_constraint"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        bpy.ops.bonemation.clear_constraints()
        assert(context.object.type == 'ARMATURE')
        owner_object: bpy.types.Object = context.object
        dat: data.BonemationData = owner_object.bonemation_data
        target_object: bpy.types.Object = dat.target
        if target_object is None:
            self.report({'WARNING'}, "Target armature is not set")
            return {'CANCELLED'}
        assert(target_object.type == 'ARMATURE')
        # 为每个有效的映射建立约束
        for mapping in dat.mappings:
            mapping: data.MappingItem
            owner_name = mapping.owner
            target_name = mapping.target
            owner_pose_bone: bpy.types.PoseBone = owner_object.pose.bones.get(owner_name)
            target_bone: bpy.types.Bone = target_object.data.bones.get(target_name)
            if owner_pose_bone is None or target_bone is None:
                continue
            # 主旋转约束
            utils.add_copy_rotation_constraint(
                owner_pose_bone,
                data.CONSTRAINT_MAIN,
                target_object,
                target_name,
                )
            # 目标骨骼到其逻辑方向骨骼的旋转偏移
            target_logic_bone = utils.get_object_logic_bone(target_object, target_name)
            if target_logic_bone is not None:
                logic_object = target_object.bonemation_data.logic_direction
                utils.add_copy_rotation_constraint(
                    owner_pose_bone,
                    data.CONSTRAINT_TARGET_LOGIC,
                    logic_object,
                    target_logic_bone.name,
                    logic_object,
                    target_name,
                    )
            # 当前骨骼对应的逻辑方向骨骼到当前骨骼的旋转偏移
            owner_logic_bone = utils.get_object_logic_bone(owner_object, owner_name)
            if owner_logic_bone is not None:
                logic_object = owner_object.bonemation_data.logic_direction
                utils.add_copy_rotation_constraint(
                    owner_pose_bone,
                    data.CONSTRAINT_OWNER_LOGIC,
                    logic_object,
                    owner_name,
                    logic_object,
                    owner_logic_bone.name,
                    )
                
        return {'FINISHED'}

class ClearConstraint(bpy.types.Operator):
    bl_label = "Clear constraints"
    bl_description = "Clear all constraints which name is \"{}\", \"{}\" or \"{}\"".format(data.CONSTRAINT_MAIN, data.CONSTRAINT_TARGET_LOGIC, data.CONSTRAINT_OWNER_LOGIC)
    bl_idname = "bonemation.clear_constraints"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        assert(context.object.type == 'ARMATURE')
        for bone in context.object.pose.bones:
            constraints = bone.constraints
            cons = constraints.get(data.CONSTRAINT_MAIN)
            if cons is not None:
                constraints.remove(cons)
            cons = constraints.get(data.CONSTRAINT_TARGET_LOGIC)
            if cons is not None:
                constraints.remove(cons)
            cons = constraints.get(data.CONSTRAINT_OWNER_LOGIC)
            if cons is not None:
                constraints.remove(cons)
        return {'FINISHED'}