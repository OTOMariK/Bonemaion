# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTIBILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.
import bpy
from bpy.app.handlers import persistent

from . import data
from . import utils
from . import auto_load
from .i18n.dictionary import dictionary

auto_load.init()

# 对象被删除时清除无效引用
@persistent
def clear_object_pointer(scene: bpy.types.Scene):
    for obj in bpy.data.objects:
        if not utils.check_obj_in_scene(obj.bonemation_data.logic_direction, scene):
            obj.bonemation_data.logic_direction = None
        if not utils.check_obj_in_scene(obj.bonemation_data.target, scene):
            obj.bonemation_data.target = None


def register():
    auto_load.register()
    bpy.app.translations.register(__name__, dictionary)
    bpy.types.Object.bonemation_data = bpy.props.PointerProperty(
        type=data.BonemationData,
        poll=lambda self, obj: obj.type == 'ARMATURE',
        override={'LIBRARY_OVERRIDABLE'},
    )
    # 对象被删除时用于清除无效引用
    if not clear_object_pointer in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(clear_object_pointer)


def unregister():
    if clear_object_pointer in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(clear_object_pointer)
    del bpy.types.Object.bonemation_data
    bpy.app.translations.unregister(__name__)
    auto_load.unregister()
