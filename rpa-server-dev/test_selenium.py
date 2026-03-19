import os
import time
from RPAServer.RPA.rpa_config import DriverManager

def test_selenium():
    print("开始测试Selenium...")
    try:
        # 获取WebDriver实例
        driver = DriverManager.get_driver()
        
        # 打开百度网站
        print("正在打开百度网站...")
        driver.get("https://www.baidu.com")
        
        # 等待页面加载
        time.sleep(3)
        
        # 获取页面标题
        title = driver.title
        print(f"页面标题: {title}")
        
        # 关闭WebDriver
        DriverManager.quit_driver()
        
        print("测试成功完成！")
        return True
    except Exception as e:
        print(f"测试失败: {str(e)}")
        return False

if __name__ == "__main__":
    test_selenium()