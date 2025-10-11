# %%
import vtk
import numpy as np
from vtk.util.colors import *

class AdvancedPointPicker:
    def __init__(self, renderer, render_window):
        self.renderer = renderer
        self.render_window = render_window
        self.picked_points = []
        self.point_actors = []
        self.text_actors = []
        self.line_actors = []
        
        # 创建不同的选择器
        self.point_picker = vtk.vtkPointPicker()
        self.cell_picker = vtk.vtkCellPicker()
        self.prop_picker = vtk.vtkPropPicker()
        
        self.point_picker.SetTolerance(0.01)
        self.cell_picker.SetTolerance(0.01)
        
        # 文本显示区域
        self.info_panel = None
        self.create_info_panel()
        
    def create_info_panel(self):
        """创建信息面板"""
        self.info_panel = vtk.vtkTextActor()
        self.info_panel.SetPosition(10, 40)
        self.info_panel.GetTextProperty().SetColor(1, 1, 0)
        self.info_panel.GetTextProperty().SetFontSize(12)
        self.info_panel.GetTextProperty().SetBackgroundColor(0, 0, 0)
        self.info_panel.GetTextProperty().SetBackgroundOpacity(0.7)
        self.renderer.AddActor2D(self.info_panel)
    
    def on_point_pick(self, obj, event):
        """点选择模式"""
        interactor = obj
        pos = interactor.GetEventPosition()
        
        self.point_picker.Pick(pos[0], pos[1], 0, self.renderer)
        point_id = self.point_picker.GetPointId()
        
        if point_id != -1:
            dataset = self.point_picker.GetDataSet()
            point_coords = dataset.GetPoint(point_id)
            self.handle_point_pick(point_coords, point_id, "Point Selection")
    
    def on_cell_pick(self, obj, event):
        """面片选择模式"""
        interactor = obj
        pos = interactor.GetEventPosition()
        
        self.cell_picker.Pick(pos[0], pos[1], 0, self.renderer)
        cell_id = self.cell_picker.GetCellId()
        
        if cell_id != -1:
            dataset = self.cell_picker.GetDataSet()
            # 获取面片的中心点
            cell = dataset.GetCell(cell_id)
            points = cell.GetPoints()
            center = [0, 0, 0]
            for i in range(points.GetNumberOfPoints()):
                point = points.GetPoint(i)
                center[0] += point[0]
                center[1] += point[1]
                center[2] += point[2]
            center = [c/points.GetNumberOfPoints() for c in center]
            self.handle_point_pick(center, cell_id, "Cell Center")

    def handle_point_pick(self, coords, id_num, pick_type):
        """处理选中的点"""
        print(f"{pick_type} - ID {id_num}: ({coords[0]:.3f}, {coords[1]:.3f}, {coords[2]:.3f})")
        
        # 存储点信息
        point_info = {
            'coords': coords,
            'id': id_num,
            'type': pick_type,
            'index': len(self.picked_points)
        }
        self.picked_points.append(point_info)
        
        # 可视化
        self.create_point_marker(coords, point_info['index'])
        self.update_info_panel()
        
        self.render_window.Render()
    
    def create_point_marker(self, coords, index):
        """创建点标记"""
        colors = [red, green, blue, yellow, magenta, cyan]
        color = colors[index % len(colors)]
        
        # 创建球体标记
        sphere = vtk.vtkSphereSource()
        sphere.SetRadius(1.5)
        sphere.SetCenter(coords)
        sphere.SetPhiResolution(12)
        sphere.SetThetaResolution(12)
        
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(sphere.GetOutputPort())
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(color)
        
        self.renderer.AddActor(actor)
        self.point_actors.append(actor)
        
        # 创建标签
        self.create_point_label(coords, index, color)
    
    def create_point_label(self, coords, index, color):
        """创建点标签"""
        text = f"P{index}: ({coords[0]:.1f}, {coords[1]:.1f}, {coords[2]:.1f})"
        
        text_actor = vtk.vtkTextActor()
        text_actor.SetInput(text)
        text_actor.SetPosition(200, 30 + index * 25)
        
        text_prop = text_actor.GetTextProperty()
        text_prop.SetColor(color)
        text_prop.SetBackgroundColor(0, 0, 0)
        text_prop.SetBackgroundOpacity(0.7)
        text_prop.SetFontSize(12)
        text_prop.BoldOn()
        
        self.renderer.AddActor2D(text_actor)
        self.text_actors.append(text_actor)
    
    def update_info_panel(self):
        """更新信息面板"""
        info_text = f"select {len(self.picked_points)} points\n"
        info_text += "Left Click: Select Point | Right Click: Select Cell\n"
        info_text += "Press 'c' to Clear | Press 'd' to Show Distances"
        
        self.info_panel.SetInput(info_text)
    
    def calculate_distances(self):
        """计算点之间的距离"""
        if len(self.picked_points) < 2:
            return
        
        # 清除之前的连线
        for actor in self.line_actors:
            self.renderer.RemoveActor(actor)
        self.line_actors.clear()
        
        # 计算距离并连线
        for i in range(len(self.picked_points) - 1):
            point1 = self.picked_points[i]['coords']
            point2 = self.picked_points[i + 1]['coords']
            
            # 计算距离
            distance = np.sqrt(
                (point2[0]-point1[0])**2 + 
                (point2[1]-point1[1])**2 + 
                (point2[2]-point1[2])**2
            )
            
            # 创建连线
            line_source = vtk.vtkLineSource()
            line_source.SetPoint1(point1)
            line_source.SetPoint2(point2)
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(line_source.GetOutputPort())
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetColor(1, 1, 0)  # 黄色连线
            actor.GetProperty().SetLineWidth(2)
            
            self.renderer.AddActor(actor)
            self.line_actors.append(actor)
            
            print(f"距离 P{i} 到 P{i+1}: {distance:.3f}")
    
    def clear_all(self):
        """清除所有选择"""
        for actor in self.point_actors + self.text_actors + self.line_actors:
            self.renderer.RemoveActor(actor)
        
        self.picked_points.clear()
        self.point_actors.clear()
        self.text_actors.clear()
        self.line_actors.clear()
        
        self.update_info_panel()
        self.render_window.Render()

def demo_advanced_picker():
    """演示高级点选择器"""
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.1, 0.2, 0.4)
    
    # 创建STL读取器或测试数据
    reader = vtk.vtkSTLReader()
    reader.SetFileName("../stl/03_design.stl")  # 替换为你的文件
    
    # 如果文件不存在，创建测试数据
    try:
        reader.Update()
    except:
        print("使用测试网格数据")
        polydata = create_sample_mesh()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(polydata)
    else:
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(reader.GetOutputPort())
    
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(0.8, 0.8, 0.9)
    
    renderer.AddActor(actor)
    
    # 创建渲染窗口
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(1000, 700)
    render_window.SetWindowName("高级点坐标选择器")
    
    # 创建交互器
    interactor = vtk.vtkRenderWindowInteractor()
    interactor.SetRenderWindow(render_window)
    
    # 创建高级点选择器
    advanced_picker = AdvancedPointPicker(renderer, render_window)
    
    # 设置交互器样式
    style = vtk.vtkInteractorStyleTrackballCamera()
    interactor.SetInteractorStyle(style)
    
    # 绑定事件
    interactor.AddObserver("LeftButtonPressEvent", advanced_picker.on_point_pick)
    interactor.AddObserver("RightButtonPressEvent", advanced_picker.on_cell_pick)
    
    # 键盘事件
    def on_key_press(obj, event):
        key = obj.GetKeySym()
        if key == 'c' or key == 'C':
            advanced_picker.clear_all()
        elif key == 'd' or key == 'D':
            advanced_picker.calculate_distances()
        elif key == 'q' or key == 'Q':
            obj.GetRenderWindow().Finalize()
            obj.GetInteractor().TerminateApp()
    
    interactor.AddObserver("KeyPressEvent", on_key_press)
    
    # 开始交互
    renderer.ResetCamera()
    render_window.Render()
    
    print("=== 高级点选择器 ===")
    print("左键点击: 选择点")
    print("右键点击: 选择面片中心")
    print("按 'c': 清除所有选择")
    print("按 'd': 计算点间距离")
    print("按 'q': 退出")
    
    interactor.Start()

if __name__ == "__main__":
    demo_advanced_picker()
# %%
