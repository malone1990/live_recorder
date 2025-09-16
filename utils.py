import time
import os
import json
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from config import CHANNEL_PAGE_URL, TARGET_CHANNEL_C, BROWSER_HEADLESS

# 手动指定Chrome驱动路径（与Chrome 139匹配的版本）
CHROME_DRIVER_PATH = os.path.join(os.path.dirname(__file__), "drivers", "chromedriver.exe")

def calculate_duration(start_time, end_time):
    """计算录制时长(秒)"""
    try:
        start = datetime.strptime(start_time, "%H:%M")
        end = datetime.strptime(end_time, "%H:%M")
        if end < start:
            end += timedelta(days=1)
        return int((end - start).total_seconds())
    except Exception as e:
        print(f"计算时长出错: {e}")
        return 3600

def get_latest_stream_url(max_retries=3, retry_delay=10):
    if not os.path.exists(CHROME_DRIVER_PATH):
        print(f"未找到Chrome驱动：{CHROME_DRIVER_PATH}")
        return None

    for attempt in range(max_retries):
        driver = None
        try:
            # 1. 配置Chrome选项（启用性能日志，替代事件监听）
            chrome_options = Options()
            if BROWSER_HEADLESS:
                chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--window-size=1280,720")
            chrome_options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.7258.67 Safari/537.36"
            )
            
            # 关键：启用performance日志，Chrome 139支持此方式捕获请求
            chrome_options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

            # 2. 启动浏览器（使用匹配Chrome 139的驱动）
            driver = webdriver.Chrome(
                service=Service(CHROME_DRIVER_PATH),
                options=chrome_options
            )
            wait = WebDriverWait(driver, 10)

            # 3. 加载页面并点击目标频道
            driver.get(CHANNEL_PAGE_URL)
            wait.until(EC.presence_of_element_located((By.ID, "channelstab")))
            time.sleep(2)

            # 点击目标频道
            target_element = wait.until(
                EC.element_to_be_clickable((By.XPATH, f"//li[@c='{TARGET_CHANNEL_C}']"))
            )
            print(f"点击目标频道：{target_element.text}")
            target_element.click()
            time.sleep(3)  # 等待请求发出

            # 4. 解析performance日志获取请求（Chrome 139兼容方式）
            m3u8_url = None
            performance_logs = driver.get_log("performance")  # 获取性能日志

            for log in performance_logs:
                try:
                    # 解析日志中的JSON数据
                    log_entry = json.loads(log["message"])["message"]
                    
                    # 筛选请求发送事件
                    if log_entry["method"] == "Network.requestWillBeSent":
                        request = log_entry["params"]["request"]
                        url = request["url"]
                        
                        # 匹配.m3u8直播流
                        if url.endswith(".m3u8") and request["method"] == "GET" and "lce1mC4" in url:
                            m3u8_url = url
                            print(f"发现直播流URL：{url}")
                            break
                except (json.JSONDecodeError, KeyError, TypeError):
                    continue  # 忽略格式异常的日志

            if m3u8_url:
                print(f"成功获取直播流地址：{m3u8_url}")
                return m3u8_url
            else:
                print("未在performance日志中发现.m3u8请求")

        except Exception as e:
            print(f"第 {attempt+1} 次尝试失败：{str(e)}")

        finally:
            if driver:
                driver.quit()

        if attempt < max_retries - 1:
            print(f"{retry_delay}秒后重试...")
            time.sleep(retry_delay)

    print("超过最大重试次数，获取失败")
    return None
    