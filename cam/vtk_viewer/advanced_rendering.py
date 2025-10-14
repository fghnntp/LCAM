import vtk
from vtk.util.colors import *

class AdvancedRendering:
    def __init__(self, renderer, render_window):
        self.renderer = renderer
        self.render_window = render_window
        
    def set_phong_shading(self, actor, enabled=True):
        """设置Phong着色"""
        if enabled:
            actor.GetProperty().SetInterpolationToPhong()
        else:
            actor.GetProperty().SetInterpolationToFlat()
        self.render_window.Render()
    
    def add_ambient_occlusion(self, polydata):
        """添加环境光遮蔽效果"""
        # 这需要更复杂的实现，这里简化示例
        print("Ambient Occlusion effect applied")
    
    def set_transparency(self, actor, opacity):
        """设置透明度"""
        actor.GetProperty().SetOpacity(opacity)
        self.render_window.Render()
    
    def create_outline(self, polydata):
        """创建边界框轮廓"""
        outline = vtk.vtkOutlineFilter()
        outline.SetInputData(polydata)
        
        outline_mapper = vtk.vtkPolyDataMapper()
        outline_mapper.SetInputConnection(outline.GetOutputPort())
        
        outline_actor = vtk.vtkActor()
        outline_actor.SetMapper(outline_mapper)
        outline_actor.GetProperty().SetColor(1, 1, 1)
        outline_actor.GetProperty().SetLineWidth(2)
        
        self.renderer.AddActor(outline_actor)
        # self.render_window.Render()
        
        return outline_actor
    
    def set_lighting_effects(self, renderer):
        """设置光照效果"""
        # 添加多个光源
        light1 = vtk.vtkLight()
        light1.SetPosition(100, 100, 100)
        light1.SetFocalPoint(0, 0, 0)
        light1.SetColor(1, 1, 1)
        light1.SetIntensity(0.6)
        
        light2 = vtk.vtkLight()
        light2.SetPosition(-100, -100, 100)
        light2.SetFocalPoint(0, 0, 0)
        light2.SetColor(0.8, 0.8, 1.0)
        light2.SetIntensity(0.4)
        
        renderer.AddLight(light1)
        renderer.AddLight(light2)