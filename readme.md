依赖说明
必需依赖：
schedule==1.2.0：用于处理定时任务，这是项目中唯一需要的第三方 Python 库
外部工具依赖：
FFmpeg：这是项目的核心依赖，但它不是 Python 库，需要单独安装：
Windows：从 gyan.dev 下载并添加到系统 PATH
macOS：brew install ffmpeg
Linux：sudo apt install ffmpeg（Debian/Ubuntu）或 sudo yum install ffmpeg（CentOS/RHEL）
可选依赖：
注释中列出的包是为未来可能的功能扩展准备的，目前不是必需的
安装方法
在项目根目录下运行以下命令安装依赖：
python -m venv venv   # 创建虚拟环境
cmd
venv\Scripts\activate.bat
./venv/Scripts/pip.exe  install -r requirements.txt

python main.py "你的直播流URL" --start-time "13:00" --end-time "14:30"

模拟手动获取直播url，需要本地安装Chrome浏览器。

pyppeteer是 Python 版的 Puppeteer（Google 开发的浏览器自动化工具），其核心功能是通过 API 控制浏览器执行自动化操作（如模拟点击、页面渲染等）。
由于浏览器自动化需要实际的浏览器内核支持，而pyppeteer不像selenium那样依赖用户本地安装的浏览器，而是自带一套独立的 Chromium（避免因用户本地浏览器版本不一致导致的兼容性问题）。

选择**浏览器和对应的driver**。
解析 Performance 日志（最稳定，推荐）
利用 Chrome 的 performance 日志记录所有网络事件，包含完整的请求信息（与 F12 网络面板数据一致）。
所有 Chrome 版本均支持，包括最新的 139+
无需依赖 CDP 事件监听，兼容性极强
日志包含完整的请求详情（URL、方法、头信息等）