import vtk
from vtk.util.colors import *

class MeasurementTools:
    def __init__(self, renderer, render_window):
        self.renderer = renderer
        self.render_window = render_window
        self.measurement_actors = []
        
    def measure_distance(self, point1, point2):
        """测量两点间距离"""
        import numpy as np
        distance = np.sqrt(sum((p1 - p2) ** 2 for p1, p2 in zip(point1, point2)))
        
        # 创建测量线
        line_source = vtk.vtkLineSource()
        line_source.SetPoint1(point1)
        line_source.SetPoint2(point2)
        
        line_mapper = vtk.vtkPolyDataMapper()
        line_mapper.SetInputConnection(line_source.GetOutputPort())
        
        line_actor = vtk.vtkActor()
        line_actor.SetMapper(line_mapper)
        line_actor.GetProperty().SetColor(1, 1, 0)  # 黄色
        line_actor.GetProperty().SetLineWidth(3)
        
        # 创建距离文本
        mid_point = [(p1 + p2) / 2 for p1, p2 in zip(point1, point2)]
        text_actor = self.create_measurement_text(mid_point, f"Distance: {distance:.2f} mm")
        
        self.renderer.AddActor(line_actor)
        self.renderer.AddActor(text_actor)
        self.measurement_actors.extend([line_actor, text_actor])
        
        self.render_window.Render()
        return distance
    
    def measure_angle(self, point1, point2, point3):
        """测量三点间角度"""
        import numpy as np
        
        # 计算向量
        v1 = np.array(point1) - np.array(point2)
        v2 = np.array(point3) - np.array(point2)
        
        # 计算角度
        cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
        angle = np.degrees(np.arccos(np.clip(cos_angle, -1, 1)))
        
        # 创建角度弧线
        arc_actor = self.create_angle_arc(point1, point2, point3, angle)
        text_actor = self.create_measurement_text(point2, f"Angle: {angle:.1f}°")
        
        self.renderer.AddActor(arc_actor)
        self.renderer.AddActor(text_actor)
        self.measurement_actors.extend([arc_actor, text_actor])
        
        self.render_window.Render()
        return angle
    
    def measure_area(self, polydata):
        """测量表面积"""
        mass_properties = vtk.vtkMassProperties()
        mass_properties.SetInputData(polydata)
        area = mass_properties.GetSurfaceArea()
        
        print(f"Surface Area: {area:.2f} mm²")
        return area
    
    def measure_volume(self, polydata):
        """测量体积"""
        mass_properties = vtk.vtkMassProperties()
        mass_properties.SetInputData(polydata)
        volume = mass_properties.GetVolume()
        
        print(f"Volume: {volume:.2f} mm³")
        return volume
    
    def create_measurement_text(self, position, text):
        """创建测量文本"""
        text_actor = vtk.vtkTextActor()
        text_actor.SetInput(text)
        text_actor.GetTextProperty().SetColor(1, 1, 0)
        text_actor.GetTextProperty().SetBackgroundColor(0, 0, 0)
        text_actor.GetTextProperty().SetBackgroundOpacity(0.7)
        text_actor.GetTextProperty().SetFontSize(14)
        text_actor.GetTextProperty().BoldOn()
        return text_actor
    
    def clear_measurements(self):
        """清除所有测量"""
        for actor in self.measurement_actors:
            self.renderer.RemoveActor(actor)
        self.measurement_actors.clear()
        self.render_window.Render()