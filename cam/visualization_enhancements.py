import vtk
from vtk.util.colors import *

class VisualizationEnhancements:
    def __init__(self, renderer, render_window):
        self.renderer = renderer
        self.render_window = render_window
        self.clipping_planes = []
        
    def apply_clipping_plane(self, origin, normal):
        """应用裁剪平面"""
        plane = vtk.vtkPlane()
        plane.SetOrigin(origin)
        plane.SetNormal(normal)
        
        clipper = vtk.vtkClipPolyData()
        clipper.SetInputData(self.get_visible_polydata())
        clipper.SetClipFunction(plane)
        clipper.Update()
        
        # 更新模型显示
        self.update_model_display(clipper.GetOutput())
        self.clipping_planes.append(plane)
    
    def section_view(self, axis='x', position=0):
        """创建剖面视图"""
        bounds = self.get_visible_polydata().GetBounds()
        
        if axis == 'x':
            origin = [position, (bounds[2] + bounds[3])/2, (bounds[4] + bounds[5])/2]
            normal = [1, 0, 0]
        elif axis == 'y':
            origin = [(bounds[0] + bounds[1])/2, position, (bounds[4] + bounds[5])/2]
            normal = [0, 1, 0]
        else:  # z
            origin = [(bounds[0] + bounds[1])/2, (bounds[2] + bounds[3])/2, position]
            normal = [0, 0, 1]
            
        self.apply_clipping_plane(origin, normal)
    
    def create_cross_section(self, polydata, plane_origin, plane_normal):
        """创建横截面"""
        plane = vtk.vtkPlane()
        plane.SetOrigin(plane_origin)
        plane.SetNormal(plane_normal)
        
        cutter = vtk.vtkCutter()
        cutter.SetInputData(polydata)
        cutter.SetCutFunction(plane)
        cutter.Update()
        
        # 显示横截面
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(cutter.GetOutputPort())
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(1, 0, 0)  # 红色
        actor.GetProperty().SetLineWidth(3)
        
        self.renderer.AddActor(actor)
        self.render_window.Render()
        
        return cutter.GetOutput()
    
    def show_wireframe_overlay(self, polydata, enabled=True):
        """显示线框叠加"""
        if enabled:
            wireframe_mapper = vtk.vtkPolyDataMapper()
            wireframe_mapper.SetInputData(polydata)
            
            wireframe_actor = vtk.vtkActor()
            wireframe_actor.SetMapper(wireframe_mapper)
            wireframe_actor.GetProperty().SetRepresentationToWireframe()
            wireframe_actor.GetProperty().SetColor(0, 0, 0)
            wireframe_actor.GetProperty().SetLineWidth(1)
            wireframe_actor.GetProperty().SetOpacity(0.3)
            
            self.renderer.AddActor(wireframe_actor)
        else:
            # 移除线框actor的逻辑
            pass
        
        self.render_window.Render()
    
    def create_shadow(self, polydata):
        """创建投影阴影"""
        # 将模型投影到XY平面
        transform = vtk.vtkTransform()
        transform.Scale(1, 1, 0.001)  # 压扁到平面
        
        transform_filter = vtk.vtkTransformPolyDataFilter()
        transform_filter.SetInputData(polydata)
        transform_filter.SetTransform(transform)
        transform_filter.Update()
        
        shadow_mapper = vtk.vtkPolyDataMapper()
        shadow_mapper.SetInputConnection(transform_filter.GetOutputPort())
        
        shadow_actor = vtk.vtkActor()
        shadow_actor.SetMapper(shadow_mapper)
        shadow_actor.GetProperty().SetColor(0.1, 0.1, 0.1)
        shadow_actor.GetProperty().SetOpacity(0.3)
        
        self.renderer.AddActor(shadow_actor)
        self.render_window.Render()