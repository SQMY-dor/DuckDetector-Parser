# DuckDetector Parser

解析 Duck Detector 截图中的**盲水印**与**二维码**，提取并格式化设备信息。

## 安装

```bash
pip install -r requirements.txt

# 系统依赖（Ubuntu/Debian）
sudo apt-get install -y tesseract-ocr tesseract-ocr-chi-sim libzbar0
```

## 使用

```bash
# 解析单张截图
python -m duckparse screenshot.png

# 输出到文件
python -m duckparse screenshot.png -o device_info.txt

# 仅解析 QR 码
python -m duckparse screenshot.png --qr-only

# 仅解析盲水印
python -m duckparse screenshot.png --watermark-only

# JSON 格式输出
python -m duckparse screenshot.png --json
```

## 输入格式

支持任意 Duck Detector Dashboard 截图，自动识别：

| 来源 | 内容 |
|------|------|
| **QR 码**（右下角） | 超高压缩设备信息（`DD\|t=...\|br=...\|fp=...`） |
| **盲水印**（全屏半透明） | 品牌、型号、Android 版本、指纹等 |

## 输出示例

```
========================================
  Duck Detector — Device Info (Parsed)
========================================

来源: QR Code + Blind Watermark

----- IDENTITY -----
Brand         : Xiaomi
Manufacturer  : Xiaomi
Model         : 23021RAA2Y
Device        : ruby
Product       : ruby_global
Board         : ruby

----- SOC / CHIPSET -----
SOC Mfr       : QTI
SOC Model     : SM6375
CPU HW        : ARM
Platform      : lahaina
Cores         : 8
Architecture  : aarch64

----- BUILD -----
Fingerprint   : xiaomi/ruby_global/ruby:14/UKQ1...
Build ID      : UKQ1.230917.001
Build type    : user

----- ANDROID -----
SDK           : 34
Release       : 14
Security      : 2024-09-01

========================================
```
