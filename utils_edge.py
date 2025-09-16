import time
import os
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from config import CHANNEL_PAGE_URL, TARGET_CHANNEL_C, BROWSER_HEADLESS

# 手动指定Edge驱动路径
EDGE_DRIVER_PATH = os.path.join(os.path.dirname(__file__), "drivers", "msedgedriver.exe")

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
    if not os.path.exists(EDGE_DRIVER_PATH):
        print(f"未找到驱动：{EDGE_DRIVER_PATH}")
        return None

    for attempt in range(max_retries):
        driver = None
        try:
            # 1. 配置Edge浏览器（简化参数，避免冲突）
            edge_options = Options()
            if BROWSER_HEADLESS:
                edge_options.add_argument("--headless=new")
            edge_options.add_argument("--no-sandbox")
            edge_options.add_argument("--disable-dev-shm-usage")
            edge_options.add_argument("--window-size=1280,720")
            edge_options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Edg/138.0.3351.121"
            )

            # 2. 启动浏览器
            driver = webdriver.Edge(
                service=Service(EDGE_DRIVER_PATH),
                options=edge_options
            )
            wait = WebDriverWait(driver, 10)

            # 3. 启用CDP网络监控（使用最基础的参数，避免复杂配置）
            driver.execute_cdp_cmd("Network.enable", {})  # 无额外参数，确保兼容性

            # 4. 加载页面并点击目标频道
            driver.get(CHANNEL_PAGE_URL)
            wait.until(EC.presence_of_element_located((By.ID, "channelstab")))
            time.sleep(2)

            # 点击黄河台元素
            target_element = wait.until(
                EC.element_to_be_clickable((By.XPATH, f"//li[@c='{TARGET_CHANNEL_C}']"))
            )
            print(f"点击目标频道：{target_element.text}")
            target_element.click()

            # 5. 轮询获取所有网络请求（Edge 138兼容方式）
            m3u8_url = None
            checked_urls = set()  # 用于去重

            # 最多等待20秒，每1秒查询一次
            for _ in range(20):
                try:
                    # 使用基础CDP命令获取所有请求（不带过滤参数）
                    # Edge 138推荐使用此命令获取请求列表
                    response = driver.execute_cdp_cmd("Network.getResponseBody", {})
                    requests = response.get("responses", [])

                    # 解析请求数据（适配Edge 138的返回格式）
                    for req in requests:
                        # 提取URL（根据实际返回格式调整字段名）
                        url = req.get("url") or req.get("requestUrl") or req.get("request", {}).get("url", "")
                        
                        # 检查是否为未处理过的.m3u8请求
                        if url and url.endswith(".m3u8") and url not in checked_urls:
                            checked_urls.add(url)
                            m3u8_url = url
                            print(f"发现直播流URL：{url}")
                            break

                    if m3u8_url:
                        break
                except Exception as e:
                    # 忽略命令执行中的临时错误
                    print(f"查询请求时出错（忽略）：{str(e)}")

                time.sleep(1)

            # 关闭网络监控
            driver.execute_cdp_cmd("Network.disable", {})

            if m3u8_url:
                print(f"成功获取直播流地址：{m3u8_url}")
                return m3u8_url
            else:
                print("未发现.m3u8请求")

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
    