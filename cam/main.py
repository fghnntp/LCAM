import sys
import os
import platform

def get_platform_info():
    """获取详细的平台信息"""
    system = platform.system().lower()
    release = platform.release()
    version = platform.version()
    machine = platform.machine()
    
    print(f"操作系统: {system}")
    print(f"版本: {release}")
    print(f"详细版本: {version}")
    print(f"架构: {machine}")
    
    return system

def check_platform():
    """检查当前平台"""
    system = platform.system().lower()
    
    if system == "windows":
        print("运行在 Windows 系统上")
        return "windows"
    elif system == "darwin":
        print("运行在 macOS 系统上")
        return "macos"
    elif system == "linux":
        print("运行在 Linux 系统上")
        return "linux"
    else:
        print(f"运行在其他系统上: {system}")
        return system

from PyQt5.QtWidgets import QApplication
from wins.mainwindow import STLManagerMainWindow

def main():
    """主函数"""

    system = get_platform_info()
    if system == "linux":
        os.environ['QT_QPA_PLATFORM'] = 'xcb'
    
    app = QApplication(sys.argv)
    
    # 设置应用程序属性
    app.setApplicationName("LCAM")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("CAM")
    
    # 创建并显示主窗口
    window = STLManagerMainWindow()
    primary_screen = app.primaryScreen()
    screen_rect = primary_screen.availableGeometry()
    window.setGeometry(int(screen_rect.x() + screen_rect.width()*0.05),
                       int(screen_rect.y() + screen_rect.height()*0.05),
                       int(screen_rect.width()*0.9),
                       int(screen_rect.height()*0.9))
    
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
