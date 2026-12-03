# Windows SDR++ 快速安装

1. 在 Windows x64 上安装 PowerShell 7。双击 `Start-SDR.cmd`。首次运行会从官方发布页下载 SDR++ x64、RTL-SDR Blog V4L 兼容驱动和 Zadig。
2. 如果接收棒还没有 WinUSB 驱动，插入设备，打开 `local/downloads/zadig-2.9.exe`。在 **Options → List All Devices** 中选择 **Interface 0**。核对 USB ID 为 **0BDA 2838 00** 后，为该接口安装 **WinUSB**。
3. 打开 SDR++，在 **Source** 选择 **RTL-SDR** 和你的设备。先用 **2.4 MHz** 采样率，并关闭 **Bias T**。收 FM 广播时，切换到本地广播频率并使用 **WFM**。

首次安装使用通用频率和 WFM 配置。再次运行安装脚本会刷新 V4L 兼容 DLL，已有 SDR++ 配置会被保留。收听 SDR++ 前请停止占用接收棒的 Dump1090。

上游下载来源：[SDR++](https://github.com/AlexandreRouma/SDRPlusPlus/releases)、[RTL-SDR Blog Windows 驱动](https://github.com/rtlsdrblog/rtl-sdr-blog/releases/tag/V1.4.1)、[Zadig](https://zadig.akeo.ie/)。
