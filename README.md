# OpenADSB 飞机地图

OpenADSB 的地图前端基于 [tar1090](https://github.com/wiedehopf/tar1090) 二次开发，使用 [Dump1090 for Windows](https://github.com/gvanem/Dump1090) 接收并解码 1090 MHz ADS-B 报文。

在 Windows 上用 RTL-SDR 接收 1090 MHz ADS-B 报文，并在浏览器里查看本机接收的飞机。地图支持中文界面、接收状态、历史报文按时间查询、接收启停，以及在线航班分色显示。

## 安装和启动

需要 Windows x64、PowerShell 7、Python 3.10 或更新版本和已配置 WinUSB 的 RTL-SDR。请确保 `python.exe` 或 `py.exe` 可从命令行调用。

1. 在仓库目录运行 `pwsh -NoProfile -File ./Setup.ps1`。安装脚本下载 Dump1090 for Windows 1.0.1 和 OpenSky 飞机资料库，生成本地运行目录。
2. 接好 1090 MHz 天线，关闭正在占用接收棒的 SDR 软件。
3. 双击 `ADSB-Control.cmd`。在控制页点击「启动接收」，然后打开飞机地图。

接收站位置由使用者自行设置。安装时可通过 `-Latitude` 和 `-Longitude` 同时传入经纬度。未配置经纬度时，仍可接收本机报文，在线航班查询暂不可用。控制页为 `http://127.0.0.1:8769/control`，地图为 `http://127.0.0.1:8080/index.html`。访问本机地图无需为 Dump1090 放行入站连接。

## 数据来源

- 本机民用 ADS-B 目标带圆环，本机收到的军用标记为紫色菱形框。连续 15 秒无新报文后，灰色标记在最后已知位置保留 3 分钟。
- 在线航班来自 [FlightRadarAPI Python SDK](https://github.com/JeanExtreme002/FlightRadarAPI)，以无外框的飞机图标显示。在线和本机民用飞机的填色对应高度尺，轮廓和大小随同类机型变化。旗标和两字母代码表示从 ICAO 地址识别的登记国或地区。
- 本项目用于个人实验。在线查询失败时，本机接收和历史记录仍可使用。
- 历史窗口只查询本机记录器启动后保存的原始报文，可选择时间范围。报文库保存在本机 `runtime/adsb-history.sqlite`。

## 在另一台电脑安装 SDR++

首次在另一台电脑使用时，克隆本仓库。以后运行 `git pull` 同步更新。双击 [`sdr/Start-SDR.cmd`](sdr/Start-SDR.cmd) 可下载并打开 SDR++。安装脚本会准备 V4L 兼容驱动、Zadig 和通用 WFM 配置。

如需在新电脑给接收棒配置 WinUSB，请参阅 [Windows SDR++ 快速安装](sdr/README.md)。

## 上游项目与许可证

- **地图前端**基于 Matthias Wirth（wiedehopf）维护的 tar1090。本项目增加了中文界面、本机接收状态、历史报文查询、接收控制、在线航班分色及失联倒计时。tar1090 按 **GPL v2 或更高版本**授权。再分发修改后的 tar1090 前端时，须保留上游版权和许可证声明，注明修改，并按 GPL 条款提供对应源码。 [tar1090 许可证](https://github.com/wiedehopf/tar1090/blob/master/LICENSE)
- **接收和解码**使用 Dump1090 for Windows。该项目的根许可证为 **MIT**。其发行包内的第三方组件各自沿用原许可证，tar1090 前端适用其 GPL 条款。 [Dump1090 for Windows 许可证](https://github.com/gvanem/Dump1090/blob/main/LICENSE)
- 安装脚本从上游取得运行文件，在本机保留原始网页以便重建中文界面。底图和在线航班数据各自沿用来源的使用条款。
