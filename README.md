# Thiết kế hệ thống nhúng — Đề tài 90

**Ngô Anh Khương · DT070128 · L01**

IP mạng nơ-ron nhị phân 64-32-10 nhận dạng chữ số viết tay trên Digilent Arty A7-35T. Máy tính xử lý ảnh 8×8 rồi gửi 64 bit qua UART. Trên FPGA, cầu nối UART điều khiển IP qua AXI4-Lite. Lõi dùng XNOR và popcount để tính điểm cho 10 chữ số.

[Báo cáo PDF](BAO_CAO_TKHTN_DT070128.pdf) · [Slide thuyết trình](BNN_DT070128_v3.pptx) · [Mã nguồn](De%20tai%2090%20-%20bnn_ip/bnn_ip) · [Bản LaTeX](bao_cao_latex)

[Tải mã nguồn LaTeX (.zip)](LaTeX_TKHTN_DT070128.zip) · [Tải video demo nhận dạng chữ số trên kit (MP4, không âm thanh)](https://raw.githubusercontent.com/ngoanhkhuong/BNN_IP_ArtyA7_35T/main/demo/BNN_Arty_A7_35T_demo.mp4)

## Chạy trên kit

Tải toàn bộ repo và giữ hai thư mục `bnn` và `De tai 90 - bnn_ip` cạnh nhau. Đường dẫn trong project Vivado phụ thuộc vào cấu trúc này.

1. Mở `bnn/bnn.xpr` bằng Vivado 2026.1. Kết nối Arty A7-35T qua USB.
2. Trong Hardware Manager, chọn Auto Connect và Program Device. Dùng [arty_top.bit](bnn/bnn.runs/impl_1/arty_top.bit).
3. Mở PowerShell ở thư mục gốc của repo và chạy các lệnh dưới đây. Thay COM23 bằng cổng vừa liệt kê. Đóng chương trình khác đang giữ cổng UART.

```powershell
Set-Location "De tai 90 - bnn_ip/bnn_ip"
python -m pip install numpy scikit-learn pyserial pillow
python python/test_kit.py --list
python python/test_kit.py --port COM23 --n 1 --show 1
python python/ve_so.py --port COM23
```

Kiểm tra trạng thái **Đã nối kit**, viết một chữ số rồi nhấn Enter. Nhấn Esc để xóa. Bốn LED hiển thị chữ số dự đoán dưới dạng nhị phân.

## Mô phỏng và kết quả

Trong thư mục mã nguồn, mở `ip_output/sim_project/bnn_sim.xpr` và chạy Behavioral Simulation với top `tb_bnn_ip`. Trong Tcl Console, chạy `restart` rồi `run all`. Kết quả ghi nhận trong báo cáo là 100 ảnh, 0 lỗi. Project `bnn_demo.xpr` minh họa IP trong Block Design. Project chạy kit là `bnn.xpr`.

| Tập kiểm tra | Đúng nhãn | Độ chính xác | Sai lệch so với Python |
|---|---:|---:|---:|
| Digits | 1.650/1.797 | 91,82% | 0 |
| Nét bút | 3.128/3.498 | 89,42% | 0 |

Lõi xử lý một ảnh trong 50 chu kỳ ở 100 MHz (0,5 µs), chưa tính thời gian truyền UART. Báo cáo trình bày kết quả cả hai tập. Tệp kit_log_digits.csv trong bản lưu chỉ chứa một mẫu chạy thử.

Dữ liệu từ UCI gồm [Optical Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits) và [Pen-Based Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/81/pen+based+recognition+of+handwritten+digits). Xem phần tài liệu tham khảo trong báo cáo.
