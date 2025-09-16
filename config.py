# 路径配置
DEFAULT_RECORD_DIR = "./live_recordings"  # 原始录制文件目录
DEFAULT_OUTPUT_DIR = "./processed_videos"  # 处理后文件目录

# 时间配置
DEFAULT_START_TIME = "17:50"  # 默认开始时间
DEFAULT_END_TIME = "18:50"    # 默认结束时间
RETENTION_DAYS = 7            # 文件保留天数

# 广告检测配置
DEFAULT_BLACK_DURATION = 1.0   # 黑场持续时间阈值(秒)
DEFAULT_PIXEL_THRESHOLD = 0.1  # 像素阈值
DEFAULT_MIN_AD_DURATION = 30   # 最小广告时长(秒)
DEFAULT_MAX_AD_DURATION = 180  # 最大广告时长(秒)

# 录制容错配置
RETRY_ATTEMPTS = 3  # 录制失败重试次数
RETRY_DELAY = 60    # 重试延迟(秒)

# 新增：Selenium浏览器配置
# Edge浏览器相关配置
CHANNEL_PAGE_URL = "https://www.sxrtv.com/tv/index.shtml"  # 频道页面URL
TARGET_CHANNEL_C = "lce1mC4"  # 目标频道的c属性值
BROWSER_HEADLESS = True  # 是否启用无头模式