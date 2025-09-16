from datetime import datetime, timedelta
import time

from config import CHANNEL_PAGE_URL, TARGET_CHANNEL_C, BROWSER_HEADLESS

import asyncio
import os
import shutil
from pyppeteer import launch
from pyppeteer.errors import BrowserError
from config import CHANNEL_PAGE_URL, TARGET_CHANNEL_C, BROWSER_HEADLESS

# 自定义临时目录（解决权限问题）
TEMP_USER_DATA_DIR = "./pyppeteer_temp"

def calculate_duration(start_time, end_time):
    """计算录制时长"""
    from datetime import datetime, timedelta
    try:
        start = datetime.strptime(start_time, "%H:%M")
        end = datetime.strptime(end_time, "%H:%M")
        if end < start:
            end += timedelta(days=1)
        return int((end - start).total_seconds())
    except Exception as e:
        print(f"计算时长出错: {e}")
        return 3600

async def get_stream_with_pyppeteer():
    m3u8_url = None
    request_handler = None  # 用于存储请求拦截器引用

    # 确保临时目录存在
    if not os.path.exists(TEMP_USER_DATA_DIR):
        os.makedirs(TEMP_USER_DATA_DIR, exist_ok=True)

    browser = None
    try:
        # 启动浏览器
        browser = await launch(
            headless=BROWSER_HEADLESS,
            args=[
                f"--user-data-dir={TEMP_USER_DATA_DIR}",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--single-process"
            ],
            autoClose=False
        )
        page = await browser.newPage()

        # 设置用户代理
        await page.setUserAgent(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/126.0.0.0 Safari/537.36"
        )

        # 定义请求拦截器（关键修复：添加async和await）
        async def handle_request(request):
            nonlocal m3u8_url, request_handler
            if not m3u8_url and request.resourceType == "video":
                url = request.url
                if url.endswith(".m3u8"):
                    m3u8_url = url
                    # 找到后移除拦截器
                    page.removeListener("request", request_handler)
            # 修复点：异步调用必须加await
            await request.continue_()

        # 保存拦截器引用
        request_handler = handle_request

        # 加载页面
        await page.goto(CHANNEL_PAGE_URL, waitUntil="networkidle2", timeout=30000)
        await asyncio.sleep(2)

        # 点击黄河台元素
        target_selector = f'li[c="{TARGET_CHANNEL_C}"]'
        await page.waitForSelector(target_selector, timeout=10000)
        await page.click(target_selector)
        await asyncio.sleep(1)

        # 启动请求拦截
        page.on("request", request_handler)

        # 等待直播流URL（最多10秒）
        for _ in range(10):
            if m3u8_url:
                break
            await asyncio.sleep(1)

        return m3u8_url

    except Exception as e:
        print(f"操作异常: {str(e)}")
        return None

    finally:
        # 清理资源
        if browser:
            try:
                await browser.close()
            except BrowserError as e:
                print(f"关闭浏览器忽略错误: {str(e)}")
        
        # 删除临时目录
        if os.path.exists(TEMP_USER_DATA_DIR):
            try:
                shutil.rmtree(TEMP_USER_DATA_DIR, ignore_errors=True)
            except PermissionError:
                print(f"临时目录占用，跳过删除")

def get_latest_stream_url(max_retries=3, retry_delay=10):
    """带重试的入口函数"""
    for attempt in range(max_retries):
        try:
            print(f"第 {attempt+1} 次尝试获取直播流...")
            m3u8_url = asyncio.get_event_loop().run_until_complete(get_stream_with_pyppeteer())
            
            if m3u8_url:
                print(f"成功获取直播流: {m3u8_url}")
                return m3u8_url
            print("未捕获到.m3u8地址")
        
        except Exception as e:
            print(f"第 {attempt+1} 次失败: {str(e)}")
        
        if attempt < max_retries - 1:
            print(f"{retry_delay}秒后重试...")
            time.sleep(retry_delay)
    
    print("超过最大重试次数，获取失败")
    return None