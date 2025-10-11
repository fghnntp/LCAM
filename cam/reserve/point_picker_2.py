#%%
import vtk
import numpy as np
from vtk.util.colors import *

class EnglishPointPicker:
    def __init__(self, renderer, render_window):
        self.renderer = renderer
        self.render_window = render_window
        self.picked_points = []
        self.point_actors = []
        self.text_actors = []
        self.line_actors = []
        
        # 创建选择器
        self.point_picker = vtk.vtkPointPicker()
        self.cell_picker = vtk.vtkCellPicker()
        self.point_picker.SetTolerance(0.01)
        self.cell_picker.SetTolerance(0.01)
        
        # 创建信息面板
        self.create_info_panel()
        
    def create_info_panel(self):
        """创建英文信息面板"""
        self.info_text = vtk.vtkTextActor()
        self.info_text.SetInput("Point Selection Tool - Ready")
        self.info_text.SetPosition(10, 10)
        
        text_property = self.info_text.GetTextProperty()
        text_property.SetColor(1, 1, 0)  # 黄色
        text_property.SetFontSize(14)
        text_property.SetBackgroundColor(0, 0, 0)
        text_property.SetBackgroundOpacity(0.7)
        text_property.BoldOn()
        
        self.renderer.AddActor2D(self.info_text)
        
        # 创建操作说明
        self.create_instructions()
    
    def create_instructions(self):
        """创建操作说明"""
        instructions = [
            "Mouse Controls:",
            "- Left Click: Select Point",
            "- Right Click: Select Face Center", 
            "- Middle Drag: Pan View",
            "- Wheel: Zoom",
            "",
            "Keyboard Shortcuts:",
            "- C: Clear Selection",
            "- D: Calculate Distance",
            "- R: Reset View",
            "- Q: Quit"
        ]
        
        for i, text in enumerate(instructions):
            text_actor = vtk.vtkTextActor()
            text_actor.SetInput(text)
            text_actor.SetPosition(10, 40 + i * 20)
            
            text_property = text_actor.GetTextProperty()
            text_property.SetColor(0.9, 0.9, 0.9)
            text_property.SetFontSize(10)
            text_property.SetBackgroundColor(0, 0, 0)
            text_property.SetBackgroundOpacity(0.5)
            
            self.renderer.AddActor2D(text_actor)
            self.text_actors.append(text_actor)
    
    def on_point_pick(self, obj, event):
        """点选择"""
        interactor = obj
        pos = interactor.GetEventPosition()
        
        self.point_picker.Pick(pos[0], pos[1], 0, self.renderer)
        point_id = self.point_picker.GetPointId()
        
        if point_id != -1:
            dataset = self.point_picker.GetDataSet()
            point_coords = dataset.GetPoint(point_id)
            self.handle_point_selection(point_coords, point_id, "Point")
    
    def on_cell_pick(self, obj, event):
        """面片选择"""
        interactor = obj
        pos = interactor.GetEventPosition()
        
        self.cell_picker.Pick(pos[0], pos[1], 0, self.renderer)
        cell_id = self.cell_picker.GetCellId()
        
        if cell_id != -1:
            dataset = self.cell_picker.GetDataSet()
            cell = dataset.GetCell(cell_id)
            points = cell.GetPoints()
            
            # 计算面片中心
            center = [0, 0, 0]
            for i in range(points.GetNumberOfPoints()):
                point = points.GetPoint(i)
                center[0] += point[0]
                center[1] += point[1]
                center[2] += point[2]
            
            center = [c/points.GetNumberOfPoints() for c in center]
            self.handle_point_selection(center, cell_id, "Face Center")
    
    def handle_point_selection(self, coords, element_id, selection_type):
        """处理点选择"""
        print(f"{selection_type} Selected - ID {element_id}: "
              f"X{coords[0]:.3f} Y{coords[1]:.3f} Z{coords[2]:.3f}")
        
        # 存储点信息
        point_info = {
            'coords': coords,
            'id': element_id,
            'type': selection_type,
            'index': len(self.picked_points)
        }
        self.picked_points.append(point_info)
        
        # 可视化
        self.visualize_selected_point(coords, point_info['index'])
        self.update_selection_display()
        
        self.render_window.Render()
    
    def visualize_selected_point(self, coords, point_index):
        """可视化选中的点"""
        # 颜色列表
        colors = [
            (1, 0, 0),    # 红色
            (0, 1, 0),    # 绿色  
            (0, 0, 1),    # 蓝色
            (1, 1, 0),    # 黄色
            (1, 0, 1),    # 紫色
            (0, 1, 1),    # 青色
        ]
        color = colors[point_index % len(colors)]
        
        # 创建球体标记
        sphere = vtk.vtkSphereSource()
        sphere.SetRadius(1.2)
        sphere.SetCenter(coords)
        sphere.SetPhiResolution(16)
        sphere.SetThetaResolution(16)
        
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(sphere.GetOutputPort())
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(color)
        actor.GetProperty().SetSpecular(0.8)
        actor.GetProperty().SetSpecularPower(30)
        
        self.renderer.AddActor(actor)
        self.point_actors.append(actor)
        
        # 创建坐标标签
        self.create_coordinate_label(coords, point_index, color)
    
    def create_coordinate_label(self, coords, point_index, color):
        """创建坐标标签"""
        label_text = (f"P{point_index}: "
                     f"X{coords[0]:.1f} Y{coords[1]:.1f} Z{coords[2]:.1f}")
        
        text_actor = vtk.vtkTextActor()
        text_actor.SetInput(label_text)
        text_actor.SetPosition(300, 20 + point_index * 25)
        
        text_property = text_actor.GetTextProperty()
        text_property.SetColor(color)
        text_property.SetBackgroundColor(0, 0, 0)
        text_property.SetBackgroundOpacity(0.7)
        text_property.SetFontSize(12)
        text_property.BoldOn()
        
        self.renderer.AddActor2D(text_actor)
        self.text_actors.append(text_actor)
    
    def update_selection_display(self):
        """更新选择显示"""
        status = f"Points Selected: {len(self.picked_points)} | "
        status += "Left: Point | Right: Face | C: Clear | D: Distance"
        
        self.info_text.SetInput(status)
    
    def calculate_distances(self):
        """计算点间距离"""
        if len(self.picked_points) < 2:
            print("Need at least 2 points to calculate distance")
            return
        
        # 清除之前的连线
        for actor in self.line_actors:
            self.renderer.RemoveActor(actor)
        self.line_actors.clear()
        
        print("\n=== Distance Calculation ===")
        
        # 计算距离并创建连线
        for i in range(len(self.picked_points) - 1):
            point1 = self.picked_points[i]['coords']
            point2 = self.picked_points[i + 1]['coords']
            
            # 计算欧几里得距离
            distance = np.sqrt(
                (point2[0] - point1[0])**2 +
                (point2[1] - point1[1])**2 + 
                (point2[2] - point1[2])**2
            )
            
            # 创建连线
            line_source = vtk.vtkLineSource()
            line_source.SetPoint1(point1)
            line_source.SetPoint2(point2)
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(line_source.GetOutputPort())
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetColor(1, 0.8, 0)  # 橙色
            actor.GetProperty().SetLineWidth(3)
            
            self.renderer.AddActor(actor)
            self.line_actors.append(actor)
            
            # 显示距离信息
            print(f"Distance P{i} to P{i+1}: {distance:.3f} units")
            
            # 在连线中点显示距离文本
            mid_point = [
                (point1[0] + point2[0]) / 2,
                (point1[1] + point2[1]) / 2,
                (point1[2] + point2[2]) / 2
            ]
            
            self.create_distance_label(mid_point, distance, i)
    
    def create_distance_label(self, position, distance, line_index):
        """创建距离标签"""
        label_text = f"{distance:.2f}"
        
        text_actor = vtk.vtkTextActor()
        text_actor.SetInput(label_text)
        
        # 将3D坐标转换为2D屏幕坐标
        renderer = self.renderer
        renderer.SetWorldPoint(position[0], position[1], position[2], 1.0)
        renderer.WorldToView()
        view_coords = renderer.GetViewPoint()
        renderer.ViewToNormalizedViewport(view_coords[0], view_coords[1], view_coords[2])
        renderer.NormalizedViewportToViewport()
        
        # 简单的位置计算
        screen_x = 400 + line_index * 100
        screen_y = 100
        
        text_actor.SetPosition(screen_x, screen_y)
        
        text_property = text_actor.GetTextProperty()
        text_property.SetColor(1, 1, 0)  # 黄色
        text_property.SetBackgroundColor(0, 0, 0)
        text_property.SetBackgroundOpacity(0.7)
        text_property.SetFontSize(10)
        text_property.BoldOn()
        
        self.renderer.AddActor2D(text_actor)
        self.text_actors.append(text_actor)
    
    def clear_selection(self):
        """清除所有选择"""
        # 移除所有可视化元素
        all_actors = self.point_actors + self.text_actors + self.line_actors
        for actor in all_actors:
            self.renderer.RemoveActor(actor)
        
        # 清空列表
        self.picked_points.clear()
        self.point_actors.clear()
        self.text_actors.clear() 
        self.line_actors.clear()
        
        # 更新显示
        self.update_selection_display()
        self.render_window.Render()
        
        print("Selection cleared")
    
    def reset_view(self):
        """重置视图"""
        self.renderer.ResetCamera()
        self.render_window.Render()

def create_sample_geometry():
    """创建示例几何体"""
    # 创建一个复杂一点的测试几何体
    cone = vtk.vtkConeSource()
    cone.SetHeight(30)
    cone.SetRadius(15)
    cone.SetResolution(36)
    cone.SetDirection(0, 1, 0)
    
    transform = vtk.vtkTransform()
    transform.Translate(0, 15, 0)
    
    transformer = vtk.vtkTransformPolyDataFilter()
    transformer.SetInputConnection(cone.GetOutputPort())
    transformer.SetTransform(transform)
    
    return transformer

def demo_english_point_picker():
    """演示英文版点选择器"""
    # 创建渲染器
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.1, 0.2, 0.4)
    renderer.GradientBackgroundOn()
    renderer.SetBackground2(0.3, 0.3, 0.6)
    
    # 创建几何体
    geometry_source = create_sample_geometry()
    
    # 创建映射器和actor
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(geometry_source.GetOutputPort())
    
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(0.8, 0.8, 0.9)
    actor.GetProperty().SetSpecular(0.5)
    actor.GetProperty().SetSpecularPower(20)
    
    renderer.AddActor(actor)
    
    # 创建渲染窗口
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(1000, 800)
    render_window.SetWindowName("3D Point Picking Tool - English Version")
    render_window.SetWindowName("3D Point Picking Tool")
    
    # 创建交互器
    interactor = vtk.vtkRenderWindowInteractor()
    interactor.SetRenderWindow(render_window)
    
    # 创建点选择器
    point_picker = EnglishPointPicker(renderer, render_window)
    
    # 设置交互样式
    style = vtk.vtkInteractorStyleTrackballCamera()
    interactor.SetInteractorStyle(style)
    
    # 绑定事件
    interactor.AddObserver("LeftButtonPressEvent", point_picker.on_point_pick)
    interactor.AddObserver("RightButtonPressEvent", point_picker.on_cell_pick)
    
    # 键盘事件处理
    def on_key_press(obj, event):
        key = obj.GetKeySym()
        if key == 'c' or key == 'C':
            point_picker.clear_selection()
        elif key == 'd' or key == 'D':
            point_picker.calculate_distances()
        elif key == 'r' or key == 'R':
            point_picker.reset_view()
        elif key == 'q' or key == 'Q':
            print("Exiting application...")
            obj.GetRenderWindow().Finalize()
            obj.TerminateApp()
    
    interactor.AddObserver("KeyPressEvent", on_key_press)
    
    # 开始交互
    renderer.ResetCamera()
    render_window.Render()
    
    print("=" * 50)
    print("3D Point Picking Tool - English Version")
    print("=" * 50)
    print("Selection Modes:")
    print("  • Left Click: Select individual points")
    print("  • Right Click: Select face centers")
    print("")
    print("Keyboard Controls:")
    print("  • C: Clear all selections")
    print("  • D: Calculate distances between points") 
    print("  • R: Reset camera view")
    print("  • Q: Quit application")
    print("")
    print("Selected points and coordinates are displayed on screen")
    print("=" * 50)
    
    interactor.Start()

if __name__ == "__main__":
    demo_english_point_picker()
# %%
