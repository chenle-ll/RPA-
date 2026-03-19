# 打开谷歌

driver = webdriver.Chrome()

# 打开网页

driver.get()

# 隐式等待

driver.implicitly_wait(2)

# 显式等待

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# 进入 iframe

    def goIFrame(iframe_name):
        iframe = driver.find_element(By.CSS_SELECTOR, iframe_name)
        driver.switch_to.frame(iframe)

# 返回主文档

driver.switch_to.default_content()

# 获取所有窗口

window_handles = driver.window_handles

# 切换到新的窗口

driver.switch_to.window(window_handles[-1])

# 切换到新 Tab（索引从 0 开始）

driver.switch_to.window(driver.window_handles[1])

##### 其他相关的 ExpectedConditions

# 元素存在于 DOM 中，但不需要可见。

presence_of_element_located

# 元素可见（即非隐藏，且具有尺寸）。弹窗 iframe 可用

visibility_of_element_located

# 元素可见且可点击（可见、启用、具有尺寸）。

element_to_be_clickable

# 指定的元素中包含指定的文本内容。

text_to_be_present_in_element

# 当前页面的标题与指定值相等。

title_is

# 当前页面标题包含指定值。

title_contains

# 当前页面的 URL 与给定的值不同。（从 Selenium 4 开始支持）

url_changes
