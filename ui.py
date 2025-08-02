import bpy
import bl_operators
import os
from . import operators
from . import data
from . import utils

class BonemationPanel(bpy.types.Panel):
    bl_label = "Bonemation"
    bl_idname = "OBJECT_PT_bonemation"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'object'
    
    @classmethod
    def poll(cls, context):
        return context.object.type == 'ARMATURE'
    
    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True

        obj = context.object
        assert(obj.type == 'ARMATURE')

        # 逻辑方向骨架相关项
        layout.prop(obj.bonemation_data, "logic_direction")
        if obj.bonemation_data.logic_direction is None:
            layout.operator(operators.CreateEmptyArmatureObject.bl_idname, icon='ARMATURE_DATA')
        else:
            box = layout.box()
            box.label(text=operators.ModifyLogicDirectionBones.bl_label)
            box.operator_enum(operators.ModifyLogicDirectionBones.bl_idname, "action")
        layout.separator()
        # 映射相关项
        layout.prop(obj.bonemation_data, "target")

        # 映射预设菜单
        row = layout.row(align=True)
        row.menu(BONEMATION_MT_presets_menu.__name__, text=BONEMATION_MT_presets_menu.bl_label)
        row.operator(AddBonemationPreset.bl_idname, text="", icon='ADD')
        row.operator(AddBonemationPreset.bl_idname, text="", icon='REMOVE').remove_active = True
        row.separator()
        row.operator(OpenPresetFolder.bl_idname, text="", icon='FILE_FOLDER')

        # 映射列表
        row = layout.row()
        row.use_property_split = False
        row.template_list("BONEMATION_UL_MappingList", "", obj.bonemation_data, "mappings", obj.bonemation_data, "active_index")
        # 列表项增删
        row = layout.row()
        row.operator(operators.AddNewMapping.bl_idname, icon='ADD')
        row.operator(operators.DeleteActiveMapping.bl_idname, icon='REMOVE')
        row.operator(operators.DeleteAllMapping.bl_idname, icon='X')
        # 约束增删按钮
        row = layout.row()
        row.operator(operators.AddConstraint.bl_idname, icon='CONSTRAINT_BONE')
        row.operator(operators.ClearConstraint.bl_idname, icon='X')

class BONEMATION_UL_MappingList(bpy.types.UIList):
    def draw_item(self, context: bpy.types.Context, layout: bpy.types.UILayout, bonemation_data: data.BonemationData, item: data.MappingItem, icon, active_data, active_property, index, flt_flag):
        SELECTED_ICON = 'RESTRICT_SELECT_OFF'
        current_object = context.object
        assert(current_object.type == 'ARMATURE')
        row = layout.row(align=True)
        
        colu = row.column()
        owners = [item.owner for item in bonemation_data.mappings]
        # 骨骼有重复或名称不在当前骨架中的显示为红色
        colu.alert = item.owner != "" and (owners.count(item.owner) > 1 or item.owner not in current_object.data.bones)
        # 被选中的骨骼显示图标
        selected = False
        if current_object.mode == 'EDIT':
            selected = item.owner in [bone.name for bone in current_object.data.edit_bones if bone.select]
        else:
            selected = item.owner in [bone.name for bone in current_object.data.bones if bone.select]
        
        if selected:
            colu.prop(item, "owner", text="", icon=SELECTED_ICON)
        else:
            colu.prop(item, "owner", text="")
        
        row.label(icon='BACK')

        colu = row.column()
        target_object: bpy.types.Object = bonemation_data.target
        selected = False
        if target_object is None:
            # 目标骨骼对象不存在时变灰
            colu.active = False
        else:
            # 目标骨骼名称不在目标骨架中的显示为红色
            colu.alert = item.target != "" and item.target not in target_object.data.bones
        
            # 被选中的骨骼显示图标
            if target_object.mode == 'EDIT':
                selected = item.target in [bone.name for bone in target_object.data.edit_bones if bone.select]
            else:
                selected = item.target in [bone.name for bone in target_object.data.bones if bone.select]
        
        if selected:
            colu.prop(item, "target", text="", icon=SELECTED_ICON)
        else:
            colu.prop(item, "target", text="")

class BONEMATION_MT_presets_menu(bpy.types.Menu):
    bl_label = "Mapping Preset"
    preset_subdir = "bonemation"
    preset_operator = "script.execute_preset"
    draw = bpy.types.Menu.draw_preset

class AddBonemationPreset(bl_operators.presets.AddPresetBase, bpy.types.Operator):
    bl_idname = "bonemation.perset_add"
    bl_label = ""
    preset_menu = "BONEMATION_MT_presets_menu"

    # variable used for all preset values
    preset_defines = [
        "d = bpy.context.object.bonemation_data"
    ]

    # properties to store in the preset
    preset_values = [
        "d.mappings"
    ]

    # where to store the preset
    preset_subdir = "bonemation"
    
    @classmethod
    def description(cls, context, properties):
        if properties.remove_active:
            return bpy.app.translations.pgettext("Remove active mapping preset")
        else:
            return bpy.app.translations.pgettext("Save current mapping list as preset, the saved information only contains string pairs")

class OpenPresetFolder(bpy.types.Operator):
    bl_label = "Open preset folder"
    bl_idname = "bonemation.open_preset_folder"

    def execute(self, context):
        os.system("explorer " + bpy.utils.resource_path('USER') + "\\scripts\\presets\\bonemation")
        return {'FINISHED'}