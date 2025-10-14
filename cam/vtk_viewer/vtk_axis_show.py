import vtk
from vtk.util.colors import *

# 显示STL原点坐标
def add_axes_simple(renderer, length=50, position=(0, 0, 0)):
    """简单可靠的坐标轴显示方法"""
    axes = vtk.vtkAxesActor()
    
    # 设置坐标轴长度
    axes.SetTotalLength(length, length, length)
    
    # 设置坐标轴位置
    axes.SetPosition(position)
    
    # # 设置坐标轴标签
    # axes.SetXAxisLabelText("X")
    # axes.SetYAxisLabelText("Y") 
    # axes.SetZAxisLabelText("Z")
    
    # # 设置标签颜色
    # axes.GetXAxisCaptionActor2D().GetCaptionTextProperty().SetColor(1, 0, 0)  # 红色X
    # axes.GetYAxisCaptionActor2D().GetCaptionTextProperty().SetColor(0, 1, 0)  # 绿色Y
    # axes.GetZAxisCaptionActor2D().GetCaptionTextProperty().SetColor(0, 0, 1)  # 蓝色Z
    
    # # 设置标签大小
    # axes.GetXAxisCaptionActor2D().GetCaptionTextProperty().SetFontSize(5)
    # axes.GetYAxisCaptionActor2D().GetCaptionTextProperty().SetFontSize(5)
    # axes.GetZAxisCaptionActor2D().GetCaptionTextProperty().SetFontSize(5)
    
    # 直接添加到渲染器
    renderer.AddActor(axes)
    
    return axes

def add_axes_widget_fixed(renderer, render_window, interactor):
    """修复的坐标轴小部件方法"""
    axes = vtk.vtkAxesActor()
    axes.SetTotalLength(50, 50, 50)
    
    # 创建方向标记小部件
    axes_widget = vtk.vtkOrientationMarkerWidget()
    axes_widget.SetOrientationMarker(axes)
    axes_widget.SetInteractor(interactor)
    axes_widget.SetViewport(0.0, 0.0, 0.2, 0.2)  # 左下角，大小 20%
    axes_widget.SetEnabled(1)
    axes_widget.InteractiveOn()
    
    # 强制刷新
    render_window.Render()
    
    return axes_widget

def add_cube_axes(renderer, mapper, length=1000):
    """添加立方体坐标轴，显示边界框"""
    cube_axes = vtk.vtkCubeAxesActor()
    # cube_axes.SetCamera(renderer.GetActiveCamera())
    cube_axes.SetMapper(mapper)
    
    # 设置边界
    cube_axes.SetBounds(-length, length, -length, length, -length, length)
    
    # 设置标签格式
    cube_axes.GetXAxesLinesProperty().SetColor(1, 0, 0)  # 红色X轴
    cube_axes.GetYAxesLinesProperty().SetColor(0, 1, 0)  # 绿色Y轴  
    cube_axes.GetZAxesLinesProperty().SetColor(0, 0, 1)  # 蓝色Z轴
    
    # 设置标题
    cube_axes.SetXTitle("X Axis")
    cube_axes.SetYTitle("Y Axis")
    cube_axes.SetZTitle("Z Axis")
    
    # 设置标题颜色
    cube_axes.GetXAxesLabelProperty().SetColor(1, 0, 0)
    cube_axes.GetYAxesLabelProperty().SetColor(0, 1, 0)
    cube_axes.GetZAxesLabelProperty().SetColor(0, 0, 1)

    # 设置网格
    cube_axes.DrawXGridlinesOn()
    cube_axes.DrawYGridlinesOn()
    cube_axes.DrawZGridlinesOn()
    
    renderer.AddActor(cube_axes)
    return cube_axes


def add_custom_axes(renderer, origin=(0, 0, 0), length=50):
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
    x_label = add_axis_label(renderer, 
                            (origin[0] + length + 5, origin[1], origin[2]), 
                            "X", (1, 0, 0))
    y_label = add_axis_label(renderer,
                            (origin[0], origin[1] + length + 5, origin[2]),
                            "Y", (0, 1, 0))
    z_label = add_axis_label(renderer,
                            (origin[0], origin[1], origin[2] + length + 5),
                            "Z", (0, 0, 1))
    
    # 添加到渲染器
    renderer.AddActor(x_actor)
    renderer.AddActor(y_actor)
    renderer.AddActor(z_actor)
    
    return [x_actor, y_actor, z_actor, x_label, y_label, z_label]

# 屏幕上的坐标
def add_axes_bottom_left(renderer, render_window, interactor):
    """在左下角添加坐标轴小部件"""
    # 创建坐标轴
    axes = vtk.vtkAxesActor()
    axes.SetTotalLength(30, 30, 30)  # 坐标轴长度
    
    # 设置坐标轴样式
    axes.GetXAxisShaftProperty().SetColor(1, 0, 0)  # 红色X轴
    axes.GetYAxisShaftProperty().SetColor(0, 1, 0)  # 绿色Y轴
    axes.GetZAxisShaftProperty().SetColor(0, 0, 1)  # 蓝色Z轴
    
    axes.GetXAxisTipProperty().SetColor(1, 0, 0)
    axes.GetYAxisTipProperty().SetColor(0, 1, 0)
    axes.GetZAxisTipProperty().SetColor(0, 0, 1)
    
    # 创建方向标记小部件
    axes_widget = vtk.vtkOrientationMarkerWidget()
    axes_widget.SetOrientationMarker(axes)
    axes_widget.SetInteractor(interactor)
    axes_widget.SetViewport(0.0, 0.0, 0.1, 0.1)  # 左下角，占窗口的20%
    axes_widget.SetEnabled(1)
    axes_widget.InteractiveOn()  # 允许交互
    
    # 强制刷新
    render_window.Render()
    
    return axes_widget

def add_cube_axes_bottom_left(renderer, render_window, interactor):
    """在左下角添加立方体坐标轴"""
    # 创建带注释的立方体
    cube_axes = vtk.vtkAnnotatedCubeActor()
    cube_axes.SetXPlusFaceText("X+")
    cube_axes.SetXMinusFaceText("X-")
    cube_axes.SetYPlusFaceText("Y+")
    cube_axes.SetYMinusFaceText("Y-")
    cube_axes.SetZPlusFaceText("Z+")
    cube_axes.SetZMinusFaceText("Z-")
    
    # 设置立方体颜色
    cube_axes.GetCubeProperty().SetColor(0.7, 0.7, 0.7)
    cube_axes.GetTextEdgesProperty().SetColor(0, 0, 0)
    
    # 设置文本属性
    cube_axes.GetXPlusFaceProperty().SetColor(0, 0, 0)
    cube_axes.GetXMinusFaceProperty().SetColor(0, 0, 0)
    cube_axes.GetYPlusFaceProperty().SetColor(0, 0, 0)
    cube_axes.GetYMinusFaceProperty().SetColor(0, 0, 0)
    cube_axes.GetZPlusFaceProperty().SetColor(0, 0, 0)
    cube_axes.GetZMinusFaceProperty().SetColor(0, 0, 0)
    
    # 创建方向标记小部件
    axes_widget = vtk.vtkOrientationMarkerWidget()
    axes_widget.SetOrientationMarker(cube_axes)
    axes_widget.SetInteractor(interactor)
    axes_widget.SetViewport(0.0, 0.0, 0.1, 0.1)  # 更小的视图端口
    axes_widget.SetEnabled(1)
    axes_widget.InteractiveOn()
    
    render_window.Render()
    return axes_widget

def add_fixed_position_axes(renderer, camera, position=(0, 0, 0), size=20):
    """在固定3D位置添加坐标轴（但通过相机控制使其看起来在角落）"""
    
    # 创建坐标轴
    axes = vtk.vtkAxesActor()
    axes.SetTotalLength(size, size, size)
    
    # 设置坐标轴属性
    axes.GetXAxisShaftProperty().SetColor(1, 0, 0)
    axes.GetYAxisShaftProperty().SetColor(0, 1, 0)
    axes.GetZAxisShaftProperty().SetColor(0, 0, 1)
    axes.GetXAxisTipProperty().SetColor(1, 0, 0)
    axes.GetYAxisTipProperty().SetColor(0, 1, 0)
    axes.GetZAxisTipProperty().SetColor(0, 0, 1)
    
    # 设置坐标轴位置（场景左下角）
    axes.SetPosition(position)
    
    # 创建跟随相机的文本
    # text_actor = vtk.vtkTextActor()
    # text_actor.SetInput("X - Y - Z")
    # text_actor.GetTextProperty().SetColor(1, 1, 1)
    # text_actor.GetTextProperty().SetBackgroundColor(0, 0, 0)
    # text_actor.GetTextProperty().SetBackgroundOpacity(0.5)
    # text_actor.GetTextProperty().SetFontSize(14)
    # text_actor.SetPosition(10, 10)  # 屏幕坐标，左下角
    
    # 添加到渲染器
    renderer.AddActor(axes)
    # renderer.AddActor2D(text_actor)  # 2D actor 始终在屏幕上
    
    # return axes, text_actor
    return axes

def add_axes_using_viewport(render_window, interactor):
    """使用视口分割在左下角显示坐标轴"""
    
    # 创建主渲染器（占大部分区域）
    main_renderer = vtk.vtkRenderer()
    main_renderer.SetViewport(0.2, 0.2, 1.0, 1.0)  # 右上部分
    main_renderer.SetBackground(0.1, 0.1, 0.2)
    
    # 创建坐标轴渲染器（左下角小窗口）
    axes_renderer = vtk.vtkRenderer()
    axes_renderer.SetViewport(0.0, 0.0, 0.2, 0.2)  # 左下角
    axes_renderer.SetBackground(0.3, 0.3, 0.4)
    
    # 在坐标轴渲染器中创建坐标轴
    axes = vtk.vtkAxesActor()
    axes.SetTotalLength(1, 1, 1)  # 小尺寸
    
    axes_renderer.AddActor(axes)
    axes_renderer.ResetCamera()
    
    # 添加到渲染窗口
    render_window.AddRenderer(main_renderer)
    render_window.AddRenderer(axes_renderer)
    
    return main_renderer, axes_renderer, axes