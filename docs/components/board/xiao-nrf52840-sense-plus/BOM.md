# BOM — Seeed Studio XIAO nRF52840 Sense Plus

> SKU: 102010672 | Form factor: 21 × 17.8 mm

## Components

| # | Component | Part Number | Description |
|---|-----------|-------------|-------------|
| 1 | MCU | Nordic nRF52840 | ARM Cortex-M4 @ 64 MHz, FPU, BLE 5.0/Mesh/NFC, 256 KB RAM, 1 MB internal Flash |
| 2 | External Flash | P25Q16H-UXH-IR | 2 MB SPI NOR Flash |
| 3 | IMU | LSM6DS3TR-C | ST 6-axis IMU (3-axis accel + 3-axis gyro) |
| 4 | Microphone | MSM261D3526H1CPM | PDM digital microphone |
| 5 | Battery Charger | BQ25101 | Li-ion/LiPo charger, selectable 50 mA / 100 mA |
| 6 | RF Switch | SKY13350 or equiv. | Selects onboard vs external antenna |
| 7 | USB Connector | USB Type-C | Power + data |
| 8 | Reset Button | Tactile switch | Hardware reset |
| 9 | RGB LED | 3-in-one common-anode | User RGB LED, active LOW |
| 10 | Charge LED | Red LED | Charge status indicator, active LOW |
| 11 | BT Antenna | PCB trace | Onboard Bluetooth 5.0 antenna |

## Power Rails

| Rail | Source | Notes |
|------|--------|-------|
| 5V (VBUS) | USB Type-C | Input/Output |
| 3V3 | Onboard LDO | Regulated output |
| BAT | JST pad | Li-ion/LiPo, managed by BQ25101 |

## Datasheets & Design Files

| Resource | Link |
|----------|------|
| nRF52840 Datasheet | https://files.seeedstudio.com/wiki/XIAO-BLE/nRF52840_PS_v1.5.pdf |
| Flash P25Q16H Datasheet | https://files.seeedstudio.com/wiki/github_weiruanexample/Flash_P25Q16H-UXH-IR_Datasheet.pdf |
| IMU LSM6DS3TR Datasheet | https://files.seeedstudio.com/wiki/XIAO-BLE/ST_LSM6DS3TR_Datasheet.pdf |
| Mic MSM261D3526H1CPM Datasheet | https://files.seeedstudio.com/wiki/XIAO-BLE/mic-MSM261D3526H1CPM-ENG.pdf |
| BQ25101 Charger Datasheet | https://files.seeedstudio.com/wiki/XIAO-BLE/BQ25101.pdf |
| Schematic | https://files.seeedstudio.com/wiki/XIAO-BLE/Seeed_Studio_XIAO_nRF52840_Plus_SCH_PCB_v1.1.zip |
| KiCad Project | https://files.seeedstudio.com/wiki/XIAO-BLE/Seeed_Studio_XIAO_nRF52840_Plus.zip |
