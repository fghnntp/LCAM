# %%
import vtk
from vtk.util.colors import red, green, yellow

class PointPicker:
    def __init__(self, renderer, render_window):
        self.renderer = renderer
        self.render_window = render_window
        self.picked_points = []  # 存储选中的点
        self.point_actors = []   # 点的可视化actor
        self.text_actors = []    # 文本actor
        
        # 创建点选择器
        self.picker = vtk.vtkPointPicker()
        self.picker.SetTolerance(0.01)  # 选择容差
        
        # 创建文本属性
        self.text_property = vtk.vtkTextProperty()
        self.text_property.SetFontSize(14)
        self.text_property.SetColor(1, 1, 0)  # 黄色文本
        self.text_property.SetBackgroundColor(0, 0, 0)
        self.text_property.SetBackgroundOpacity(0.7)
        self.text_property.BoldOn()
        
    def on_left_click(self, obj, event):
        """左键点击选择点"""
        # 获取点击位置
        interactor = obj
        pos = interactor.GetEventPosition()
        
        # 执行点选择
        self.picker.Pick(pos[0], pos[1], 0, self.renderer)
        point_id = self.picker.GetPointId()
        
        if point_id != -1:
            # 获取选中的点坐标
            mapper = self.picker.GetMapper()
            if mapper:
                dataset = mapper.GetInput()
                point_coords = dataset.GetPoint(point_id)
                self.add_picked_point(point_coords, point_id)
                
    def add_picked_point(self, coords, point_id):
        """添加选中的点并显示坐标"""
        print(f"选中点 {point_id}: ({coords[0]:.2f}, {coords[1]:.2f}, {coords[2]:.2f})")
        
        # 存储点坐标
        self.picked_points.append((coords, point_id))
        
        # 可视化选中的点
        self.visualize_point(coords)
        
        # 显示坐标文本
        self.show_coordinate_text(coords, point_id)
        
        # 刷新显示
        self.render_window.Render()
    
    def visualize_point(self, coords):
        """可视化选中的点"""
        # 创建球体代表选中的点
        sphere = vtk.vtkSphereSource()
        sphere.SetRadius(2.0)  # 点的大小
        sphere.SetCenter(coords)
        sphere.SetPhiResolution(16)
        sphere.SetThetaResolution(16)
        
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(sphere.GetOutputPort())
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(1, 0, 0)  # 红色
        actor.GetProperty().SetSpecular(0.8)
        actor.GetProperty().SetSpecularPower(10)
        
        self.renderer.AddActor(actor)
        self.point_actors.append(actor)
    
    def show_coordinate_text(self, coords, point_id):
        """显示坐标文本"""
        text = f"P{point_id}: ({coords[0]:.2f}, {coords[1]:.2f}, {coords[2]:.2f})"
        
        text_actor = vtk.vtkTextActor()
        text_actor.SetInput(text)
        text_actor.SetPosition(10, 30 + len(self.text_actors) * 25)
        text_actor.SetTextProperty(self.text_property)
        
        self.renderer.AddActor2D(text_actor)
        self.text_actors.append(text_actor)
    
    def clear_selection(self):
        """清除所有选中的点"""
        for actor in self.point_actors:
            self.renderer.RemoveActor(actor)
        for text_actor in self.text_actors:
            self.renderer.RemoveActor(text_actor)
        
        self.picked_points.clear()
        self.point_actors.clear()
        self.text_actors.clear()
        self.render_window.Render()

def create_sample_mesh():
    """创建示例网格数据"""
    # 创建一个曲面作为测试数据
    points = vtk.vtkPoints()
    polys = vtk.vtkCellArray()
    
    # 创建网格点
    for i in range(10):
        for j in range(10):
            x = i * 10
            y = j * 10
            z = (i * 0.5) * (j * 0.5)  # 简单的曲面
            points.InsertNextPoint(x, y, z)
    
    # 创建四边形面片
    for i in range(9):
        for j in range(9):
            polys.InsertNextCell(4)
            polys.InsertCellPoint(i * 10 + j)
            polys.InsertCellPoint(i * 10 + j + 1)
            polys.InsertCellPoint((i + 1) * 10 + j + 1)
            polys.InsertCellPoint((i + 1) * 10 + j)
    
    polydata = vtk.vtkPolyData()
    polydata.SetPoints(points)
    polydata.SetPolys(polys)
    
    return polydata

def demo_simple_point_picker():
    """演示简单的点选择器"""
    # 创建渲染器
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.1, 0.2, 0.4)
    
    # 创建示例网格
    mesh = create_sample_mesh()
    
    # 创建映射器和actor
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(mesh)
    
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(0.7, 0.7, 0.8)
    
    renderer.AddActor(actor)
    
    # 创建渲染窗口
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(800, 600)
    render_window.SetWindowName("点坐标选择器 - 简单版")
    
    # 创建交互器
    interactor = vtk.vtkRenderWindowInteractor()
    interactor.SetRenderWindow(render_window)
    
    # 创建点选择器
    point_picker = PointPicker(renderer, render_window)
    
    # 设置交互器样式
    style = vtk.vtkInteractorStyleTrackballCamera()
    interactor.SetInteractorStyle(style)
    
    # 绑定点击事件
    interactor.AddObserver("LeftButtonPressEvent", point_picker.on_left_click)
    
    # 添加说明文本
    info_text = vtk.vtkTextActor()
    info_text.SetInput("左键点击选择点\n按 'c' 清除选择")
    info_text.SetPosition(10, 10)
    info_text.GetTextProperty().SetColor(1, 1, 1)
    info_text.GetTextProperty().SetFontSize(12)
    renderer.AddActor2D(info_text)
    
    # 添加键盘事件清除选择
    def key_press(obj, event):
        key = obj.GetKeySym()
        if key == 'c' or key == 'C':
            point_picker.clear_selection()
    
    interactor.AddObserver("KeyPressEvent", key_press)
    
    # 开始交互
    renderer.ResetCamera()
    render_window.Render()
    
    print("使用说明:")
    print("- 左键点击: 选择点并显示坐标")
    print("- 按 'c': 清除所有选择")
    print("- 坐标显示在窗口左上角")
    
    interactor.Start()

if __name__ == "__main__":
    demo_simple_point_picker()
# %%
