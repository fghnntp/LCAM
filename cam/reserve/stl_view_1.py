# %%
import vtk
from vtk.util.colors import tomato, white, red, blue, green
import os




class STLViewer:
    def __init__(self):
        self.reader = None
        self.mapper = None
        self.actor = None
        self.renderer = vtk.vtkRenderer()
        self.render_window = vtk.vtkRenderWindow()
        self.interactor = vtk.vtkRenderWindowInteractor()
        
        self.setup_renderer()
        self.setup_interactor()
        
    def setup_renderer(self):
        """设置渲染器"""
        self.renderer.SetBackground(0.1, 0.1, 0.2)  # 深蓝色背景
        self.renderer.GradientBackgroundOn()  # 启用渐变背景
        self.renderer.SetBackground2(0.3, 0.3, 0.5)  # 渐变结束颜色
        
    def setup_interactor(self):
        """设置交互器"""
        self.render_window.AddRenderer(self.renderer)
        self.render_window.SetSize(1200, 800)
        self.render_window.SetWindowName("VTK STL Viewer - Advanced")
        
        self.interactor.SetRenderWindow(self.render_window)
        
        # 添加鼠标交互样式
        self.interactor_style = vtk.vtkInteractorStyleTrackballCamera()
        self.interactor.SetInteractorStyle(self.interactor_style)
    
    def load_stl(self, file_path):
        """加载STL文件"""
        if not os.path.exists(file_path):
            print(f"错误: 文件 {file_path} 不存在!")
            return False
            
        # 清理之前的actor
        if self.actor:
            self.renderer.RemoveActor(self.actor)
            
        # 创建STL读取器
        self.reader = vtk.vtkSTLReader()
        self.reader.SetFileName(file_path)
        
        # 创建映射器
        self.mapper = vtk.vtkPolyDataMapper()
        self.mapper.SetInputConnection(self.reader.GetOutputPort())
        self.mapper.ScalarVisibilityOff()
        
        # 创建actor
        self.actor = vtk.vtkActor()
        self.actor.SetMapper(self.mapper)
        
        # 设置材质属性
        self.set_material_properties()
        
        # 添加到渲染器
        self.renderer.AddActor(self.actor)
        
        # 重置相机并渲染
        self.renderer.ResetCamera()
        self.render_window.Render()
        
        print(f"成功加载 STL 文件: {file_path}")
        self.print_model_info()
        
        return True
    
    def add_custom_axes(self, origin=(0, 0, 0), length=50):
        """自定义坐标轴 - 最可靠的方法"""
        
        # X轴（红色）
        x_line = vtk.vtkLineSource()
        x_line.SetPoint1(origin[0], origin[1], origin[2])
        x_line.SetPoint2(origin[0] + length, origin[1], origin[2])
        
        x_mapper = vtk.vtkPolyDataMapper()
        x_mapper.SetInputConnection(x_line.GetOutputPort())
        
        x_actor = vtk.vtkActor()
        x_actor.SetMapper(x_mapper)
        x_actor.GetProperty().SetColor(1, 0, 0)  # 红色
        x_actor.GetProperty().SetLineWidth(3)
        
        # Y轴（绿色）
        y_line = vtk.vtkLineSource()
        y_line.SetPoint1(origin[0], origin[1], origin[2])
        y_line.SetPoint2(origin[0], origin[1] + length, origin[2])
        
        y_mapper = vtk.vtkPolyDataMapper()
        y_mapper.SetInputConnection(y_line.GetOutputPort())
        
        y_actor = vtk.vtkActor()
        y_actor.SetMapper(y_mapper)
        y_actor.GetProperty().SetColor(0, 1, 0)  # 绿色
        y_actor.GetProperty().SetLineWidth(3)
        
        # Z轴（蓝色）
        z_line = vtk.vtkLineSource()
        z_line.SetPoint1(origin[0], origin[1], origin[2])
        z_line.SetPoint2(origin[0], origin[1], origin[2] + length)
        
        z_mapper = vtk.vtkPolyDataMapper()
        z_mapper.SetInputConnection(z_line.GetOutputPort())
        
        z_actor = vtk.vtkActor()
        z_actor.SetMapper(z_mapper)
        z_actor.GetProperty().SetColor(0, 0, 1)  # 蓝色
        z_actor.GetProperty().SetLineWidth(3)
        
        # 添加坐标轴标签
        def add_axis_label(renderer, position, text, color):
            text_source = vtk.vtkVectorText()
            text_source.SetText(text)
            
            text_mapper = vtk.vtkPolyDataMapper()
            text_mapper.SetInputConnection(text_source.GetOutputPort())
            
            text_actor = vtk.vtkFollower()
            text_actor.SetMapper(text_mapper)
            text_actor.SetPosition(position)
            text_actor.GetProperty().SetColor(color)
            text_actor.SetScale(5, 5, 5)
            text_actor.SetCamera(renderer.GetActiveCamera())
            
            renderer.AddActor(text_actor)
            return text_actor
        
        # 添加标签
        x_label = add_axis_label(self.renderer, 
                                (origin[0] + length + 5, origin[1], origin[2]), 
                                "X", (1, 0, 0))
        y_label = add_axis_label(self.renderer,
                                (origin[0], origin[1] + length + 5, origin[2]),
                                "Y", (0, 1, 0))
        z_label = add_axis_label(self.renderer,
                                (origin[0], origin[1], origin[2] + length + 5),
                                "Z", (0, 0, 1))
        
        # 添加到渲染器
        self.renderer.AddActor(x_actor)
        self.renderer.AddActor(y_actor)
        self.renderer.AddActor(z_actor)
        
        return [x_actor, y_actor, z_actor, x_label, y_label, z_label]
    
    def set_material_properties(self, color=None, opacity=1.0):
        """设置材质属性"""
        if color is None:
            color = (0.8, 0.8, 0.8)  # 默认灰色
            
        self.actor.GetProperty().SetColor(color)
        self.actor.GetProperty().SetOpacity(opacity)
        self.actor.GetProperty().SetAmbient(0.1)   # 环境光系数
        self.actor.GetProperty().SetDiffuse(0.7)   # 漫反射系数
        self.actor.GetProperty().SetSpecular(0.4)  # 镜面反射系数
        self.actor.GetProperty().SetSpecularPower(20)  # 镜面反射强度
        
    def set_wireframe_mode(self, enabled):
        """设置线框模式"""
        if enabled:
            self.actor.GetProperty().SetRepresentationToWireframe()
        else:
            self.actor.GetProperty().SetRepresentationToSurface()
        self.render_window.Render()
    
    def set_point_mode(self, enabled):
        """设置点模式"""
        if enabled:
            self.actor.GetProperty().SetRepresentationToPoints()
            self.actor.GetProperty().SetPointSize(3)
        else:
            self.actor.GetProperty().SetRepresentationToSurface()
        self.render_window.Render()
    
    def change_color(self, color):
        """改变模型颜色"""
        self.actor.GetProperty().SetColor(color)
        self.render_window.Render()
    
    def change_opacity(self, opacity):
        """改变透明度"""
        self.actor.GetProperty().SetOpacity(opacity)
        self.render_window.Render()
    
    def add_axes_simple(self, length=10, position=(0, 0, 0)):
        """简单可靠的坐标轴显示方法"""
        axes = vtk.vtkAxesActor()
        
        # 设置坐标轴长度
        axes.SetTotalLength(length, length, length)
        
        # 设置坐标轴位置
        axes.SetPosition(position)
        
        # 设置坐标轴标签
        axes.SetXAxisLabelText("X")
        axes.SetYAxisLabelText("Y") 
        axes.SetZAxisLabelText("Z")
        
        # 设置标签颜色
        axes.GetXAxisCaptionActor2D().GetCaptionTextProperty().SetColor(1, 0, 0)  # 红色X
        axes.GetYAxisCaptionActor2D().GetCaptionTextProperty().SetColor(0, 1, 0)  # 绿色Y
        axes.GetZAxisCaptionActor2D().GetCaptionTextProperty().SetColor(0, 0, 1)  # 蓝色Z
        
        # 设置标签大小
        axes.GetXAxisCaptionActor2D().GetCaptionTextProperty().SetFontSize(1)
        axes.GetYAxisCaptionActor2D().GetCaptionTextProperty().SetFontSize(1)
        axes.GetZAxisCaptionActor2D().GetCaptionTextProperty().SetFontSize(1)
        
        # 直接添加到渲染器
        self.renderer.AddActor(axes)
        
        return axes
    
    def add_floor(self):
        """添加地板平面"""
        plane_source = vtk.vtkPlaneSource()
        plane_source.SetOrigin(-100, -100, 0)
        plane_source.SetPoint1(100, -100, 0)
        plane_source.SetPoint2(-100, 100, 0)
        
        plane_mapper = vtk.vtkPolyDataMapper()
        plane_mapper.SetInputConnection(plane_source.GetOutputPort())
        
        plane_actor = vtk.vtkActor()
        plane_actor.SetMapper(plane_mapper)
        plane_actor.GetProperty().SetColor(0.3, 0.3, 0.3)
        plane_actor.GetProperty().SetOpacity(0.5)
        
        self.renderer.AddActor(plane_actor)
    
    def print_model_info(self):
        """打印模型信息"""
        self.reader.Update()
        polydata = self.reader.GetOutput()
        
        print("\n=== 模型信息 ===")
        print(f"顶点数量: {polydata.GetNumberOfPoints()}")
        print(f"面片数量: {polydata.GetNumberOfPolys()}")
        
        # 计算边界框
        bounds = polydata.GetBounds()
        print(f"边界框:")
        print(f"  X: {bounds[0]:.2f} 到 {bounds[1]:.2f}")
        print(f"  Y: {bounds[2]:.2f} 到 {bounds[3]:.2f}") 
        print(f"  Z: {bounds[4]:.2f} 到 {bounds[5]:.2f}")
        
        width = bounds[1] - bounds[0]
        height = bounds[3] - bounds[2]
        depth = bounds[5] - bounds[4]
        print(f"尺寸: {width:.2f} x {height:.2f} x {depth:.2f}")
    
    def start_interaction(self):
        """开始交互"""
        print("\n=== 交互控制 ===")
        print("鼠标控制:")
        print("  - 左键拖动: 旋转模型")
        print("  - 右键拖动: 缩放模型") 
        print("  - 中键拖动: 平移模型")
        print("  - 滚轮: 缩放")
        print("  - 按 'q' 退出程序")
        
        self.render_window.Render()
        self.interactor.Start()

# 使用示例
def demo_advanced_viewer():
    """高级查看器演示"""
    viewer = STLViewer()
    
    # 加载STL文件
    stl_file = "../stl/03_design.stl"  # 替换为你的STL文件路径
    if not viewer.load_stl(stl_file):
        return

    viewer.add_custom_axes(origin=(0, 0, 0), length=50)
    
    # 添加地板
    viewer.add_floor()
    
    # 设置不同的显示模式（可选）
    # viewer.set_wireframe_mode(True)  # 线框模式
    viewer.change_color(red)         # 改为红色
    # viewer.change_opacity(0.8)       # 设置透明度
    
    # 开始交互
    viewer.start_interaction()

if __name__ == "__main__":
    demo_advanced_viewer()
# %%
