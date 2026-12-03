# 宁波 ADS-B 飞机地图

在 Windows 上用 RTL-SDR 接收 1090 MHz ADS-B 报文，并在浏览器里查看本机接收的飞机。地图支持中文界面、接收状态、历史报文按时间查询、接收启停，以及在线航班分色显示。

## 安装和启动

需要 Windows x64、PowerShell 7、Python 3.10 或更新版本和已配置 WinUSB 的 RTL-SDR。请确保 `python.exe` 或 `py.exe` 可从命令行调用。

1. 在仓库目录运行 `pwsh -NoProfile -File ./Setup.ps1`。安装脚本下载 Dump1090 for Windows 1.0.1 和 OpenSky 飞机资料库，生成本地运行目录。
2. 接好 1090 MHz 天线，关闭正在占用接收棒的 SDR 软件。
3. 双击 `ADSB-Control.cmd`。在控制页点击「启动接收」，然后打开飞机地图。

默认地图中心为宁波鄞州区的近似位置。控制页为 `http://127.0.0.1:8769/control`，地图为 `http://127.0.0.1:8080/index.html`。访问本机地图无需为 Dump1090 放行入站连接。

## 数据来源

- 蓝色标记为本机接收目标。连续 15 秒无新报文后，灰色标记在最后已知位置保留 3 分钟。
- 橙色标记来自 [adsb.lol](https://github.com/adsblol/api) 公共接口。按航司呼号筛选鄞州周边 100 海里内的近期目标，公网覆盖取决于社区接收站。
- 历史窗口只查询本机记录器启动后保存的原始报文，可选择时间范围。报文库保存在本机 `runtime/adsb-history.sqlite`。

## 上游项目

接收和解码来自 [Dump1090 for Windows](https://github.com/gvanem/Dump1090)，地图来自 [tar1090](https://github.com/wiedehopf/tar1090)。安装脚本从上游取得运行文件，原始网页在本地留存，以便重建中文界面。地图数据和在线航班各自沿用来源的使用条款。
